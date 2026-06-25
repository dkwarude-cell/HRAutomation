from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.prediction import Prediction
from app.models.user import User
from app.auth import get_current_user
from datetime import datetime

router = APIRouter(prefix="/predictions", tags=["predictions"])


class PredictionResponse(BaseModel):
    id: UUID
    recruiter_id: UUID
    role_title: str
    department: str | None = None
    predicted_month: str
    confidence: float
    signals: list
    reasoning: str | None = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=List[PredictionResponse])
async def list_predictions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Prediction)
        .where(
            Prediction.recruiter_id == current_user.id,
            Prediction.status == "active",
        )
        .order_by(Prediction.confidence.desc())
    )
    return [PredictionResponse.model_validate(p) for p in result.scalars().all()]


@router.post("/{prediction_id}/dismiss", response_model=PredictionResponse)
async def dismiss_prediction(
    prediction_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Prediction).where(
            Prediction.id == prediction_id,
            Prediction.recruiter_id == current_user.id,
        )
    )
    prediction = result.scalar_one_or_none()
    if not prediction:
        raise HTTPException(status_code=404, detail="Prediction not found")

    prediction.status = "dismissed"
    await db.flush()
    return PredictionResponse.model_validate(prediction)


@router.post("/{prediction_id}/confirm", response_model=PredictionResponse)
async def confirm_prediction(
    prediction_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Prediction).where(
            Prediction.id == prediction_id,
            Prediction.recruiter_id == current_user.id,
        )
    )
    prediction = result.scalar_one_or_none()
    if not prediction:
        raise HTTPException(status_code=404, detail="Prediction not found")

    prediction.status = "confirmed"
    await db.flush()
    return PredictionResponse.model_validate(prediction)
