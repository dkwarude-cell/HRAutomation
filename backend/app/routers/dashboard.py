from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.dashboard import MetricsResponse, ActivityItem, DashboardShortlist
from app.auth import get_current_user
from app.services.analytics_service import analytics_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await analytics_service.get_dashboard_metrics(current_user.id, db)


@router.get("/activity", response_model=List[ActivityItem])
async def get_activity(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await analytics_service.get_activity_feed(current_user.id, db, limit=limit)


@router.get("/shortlist", response_model=List[DashboardShortlist])
async def get_shortlist(
    job_role_id: Optional[UUID] = Query(None),
    limit: int = Query(5, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await analytics_service.get_shortlist(current_user.id, job_role_id, db, limit=limit)


@router.get("/funnel")
async def get_funnel(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """The account's real pipeline counts, stage by stage."""
    return await analytics_service.get_funnel(current_user.id, db)


@router.get("/weekly")
async def get_weekly(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Candidates added, scored, contacted and replies per day for the last 7 days."""
    return await analytics_service.get_weekly_metrics(current_user.id, db)


@router.get("/score-distribution")
async def get_score_distribution(
    job_role_id: Optional[UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """How many evaluations fall into each 10-point score band."""
    return await analytics_service.get_match_score_distribution(current_user.id, job_role_id, db)


@router.get("/system")
async def system_status(current_user: User = Depends(get_current_user)):
    """Which optional integrations are configured, so the UI can explain what is active."""
    from app.config import settings
    from app.services.email_service import email_service
    from app.services.llm_service import llm_service
    return {
        "ai_scoring": llm_service.configured,
        "email_sending": email_service.configured,
        "slack_digest": bool(settings.slack_bot_token and settings.slack_channel_id),
        "environment": settings.environment,
    }
