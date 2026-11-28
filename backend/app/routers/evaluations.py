from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.evaluation import Evaluation
from app.models.user import User
from app.schemas.evaluation import EvaluationResponse
from app.auth import get_current_user
from app.agents.orchestrator import orchestrator

router = APIRouter(prefix="/evaluations", tags=["evaluations"])


async def _run_engager(evaluation_id: str):
    from app.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        try:
            await orchestrator.on_candidate_approved(evaluation_id, db)
            await db.commit()
        except Exception as e:
            await db.rollback()
            print(f"Engager error for evaluation {evaluation_id}: {e}")


@router.get("/{evaluation_id}", response_model=EvaluationResponse)
async def get_evaluation(
    evaluation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Evaluation).where(Evaluation.id == evaluation_id))
    evaluation = result.scalar_one_or_none()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return EvaluationResponse.model_validate(evaluation)


@router.patch("/{evaluation_id}/approve", response_model=EvaluationResponse)
async def approve_evaluation(
    evaluation_id: UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Evaluation).where(Evaluation.id == evaluation_id))
    evaluation = result.scalar_one_or_none()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")

    evaluation.status = "approved"
    await db.flush()
    await db.refresh(evaluation)  # reload server-generated columns (updated_at) before serialising

    background_tasks.add_task(_run_engager, str(evaluation_id))
    return EvaluationResponse.model_validate(evaluation)


class RejectRequest(BaseModel):
    # One of: skills_mismatch, not_enough_experience, overqualified, culture_mismatch,
    # low_assessment, unavailable. When given, it feeds the Evaluator's feedback loop.
    reason: Optional[str] = None


@router.patch("/{evaluation_id}/reject", response_model=EvaluationResponse)
async def reject_evaluation(
    evaluation_id: UUID,
    payload: Optional[RejectRequest] = Body(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Evaluation).where(Evaluation.id == evaluation_id))
    evaluation = result.scalar_one_or_none()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")

    if payload and payload.reason:
        # Records EvaluatorFeedback, sets status=rejected, recalibrates weights after 10 rejections.
        await orchestrator.evaluator.feedback_loop.process_rejection(str(evaluation_id), payload.reason, db)
    else:
        evaluation.status = "rejected"
        await db.flush()
    await db.refresh(evaluation)
    return EvaluationResponse.model_validate(evaluation)
