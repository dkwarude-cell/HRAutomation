"""Account scoping: every candidate, evaluation, message and log belongs to one recruiter.

Routes use these helpers instead of bare queries so one account can never read or
change another account's data. Objects owned by someone else are reported as 404,
the same as objects that don't exist.
"""
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent_log import AgentLog
from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.job_role import JobRole
from app.models.outreach import OutreachCampaign, OutreachMessage


def owned_jobs(user_id: UUID):
    return select(JobRole.id).where(JobRole.recruiter_id == user_id)


def candidate_scope(user_id: UUID):
    """Condition: the candidate belongs to this account's talent pool."""
    return Candidate.owner_id == user_id


def evaluation_scope(user_id: UUID):
    return Evaluation.job_role_id.in_(owned_jobs(user_id))


def campaign_scope(user_id: UUID):
    return OutreachCampaign.job_role_id.in_(owned_jobs(user_id))


def message_scope(user_id: UUID):
    return OutreachMessage.campaign_id.in_(select(OutreachCampaign.id).where(campaign_scope(user_id)))


def log_scope(user_id: UUID):
    return or_(
        AgentLog.recruiter_id == user_id,
        AgentLog.job_role_id.in_(owned_jobs(user_id)),
        AgentLog.candidate_id.in_(select(Candidate.id).where(candidate_scope(user_id))),
    )


async def _one(db: AsyncSession, query, what: str):
    obj = (await db.execute(query)).scalar_one_or_none()
    if obj is None:
        raise HTTPException(status_code=404, detail=f"{what} not found")
    return obj


async def get_owned_job(db: AsyncSession, job_id: UUID, user_id: UUID) -> JobRole:
    return await _one(db, select(JobRole).where(JobRole.id == job_id, JobRole.recruiter_id == user_id), "Job role")


async def get_owned_candidate(db: AsyncSession, candidate_id: UUID, user_id: UUID) -> Candidate:
    return await _one(db, select(Candidate).where(Candidate.id == candidate_id, candidate_scope(user_id)), "Candidate")


async def get_owned_evaluation(db: AsyncSession, evaluation_id: UUID, user_id: UUID) -> Evaluation:
    return await _one(db, select(Evaluation).where(Evaluation.id == evaluation_id, evaluation_scope(user_id)),
                      "Evaluation")


async def get_owned_campaign(db: AsyncSession, campaign_id: UUID, user_id: UUID) -> OutreachCampaign:
    return await _one(db, select(OutreachCampaign).where(OutreachCampaign.id == campaign_id,
                                                         campaign_scope(user_id)), "Campaign")


async def get_owned_message(db: AsyncSession, message_id: UUID, user_id: UUID) -> OutreachMessage:
    return await _one(db, select(OutreachMessage).where(OutreachMessage.id == message_id, message_scope(user_id)),
                      "Message")
