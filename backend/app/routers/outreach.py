from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.outreach import OutreachCampaign, OutreachMessage
from app.models.user import User
from app.schemas.outreach import (CampaignCreate, CampaignResponse, MessageOutcome, MessageResponse,
                                  MessageUpdate)
from app.auth import get_current_user
from app.access import (campaign_scope, get_owned_campaign, get_owned_job, get_owned_message,
                        message_scope)
from app.agents.engager import EngagerAgent

router = APIRouter(prefix="/outreach", tags=["outreach"])
engager = EngagerAgent()


@router.get("/ab-tests")
async def get_ab_test(
    job_role_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.ab_test import ABTest
    await get_owned_job(db, job_role_id, current_user.id)
    result = await db.execute(
        select(ABTest).where(ABTest.job_role_id == job_role_id).order_by(ABTest.created_at.desc()).limit(1)
    )
    ab = result.scalar_one_or_none()
    if not ab:
        return {"ab_test": None}
    return {
        "ab_test": {
            "id": str(ab.id),
            "job_role_id": str(ab.job_role_id),
            "variant_a_sends": ab.variant_a_sends,
            "variant_b_sends": ab.variant_b_sends,
            "variant_a_opens": ab.variant_a_opens,
            "variant_b_opens": ab.variant_b_opens,
            "variant_a_replies": ab.variant_a_replies,
            "variant_b_replies": ab.variant_b_replies,
            "winner": ab.winner,
            "created_at": ab.created_at.isoformat() if ab.created_at else None,
        }
    }


@router.get("/campaigns", response_model=List[CampaignResponse])
async def list_campaigns(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(OutreachCampaign).where(campaign_scope(current_user.id)).order_by(OutreachCampaign.created_at.desc())
    )
    return [CampaignResponse.model_validate(c) for c in result.scalars().all()]


@router.post("/campaigns", response_model=CampaignResponse, status_code=201)
async def create_campaign(
    payload: CampaignCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await get_owned_job(db, payload.job_role_id, current_user.id)
    campaign = OutreachCampaign(**payload.model_dump())
    db.add(campaign)
    await db.flush()
    return CampaignResponse.model_validate(campaign)


@router.get("/campaigns/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(
    campaign_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    campaign = await get_owned_campaign(db, campaign_id, current_user.id)
    return CampaignResponse.model_validate(campaign)


@router.get("/campaigns/{campaign_id}/messages", response_model=List[MessageResponse])
async def list_campaign_messages(
    campaign_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await get_owned_campaign(db, campaign_id, current_user.id)
    result = await db.execute(
        select(OutreachMessage)
        .where(OutreachMessage.campaign_id == campaign_id)
        .order_by(OutreachMessage.created_at.desc())
    )
    return [MessageResponse.model_validate(m) for m in result.scalars().all()]


@router.get("/messages", response_model=List[MessageResponse])
async def list_all_messages(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(OutreachMessage).where(message_scope(current_user.id))
        .order_by(OutreachMessage.created_at.desc()).limit(100)
    )
    return [MessageResponse.model_validate(m) for m in result.scalars().all()]


@router.get("/messages/{message_id}", response_model=MessageResponse)
async def get_message(
    message_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    message = await get_owned_message(db, message_id, current_user.id)
    return MessageResponse.model_validate(message)


@router.patch("/messages/{message_id}/approve", response_model=MessageResponse)
async def approve_message(
    message_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await get_owned_message(db, message_id, current_user.id)
    await engager.approve_and_queue(str(message_id), db)
    result = await db.execute(select(OutreachMessage).where(OutreachMessage.id == message_id))
    message = result.scalar_one_or_none()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return MessageResponse.model_validate(message)


@router.patch("/messages/{message_id}", response_model=MessageResponse)
async def update_message(
    message_id: UUID,
    payload: MessageUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Edit a message's subject or body. Only possible before it has been sent."""
    message = await get_owned_message(db, message_id, current_user.id)
    if message.sent_at is not None:
        raise HTTPException(status_code=409, detail="This message has already been sent and can't be edited")
    if payload.body is not None and not payload.body.strip():
        raise HTTPException(status_code=422, detail="The message body can't be empty")
    if payload.subject is not None:
        message.subject = payload.subject.strip()
    if payload.body is not None:
        message.body = payload.body.strip()
    await db.flush()
    await db.refresh(message)
    return MessageResponse.model_validate(message)


_SEND_ERRORS = {
    "not_found": (404, "Message not found"),
    "not_configured": (409, "Email sending isn't set up (SENDGRID_API_KEY). Copy the message, send it from your "
                            "own email, then use 'Mark as sent'."),
    "no_email": (422, "This candidate has no email address"),
    "opted_out": (409, "This candidate opted out of contact"),
    "send_failed": (502, "The email provider rejected the message"),
}


@router.patch("/messages/{message_id}/send", response_model=MessageResponse)
async def send_message(
    message_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send the message by email. Fails clearly instead of pretending when email isn't configured."""
    await get_owned_message(db, message_id, current_user.id)
    result = await engager.send_message(str(message_id), db, recruiter_name=current_user.full_name)
    if "error" in result:
        code, detail = _SEND_ERRORS.get(result["error"], (500, "Sending failed"))
        if result.get("detail"):
            detail = f"{detail}: {result['detail']}"
        raise HTTPException(status_code=code, detail=detail)
    message = await db.get(OutreachMessage, message_id)
    await db.refresh(message)
    return MessageResponse.model_validate(message)


@router.patch("/messages/{message_id}/outcome", response_model=MessageResponse)
async def record_outcome(
    message_id: UUID,
    payload: MessageOutcome,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Record what really happened: sent by hand, replied (interested or not), bounced, opted out."""
    await get_owned_message(db, message_id, current_user.id)
    result = await engager.mark_outcome(str(message_id), payload.outcome, db, positive=payload.positive)
    if result.get("error") == "not_found":
        raise HTTPException(status_code=404, detail="Message not found")
    message = await db.get(OutreachMessage, message_id)
    await db.refresh(message)
    return MessageResponse.model_validate(message)
