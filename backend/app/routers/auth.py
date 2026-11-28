import os
import secrets
from typing import Optional
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.models.password_reset import PasswordReset
from app.schemas.auth import UserRegister, UserLogin, TokenResponse, UserResponse
from app.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    verify_token,
)
from app.middleware.rate_limit import limiter

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30"))
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")


# ---- request/response models ----
class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


# ---- helpers ----
async def _issue_refresh_token(user_id: UUID, db: AsyncSession) -> str:
    token = secrets.token_urlsafe(48)
    expires = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    rt = RefreshToken(user_id=user_id, token=token, expires_at=expires)
    db.add(rt)
    await db.flush()
    return token


def _set_refresh_cookie(response: Response, token: str):
    response.set_cookie(
        key="refresh_token",
        value=token,
        httponly=True,
        secure=os.getenv("ENVIRONMENT", "development") == "production",
        samesite="lax",
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        path="/api/v1/auth",
    )


# ---- endpoints ----
@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(payload: UserRegister, response: Response, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        company=payload.company,
    )
    db.add(user)
    await db.flush()

    token = create_access_token({"sub": str(user.id)})
    refresh = await _issue_refresh_token(user.id, db)
    _set_refresh_cookie(response, refresh)

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
async def login(request: Request, payload: UserLogin, response: Response, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token({"sub": str(user.id)})
    refresh = await _issue_refresh_token(user.id, db)
    _set_refresh_cookie(response, refresh)

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_access(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Missing refresh token")

    res = await db.execute(select(RefreshToken).where(RefreshToken.token == refresh_token))
    rt = res.scalar_one_or_none()
    if not rt or rt.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    user_res = await db.execute(select(User).where(User.id == rt.user_id))
    user = user_res.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User inactive")

    # Rotate
    await db.delete(rt)
    await db.flush()
    new_refresh = await _issue_refresh_token(user.id, db)
    _set_refresh_cookie(response, new_refresh)

    token = create_access_token({"sub": str(user.id)})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


@router.post("/logout")
async def logout(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    refresh_token = request.cookies.get("refresh_token")
    if refresh_token:
        await db.execute(delete(RefreshToken).where(RefreshToken.token == refresh_token))
        await db.flush()
    response.delete_cookie("refresh_token", path="/api/v1/auth")
    return {"status": "logged_out"}


@router.post("/forgot-password")
@limiter.limit("3/minute")
async def forgot_password(request: Request, payload: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(User).where(User.email == payload.email))
    user = res.scalar_one_or_none()

    if user:
        token = secrets.token_urlsafe(48)
        expires = datetime.now(timezone.utc) + timedelta(hours=1)
        pr = PasswordReset(user_id=user.id, token=token, expires_at=expires)
        db.add(pr)
        await db.flush()

        try:
            from app.services.email_service import email_service
            reset_url = f"{FRONTEND_URL}/reset-password?token={token}"
            await email_service.send_email(
                to=user.email,
                subject="Reset your ARIA password",
                html_body=f"""
                <div style="font-family:sans-serif;max-width:500px;margin:40px auto;padding:32px;">
                  <h2 style="color:#7C3AED;">Reset your password</h2>
                  <p>Click the link below to reset your ARIA password. This link expires in 1 hour.</p>
                  <a href="{reset_url}" style="display:inline-block;background:#7C3AED;color:white;padding:12px 24px;border-radius:8px;text-decoration:none;font-weight:600;">Reset Password</a>
                </div>
                """,
            )
        except Exception:
            pass

    # Always return 200 to prevent email enumeration
    return {"status": "ok", "message": "If this email is registered, a reset link has been sent."}


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(PasswordReset).where(PasswordReset.token == payload.token))
    pr = res.scalar_one_or_none()
    if not pr or pr.used or pr.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    user_res = await db.execute(select(User).where(User.id == pr.user_id))
    user = user_res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=400, detail="User not found")

    user.hashed_password = hash_password(payload.new_password)
    pr.used = True
    # Invalidate all sessions
    await db.execute(delete(RefreshToken).where(RefreshToken.user_id == user.id))
    await db.flush()
    return {"status": "ok", "message": "Password reset successfully"}


@router.post("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.hashed_password = hash_password(payload.new_password)
    await db.flush()
    return {"status": "ok"}


# ---- Google OAuth ----
@router.get("/google")
async def google_oauth_start():
    client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    if not client_id:
        raise HTTPException(status_code=503, detail="Google OAuth not configured")
    redirect_uri = f"{FRONTEND_URL.replace(':3000', ':8000')}/api/v1/auth/google/callback"
    url = (
        "https://accounts.google.com/o/oauth2/v2/auth"
        f"?client_id={client_id}"
        f"&redirect_uri={redirect_uri}"
        "&response_type=code"
        "&scope=openid%20email%20profile"
        "&access_type=offline"
    )
    return RedirectResponse(url=url)


@router.get("/google/callback")
async def google_oauth_callback(code: str, db: AsyncSession = Depends(get_db)):
    client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")
    if not (client_id and client_secret):
        raise HTTPException(status_code=503, detail="Google OAuth not configured")

    redirect_uri = f"{FRONTEND_URL.replace(':3000', ':8000')}/api/v1/auth/google/callback"

    import httpx
    async with httpx.AsyncClient(timeout=20) as client:
        token_res = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        if token_res.status_code != 200:
            raise HTTPException(status_code=400, detail="OAuth exchange failed")
        token_data = token_res.json()
        access_token = token_data.get("access_token")

        user_res = await client.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if user_res.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to fetch user info")
        info = user_res.json()

    email = info.get("email")
    name = info.get("name") or email
    if not email:
        raise HTTPException(status_code=400, detail="No email in OAuth response")

    res = await db.execute(select(User).where(User.email == email))
    user = res.scalar_one_or_none()
    if not user:
        user = User(
            email=email,
            hashed_password=hash_password(secrets.token_urlsafe(32)),
            full_name=name,
        )
        db.add(user)
        await db.flush()

    jwt_token = create_access_token({"sub": str(user.id)})
    refresh = await _issue_refresh_token(user.id, db)
    await db.commit()

    redirect = RedirectResponse(url=f"{FRONTEND_URL}/auth/callback?token={jwt_token}")
    _set_refresh_cookie(redirect, refresh)
    return redirect


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    company: Optional[str] = None


@router.patch("/me", response_model=UserResponse)
async def update_me(
    payload: ProfileUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update the signed-in recruiter's name or company (used to sign outreach)."""
    if payload.full_name is not None:
        if not payload.full_name.strip():
            raise HTTPException(status_code=422, detail="Name can't be empty")
        current_user.full_name = payload.full_name.strip()
    if payload.company is not None:
        current_user.company = payload.company.strip() or None
    db.add(current_user)
    await db.flush()
    await db.refresh(current_user)
    return UserResponse.model_validate(current_user)


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)
