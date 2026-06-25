from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.outreach import OutreachCampaign, OutreachMessage
from app.models.user import User
from app.schemas.outreach import CampaignCreate, CampaignResponse, MessageResponse
from app.auth import get_current_user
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
        select(OutreachCampaign).order_by(OutreachCampaign.created_at.desc())
    )
    return [CampaignResponse.model_validate(c) for c in result.scalars().all()]


@router.post("/campaigns", response_model=CampaignResponse, status_code=201)
async def create_campaign(
    payload: CampaignCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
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
    result = await db.execute(select(OutreachCampaign).where(OutreachCampaign.id == campaign_id))
    campaign = result.scalar_one_or_none()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return CampaignResponse.model_validate(campaign)


@router.get("/campaigns/{campaign_id}/messages", response_model=List[MessageResponse])
async def list_campaign_messages(
    campaign_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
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
        select(OutreachMessage).order_by(OutreachMessage.created_at.desc()).limit(100)
    )
    return [MessageResponse.model_validate(m) for m in result.scalars().all()]


@router.get("/messages/{message_id}", response_model=MessageResponse)
async def get_message(
    message_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(OutreachMessage).where(OutreachMessage.id == message_id))
    message = result.scalar_one_or_none()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return MessageResponse.model_validate(message)


@router.patch("/messages/{message_id}/approve", response_model=MessageResponse)
async def approve_message(
    message_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await engager.approve_and_queue(str(message_id), db)
    result = await db.execute(select(OutreachMessage).where(OutreachMessage.id == message_id))
    message = result.scalar_one_or_none()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return MessageResponse.model_validate(message)


@router.patch("/messages/{message_id}/send", response_model=MessageResponse)
async def send_message(
    message_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await engager.simulate_send(str(message_id), db)
    result = await db.execute(select(OutreachMessage).where(OutreachMessage.id == message_id))
    message = result.scalar_one_or_none()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return MessageResponse.model_validate(message)
