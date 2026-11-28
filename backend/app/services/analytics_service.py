"""Dashboard and analytics numbers. Every figure is computed from the recruiter's own
data (their jobs, their candidates, their messages); nothing is estimated or invented."""
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.access import candidate_scope, evaluation_scope, log_scope, message_scope
from app.models.agent_log import AgentLog
from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.job_role import JobRole
from app.models.outreach import OutreachMessage
from app.schemas.dashboard import ActivityItem, DashboardShortlist, MetricsResponse

SENT_STATES = ("sent", "opened", "replied", "bounced", "opted_out")


def _time_ago(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    seconds = int((datetime.now(timezone.utc) - dt).total_seconds())
    if seconds < 60:
        return f"{seconds}s ago"
    if seconds < 3600:
        return f"{seconds // 60}m ago"
    if seconds < 86400:
        return f"{seconds // 3600}h ago"
    return f"{seconds // 86400}d ago"


class AnalyticsService:
    async def get_dashboard_metrics(self, recruiter_id: UUID, db: AsyncSession) -> MetricsResponse:
        ev = evaluation_scope(recruiter_id)
        msg = message_scope(recruiter_id)
        count = lambda q: db.scalar(q)  # noqa: E731

        total_candidates = await count(select(func.count(Candidate.id)).where(candidate_scope(recruiter_id)))
        high_score = await count(select(func.count(Evaluation.id)).where(ev, Evaluation.overall_score >= 75))
        sent = await count(select(func.count(OutreachMessage.id)).where(msg, OutreachMessage.sent_at.isnot(None)))
        opened = await count(select(func.count(OutreachMessage.id)).where(msg, OutreachMessage.opened_at.isnot(None)))
        replied = await count(select(func.count(OutreachMessage.id)).where(msg, OutreachMessage.replied_at.isnot(None)))
        total_evaluations = await count(select(func.count(Evaluation.id)).where(ev))
        shortlisted = await count(select(func.count(Evaluation.id)).where(ev, Evaluation.status == "shortlisted"))

        # Real time to shortlist: job created -> candidate shortlisted, averaged.
        avg_seconds = await db.scalar(
            select(func.avg(func.extract("epoch", Evaluation.created_at - JobRole.created_at)))
            .join(JobRole, JobRole.id == Evaluation.job_role_id)
            .where(ev, Evaluation.status.in_(("shortlisted", "approved")))
        )
        return MetricsResponse(
            total_candidates=total_candidates or 0,
            high_score_matches=high_score or 0,
            outreach_sent=sent or 0,
            outreach_opened=opened or 0,
            outreach_replied=replied or 0,
            avg_time_to_shortlist_hours=round(float(avg_seconds) / 3600, 1) if avg_seconds is not None else None,
            total_evaluations=total_evaluations or 0,
            shortlisted_count=shortlisted or 0,
        )

    async def get_activity_feed(self, recruiter_id: UUID, db: AsyncSession, limit: int = 20) -> list[ActivityItem]:
        result = await db.execute(
            select(AgentLog).where(log_scope(recruiter_id)).order_by(AgentLog.created_at.desc()).limit(limit)
        )
        return [ActivityItem(id=str(log.id), agent=log.agent_name, action=log.action, message=log.message,
                             status=log.status, time_ago=_time_ago(log.created_at), created_at=log.created_at)
                for log in result.scalars().all()]

    async def get_shortlist(self, recruiter_id: UUID, job_role_id: Optional[UUID], db: AsyncSession,
                            limit: int = 5) -> list[DashboardShortlist]:
        query = (
            select(Evaluation, Candidate)
            .join(Candidate, Evaluation.candidate_id == Candidate.id)
            .where(evaluation_scope(recruiter_id), Evaluation.overall_score >= 70)
            .order_by(Evaluation.overall_score.desc())
            .limit(limit)
        )
        if job_role_id:
            query = query.where(Evaluation.job_role_id == job_role_id)
        rows = (await db.execute(query)).all()
        return [DashboardShortlist(
            evaluation_id=e.id, candidate_id=c.id, candidate_name=c.full_name, candidate_role=c.current_role,
            candidate_company=c.current_company, candidate_skills=c.skills or [], overall_score=e.overall_score,
            technical_score=e.technical_score, experience_score=e.experience_score,
            similarity_score=e.similarity_score, status=e.status, rank=rank,
        ) for rank, (e, c) in enumerate(rows, start=1)]

    async def get_weekly_metrics(self, recruiter_id: UUID, db: AsyncSession) -> list[dict]:
        """Per-day counts for the last 7 days."""
        now = datetime.now(timezone.utc)
        results: list[dict] = []
        for i in range(6, -1, -1):
            day = (now - timedelta(days=i)).date()
            start = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
            end = start + timedelta(days=1)
            in_day = lambda col: (col >= start, col < end)  # noqa: E731
            results.append({
                "date": day.isoformat(),
                "indexed": int(await db.scalar(select(func.count(Candidate.id)).where(
                    candidate_scope(recruiter_id), *in_day(Candidate.created_at))) or 0),
                "scored": int(await db.scalar(select(func.count(Evaluation.id)).where(
                    evaluation_scope(recruiter_id), *in_day(Evaluation.created_at))) or 0),
                "messages_sent": int(await db.scalar(select(func.count(OutreachMessage.id)).where(
                    message_scope(recruiter_id), *in_day(OutreachMessage.sent_at))) or 0),
                "replies": int(await db.scalar(select(func.count(OutreachMessage.id)).where(
                    message_scope(recruiter_id), *in_day(OutreachMessage.replied_at))) or 0),
            })
        return results

    async def get_funnel(self, recruiter_id: UUID, db: AsyncSession) -> dict:
        """The recruiter's real pipeline: candidates -> scored -> shortlisted -> contacted -> replied."""
        ev = evaluation_scope(recruiter_id)
        msg = message_scope(recruiter_id)
        return {
            "candidates": int(await db.scalar(select(func.count(Candidate.id)).where(candidate_scope(recruiter_id))) or 0),
            "scored": int(await db.scalar(select(func.count(func.distinct(Evaluation.candidate_id))).where(ev)) or 0),
            "shortlisted": int(await db.scalar(select(func.count(func.distinct(Evaluation.candidate_id))).where(
                ev, Evaluation.status.in_(("shortlisted", "approved")))) or 0),
            "contacted": int(await db.scalar(select(func.count(func.distinct(OutreachMessage.candidate_id))).where(
                msg, OutreachMessage.sent_at.isnot(None))) or 0),
            "replied": int(await db.scalar(select(func.count(func.distinct(OutreachMessage.candidate_id))).where(
                msg, OutreachMessage.replied_at.isnot(None))) or 0),
        }

    async def get_match_score_distribution(self, recruiter_id: UUID, job_role_id: Optional[UUID],
                                           db: AsyncSession) -> list[dict]:
        """Evaluations bucketed by overall score (0-9, 10-19, ..., 90-100)."""
        query = (select((func.floor(Evaluation.overall_score / 10) * 10).label("bucket"),
                        func.count(Evaluation.id).label("count"))
                 .where(evaluation_scope(recruiter_id)).group_by("bucket"))
        if job_role_id:
            query = query.where(Evaluation.job_role_id == job_role_id)
        buckets = {min(90, int(r.bucket or 0)): int(r.count) for r in (await db.execute(query)).all()}
        return [{"score_range": f"{lo}-{lo + 9 if lo < 90 else 100}", "count": buckets.get(lo, 0)}
                for lo in range(0, 100, 10)]


analytics_service = AnalyticsService()
