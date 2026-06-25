from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.candidate_journey import CandidateJourney
from app.core.logging import logger


class JourneyService:
    """Service for recording and retrieving candidate journey events."""

    async def record_event(
        self,
        candidate_id: str,
        job_role_id: str,
        event_type: str,
        event_data: dict,
        db: AsyncSession,
    ) -> CandidateJourney:
        """Insert a new journey event for a candidate."""
        event = CandidateJourney(
            candidate_id=UUID(candidate_id),
            job_role_id=UUID(job_role_id),
            event_type=event_type,
            event_data=event_data or {},
        )
        db.add(event)
        await db.flush()
        logger.info(
            "journey_event_recorded",
            candidate_id=candidate_id,
            job_role_id=job_role_id,
            event_type=event_type,
        )
        return event

    async def get_journey(
        self,
        candidate_id: str,
        job_role_id: str,
        db: AsyncSession,
    ) -> list[CandidateJourney]:
        """Return all journey events for a candidate+role, ordered by time."""
        result = await db.execute(
            select(CandidateJourney)
            .where(
                CandidateJourney.candidate_id == UUID(candidate_id),
                CandidateJourney.job_role_id == UUID(job_role_id),
            )
            .order_by(CandidateJourney.created_at.asc())
        )
        return result.scalars().all()


journey_service = JourneyService()
