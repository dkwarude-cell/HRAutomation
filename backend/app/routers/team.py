from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.team_member import TeamMember
from app.models.user import User
from app.auth import get_current_user
from app.core.logging import logger

router = APIRouter(prefix="/team", tags=["team"])


class InviteRequest(BaseModel):
    email: str
    role: str = "recruiter"


class UpdateRoleRequest(BaseModel):
    role: str


class TeamMemberResponse(BaseModel):
    id: UUID
    invited_email: str
    role: str
    status: str
    invited_at: str
    joined_at: str | None = None

    model_config = {"from_attributes": True}


@router.get("/members", response_model=List[TeamMemberResponse])
async def list_team_members(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all team members for the current user's company."""
    # Determine company_id from user.company name; use user.id as fallback company scope
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.invited_by == current_user.id
        ).order_by(TeamMember.invited_at.desc())
    )
    members = result.scalars().all()
    return [
        TeamMemberResponse(
            id=m.id,
            invited_email=m.invited_email,
            role=m.role,
            status=m.status,
            invited_at=m.invited_at.isoformat() if m.invited_at else "",
            joined_at=m.joined_at.isoformat() if m.joined_at else None,
        )
        for m in members
    ]


@router.post("/invite", response_model=TeamMemberResponse, status_code=201)
async def invite_member(
    payload: InviteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Invite a new team member by email."""
    # Check if already invited
    existing = await db.execute(
        select(TeamMember).where(
            TeamMember.invited_email == payload.email,
            TeamMember.invited_by == current_user.id,
            TeamMember.status != "removed",
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="This email has already been invited")

    member = TeamMember(
        invited_email=payload.email,
        role=payload.role,
        status="pending",
        invited_by=current_user.id,
    )
    db.add(member)
    await db.flush()

    # Send invite email
    try:
        from app.services.email_service import email_service
        import os
        frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
        await email_service.send_email(
            to=payload.email,
            subject=f"{current_user.full_name} invited you to join ARIA",
            html_body=f"""
            <div style="font-family:sans-serif;max-width:500px;margin:40px auto;padding:32px;background:white;border-radius:12px;box-shadow:0 1px 3px rgba(0,0,0,0.1);">
              <h2 style="color:#7C3AED;">You've been invited to ARIA</h2>
              <p>{current_user.full_name} ({current_user.company or 'their company'}) has invited you to join their recruitment team on ARIA.</p>
              <a href="{frontend_url}/register?invite=true&email={payload.email}" style="display:inline-block;background:#7C3AED;color:white;padding:12px 24px;border-radius:8px;text-decoration:none;font-weight:600;margin-top:16px;">Accept Invitation</a>
            </div>
            """,
        )
    except Exception as e:
        logger.warning("team_invite_email_failed", email=payload.email, error=str(e))

    return TeamMemberResponse(
        id=member.id,
        invited_email=member.invited_email,
        role=member.role,
        status=member.status,
        invited_at=member.invited_at.isoformat() if member.invited_at else "",
        joined_at=None,
    )


@router.patch("/members/{member_id}/role", response_model=TeamMemberResponse)
async def update_member_role(
    member_id: UUID,
    payload: UpdateRoleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update the role of a team member."""
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.id == member_id,
            TeamMember.invited_by == current_user.id,
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")

    member.role = payload.role
    await db.flush()

    return TeamMemberResponse(
        id=member.id,
        invited_email=member.invited_email,
        role=member.role,
        status=member.status,
        invited_at=member.invited_at.isoformat() if member.invited_at else "",
        joined_at=member.joined_at.isoformat() if member.joined_at else None,
    )


@router.delete("/members/{member_id}", status_code=204)
async def remove_member(
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a team member (set status to 'removed')."""
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.id == member_id,
            TeamMember.invited_by == current_user.id,
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")

    member.status = "removed"
    await db.flush()
