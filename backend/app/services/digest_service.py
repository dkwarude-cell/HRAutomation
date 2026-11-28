from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.services.analytics_service import analytics_service
from app.services.email_service import email_service
from app.core.logging import logger


class DigestService:
    """Service for sending periodic digest emails to recruiters."""

    async def send_weekly_digest(self, recruiter_id: str, db: AsyncSession) -> dict:
        """Fetch metrics and top candidates for a recruiter, then send digest email."""
        result = await db.execute(select(User).where(User.id == UUID(recruiter_id)))
        recruiter = result.scalar_one_or_none()
        if not recruiter:
            logger.warning("digest_skipped", reason="recruiter_not_found", recruiter_id=recruiter_id)
            return {"success": False, "reason": "recruiter_not_found"}

        if not recruiter.email:
            return {"success": False, "reason": "no_email"}

        # Fetch 7-day metrics
        try:
            weekly_metrics = await analytics_service.get_weekly_metrics(UUID(recruiter_id), db)
        except Exception as e:
            logger.error("digest_metrics_failed", recruiter_id=recruiter_id, error=str(e))
            weekly_metrics = {
                "candidates_indexed": 0,
                "shortlisted": 0,
                "messages_sent": 0,
                "replies": 0,
            }

        # Fetch top candidates from shortlist
        top_candidates = []
        try:
            shortlist = await analytics_service.get_shortlist(UUID(recruiter_id), None, db, limit=5)
            top_candidates = [
                {
                    "name": item.candidate_name,
                    "role": item.candidate_role or "",
                    "score": item.overall_score,
                }
                for item in shortlist
            ]
        except Exception as e:
            logger.error("digest_shortlist_failed", recruiter_id=recruiter_id, error=str(e))

        send_result = await email_service.send_daily_digest(
            to=recruiter.email,
            recruiter_name=recruiter.full_name,
            metrics=weekly_metrics,
            top_candidates=top_candidates,
        )

        logger.info(
            "weekly_digest_sent",
            recruiter_id=recruiter_id,
            email=recruiter.email,
            success=send_result.get("success", False),
        )
        return send_result

    async def send_all_digests(self, db: AsyncSession) -> dict:
        """Send weekly digests to all active recruiters."""
        result = await db.execute(select(User).where(User.is_active == True))
        recruiters = result.scalars().all()

        sent = 0
        failed = 0
        for recruiter in recruiters:
            try:
                res = await self.send_weekly_digest(str(recruiter.id), db)
                if res.get("success"):
                    sent += 1
                else:
                    failed += 1
            except Exception as e:
                logger.error("digest_send_failed", recruiter_id=str(recruiter.id), error=str(e))
                failed += 1

        logger.info("all_digests_sent", sent=sent, failed=failed, total=len(recruiters))
        return {"sent": sent, "failed": failed, "total": len(recruiters)}


digest_service = DigestService()
