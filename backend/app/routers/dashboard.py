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
    return await analytics_service.get_activity_feed(db, limit=limit)


@router.get("/shortlist", response_model=List[DashboardShortlist])
async def get_shortlist(
    job_role_id: Optional[UUID] = Query(None),
    limit: int = Query(5, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await analytics_service.get_shortlist(job_role_id, db, limit=limit)
