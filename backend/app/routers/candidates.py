from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.user import User
from app.schemas.candidate import CandidateCreate, CandidateResponse, CandidateList
from app.schemas.evaluation import EvaluationResponse
from app.auth import get_current_user
from app.access import candidate_scope, evaluation_scope, get_owned_candidate, get_owned_job
from app.services.embedding_service import embedding_service

router = APIRouter(prefix="/candidates", tags=["candidates"])
candidate_portal_router = APIRouter(prefix="/candidate", tags=["candidate-portal"])


@candidate_portal_router.get("/opportunities")
async def list_opportunities(
    candidate_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
):
    await get_owned_candidate(db, candidate_id, current_user.id)
    result = await db.execute(
        select(Evaluation)
        .where(Evaluation.candidate_id == candidate_id, evaluation_scope(current_user.id))
        .order_by(Evaluation.overall_score.desc())
    )
    evaluations = result.scalars().all()
    return [EvaluationResponse.model_validate(e) for e in evaluations]


@candidate_portal_router.post("/express-interest")
async def express_interest(
    evaluation_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Evaluation).where(Evaluation.id == evaluation_id))
    evaluation = result.scalar_one_or_none()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    evaluation.status = "interested"
    await db.flush()
    return {"status": "interested", "evaluation_id": str(evaluation_id)}


@router.get("", response_model=CandidateList)
async def list_candidates(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    skills: Optional[str] = Query(None, description="Comma-separated skills"),
    min_exp: Optional[float] = Query(None),
    max_exp: Optional[float] = Query(None),
    location: Optional[str] = Query(None),
    min_activity: Optional[float] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Candidate).where(candidate_scope(current_user.id))

    if skills:
        skill_list = [s.strip() for s in skills.split(",") if s.strip()]
        for skill in skill_list:
            query = query.where(
                Candidate.skills.cast(type_=None).astext.ilike(f"%{skill}%")
            )

    if min_exp is not None:
        query = query.where(Candidate.years_experience >= min_exp)
    if max_exp is not None:
        query = query.where(Candidate.years_experience <= max_exp)
    if location:
        query = query.where(Candidate.location.ilike(f"%{location}%"))
    if min_activity is not None:
        query = query.where(Candidate.activity_score >= min_activity)
    if search:
        query = query.where(
            or_(
                Candidate.full_name.ilike(f"%{search}%"),
                Candidate.current_company.ilike(f"%{search}%"),
                Candidate.current_role.ilike(f"%{search}%"),
            )
        )

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar()

    offset = (page - 1) * page_size
    query = query.order_by(Candidate.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    candidates = result.scalars().all()

    return CandidateList(
        total=total or 0,
        page=page,
        page_size=page_size,
        items=[CandidateResponse.model_validate(c) for c in candidates],
    )


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(
    candidate_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = await get_owned_candidate(db, candidate_id, current_user.id)
    return CandidateResponse.model_validate(candidate)


@router.post("", response_model=CandidateResponse, status_code=201)
async def create_candidate(
    payload: CandidateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = payload.model_dump()
    if data.get("email"):
        data["email"] = data["email"].strip().lower()
        duplicate = await db.scalar(select(Candidate.id).where(candidate_scope(current_user.id),
                                                               Candidate.email == data["email"]))
        if duplicate:
            raise HTTPException(status_code=409, detail="A candidate with this email is already in your talent pool")
    candidate = Candidate(**data, owner_id=current_user.id)

    text = f"{candidate.full_name} {candidate.current_role or ''} {candidate.bio or ''} {' '.join(candidate.skills or [])}"
    try:
        candidate.embedding = embedding_service.encode(text)
    except Exception:
        pass

    db.add(candidate)
    await db.flush()
    return CandidateResponse.model_validate(candidate)


@router.get("/{candidate_id}/journey")
async def get_candidate_journey(
    candidate_id: UUID,
    job_role_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.services.journey_service import journey_service
    await get_owned_candidate(db, candidate_id, current_user.id)
    await get_owned_job(db, job_role_id, current_user.id)
    events = await journey_service.get_journey(str(candidate_id), str(job_role_id), db)
    return [
        {
            "id": str(e.id),
            "event_type": e.event_type,
            "event_data": e.event_data,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in events
    ]


@router.get("/{candidate_id}/evaluation", response_model=List[EvaluationResponse])
async def get_candidate_evaluations(
    candidate_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await get_owned_candidate(db, candidate_id, current_user.id)
    result = await db.execute(
        select(Evaluation)
        .where(Evaluation.candidate_id == candidate_id, evaluation_scope(current_user.id))
        .order_by(Evaluation.overall_score.desc())
    )
    evaluations = result.scalars().all()
    return [EvaluationResponse.model_validate(e) for e in evaluations]
