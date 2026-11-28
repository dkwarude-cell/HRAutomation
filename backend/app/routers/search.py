from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.candidate import Candidate
from app.models.job_role import JobRole
from app.models.outreach import OutreachMessage
from app.models.user import User
from app.auth import get_current_user
from app.access import candidate_scope, message_scope

router = APIRouter(prefix="/search", tags=["search"])


class CandidateResult(BaseModel):
    id: str
    name: str
    role: Optional[str] = None
    company: Optional[str] = None
    skills: List[str] = []
    score: Optional[float] = None


class JobResult(BaseModel):
    id: str
    title: str
    department: Optional[str] = None
    status: Optional[str] = None


class MessageResult(BaseModel):
    id: str
    subject: Optional[str] = None
    status: Optional[str] = None
    candidate_id: Optional[str] = None


class SearchResponse(BaseModel):
    candidates: List[CandidateResult]
    jobs: List[JobResult]
    messages: List[MessageResult]
    query: str


@router.get("", response_model=SearchResponse)
async def global_search(
    q: str = Query("", min_length=0),
    type: str = Query("candidates,jobs,outreach"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Global search across candidates, job roles, and outreach messages.
    Returns up to 5 results per type.
    """
    search_types = [t.strip() for t in type.split(",")]
    q = q.strip()

    candidates: List[CandidateResult] = []
    jobs: List[JobResult] = []
    messages: List[MessageResult] = []

    if not q:
        return SearchResponse(candidates=candidates, jobs=jobs, messages=messages, query=q)

    pattern = f"%{q}%"

    # Search candidates
    if "candidates" in search_types:
        result = await db.execute(
            select(Candidate)
            .where(
                candidate_scope(current_user.id),
                or_(
                    Candidate.full_name.ilike(pattern),
                    Candidate.current_company.ilike(pattern),
                    Candidate.current_role.ilike(pattern),
                )
            )
            .limit(5)
        )
        for c in result.scalars().all():
            candidates.append(CandidateResult(
                id=str(c.id),
                name=c.full_name,
                role=c.current_role,
                company=c.current_company,
                skills=(c.skills or [])[:5],
            ))

    # Search jobs (only user's jobs)
    if "jobs" in search_types:
        result = await db.execute(
            select(JobRole)
            .where(
                JobRole.recruiter_id == current_user.id,
                JobRole.title.ilike(pattern),
            )
            .limit(5)
        )
        for j in result.scalars().all():
            jobs.append(JobResult(
                id=str(j.id),
                title=j.title,
                department=j.department,
                status=j.status,
            ))

    # Search outreach messages by candidate name (join needed)
    if "outreach" in search_types:
        result = await db.execute(
            select(OutreachMessage, Candidate)
            .join(Candidate, OutreachMessage.candidate_id == Candidate.id)
            .where(message_scope(current_user.id), Candidate.full_name.ilike(pattern))
            .limit(5)
        )
        for msg, cand in result.all():
            messages.append(MessageResult(
                id=str(msg.id),
                subject=msg.subject,
                status=msg.status,
                candidate_id=str(cand.id),
            ))

    return SearchResponse(candidates=candidates, jobs=jobs, messages=messages, query=q)
