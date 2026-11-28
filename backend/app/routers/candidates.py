from typing import Optional, List
from uuid import UUID

import csv
import io

from fastapi import APIRouter, Depends, File, Query, HTTPException, Response, UploadFile
from sqlalchemy import Text, select, func, or_, true as sa_true
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.user import User
from app.schemas.candidate import (CandidateCreate, CandidateImportResult, CandidateList, CandidateResponse,
                                   CandidateUpdate, CVUploadResult, ImportRowIssue)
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


MAX_IMPORT_ROWS = 2000
MAX_UPLOAD_FILES = 50


def _embedding_text(c: Candidate) -> str:
    parts = [c.full_name, c.current_role or "", c.current_company or "", c.bio or "",
             " ".join(c.skills or []), (c.resume_text or "")[:2000]]
    return " ".join(p for p in parts if p)


def _embed(candidate: Candidate) -> None:
    try:
        candidate.embedding = embedding_service.encode(_embedding_text(candidate))
    except Exception:
        candidate.embedding = None   # Scout embeds it later


async def _email_taken(db: AsyncSession, owner_id, email: str, exclude_id=None) -> bool:
    query = select(Candidate.id).where(candidate_scope(owner_id), Candidate.email == email)
    if exclude_id:
        query = query.where(Candidate.id != exclude_id)
    return (await db.scalar(query)) is not None


def _split_skills(value: str) -> list:
    sep = ";" if ";" in value else ","
    return [s.strip() for s in value.split(sep) if s.strip()]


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
            # skills is a JSONB array; match a whole element, case-insensitively
            safe = skill.replace("\\", "").replace("%", "").replace("_", r"\_").replace('"', "")
            query = query.where(Candidate.skills.cast(Text).ilike(f'%"{safe}"%'))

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


@router.get("/skills")
async def skill_counts(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """The most common skills in the recruiter's talent pool, with counts (for filters)."""
    skill = func.jsonb_array_elements_text(Candidate.skills).table_valued("value").alias("skill")
    rows = (await db.execute(
        select(skill.c.value, func.count().label("n"))
        .select_from(Candidate).join(skill, sa_true())
        .where(candidate_scope(current_user.id))
        .group_by(skill.c.value).order_by(func.count().desc(), skill.c.value).limit(limit)
    )).all()
    return [{"skill": r[0], "count": int(r[1])} for r in rows]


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

    _embed(candidate)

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


@router.post("/upload", response_model=list[CVUploadResult])
async def upload_cvs(
    files: list[UploadFile] = File(..., description="CV files: PDF, DOCX, TXT or MD (max 5 MB each)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create candidates from CV files. Each CV is read, its profile extracted and the
    full text stored so the Evaluator can read it."""
    from app.services.cv_parser import CVParseError, parse_cv
    if len(files) > MAX_UPLOAD_FILES:
        raise HTTPException(status_code=413, detail=f"Upload at most {MAX_UPLOAD_FILES} files at a time")
    results: list[CVUploadResult] = []
    for f in files:
        name = f.filename or "cv"
        try:
            parsed = parse_cv(name, await f.read())
        except CVParseError as e:
            results.append(CVUploadResult(file=name, status="error", message=str(e)))
            continue
        if parsed.email and await _email_taken(db, current_user.id, parsed.email):
            results.append(CVUploadResult(file=name, status="duplicate", full_name=parsed.full_name,
                                          message=f"{parsed.email} is already in your talent pool"))
            continue
        fallback_name = name.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").title()
        candidate = Candidate(
            owner_id=current_user.id,
            full_name=parsed.full_name or fallback_name,
            email=parsed.email, phone=parsed.phone, current_role=parsed.current_role,
            years_experience=parsed.years_experience or 0, skills=parsed.skills,
            linkedin_url=parsed.linkedin_url, github_url=parsed.github_url,
            resume_text=parsed.text, source="cv_upload",
        )
        _embed(candidate)
        db.add(candidate)
        await db.flush()
        results.append(CVUploadResult(
            file=name, status="created", candidate_id=str(candidate.id), full_name=candidate.full_name,
            message=None if parsed.full_name else "Name not found in the CV; please check it"))
    return results


_CSV_ALIASES = {
    "full_name": ("full_name", "name", "full name", "candidate"),
    "email": ("email", "e-mail", "email address"),
    "phone": ("phone", "mobile", "phone number"),
    "location": ("location", "city"),
    "current_role": ("current_role", "role", "title", "job title", "current role"),
    "current_company": ("current_company", "company", "employer", "current company"),
    "years_experience": ("years_experience", "years", "experience", "years of experience"),
    "skills": ("skills",),
    "bio": ("bio", "summary", "notes"),
    "linkedin_url": ("linkedin_url", "linkedin"),
    "github_url": ("github_url", "github"),
    "assessment_score": ("assessment_score", "assessment", "test score"),
}


@router.post("/import", response_model=CandidateImportResult)
async def import_candidates_csv(
    file: UploadFile = File(..., description="CSV with a header row; at least a name column"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Bulk-create candidates from a CSV file. Rows with problems are skipped and reported."""
    raw = await file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=422, detail="The CSV has no header row")
    header = {h.strip().lower(): h for h in reader.fieldnames if h}
    columns = {field: next((header[a] for a in aliases if a in header), None)
               for field, aliases in _CSV_ALIASES.items()}
    if not columns["full_name"]:
        raise HTTPException(status_code=422, detail="The CSV needs a 'full_name' (or 'name') column")

    def get(row, field):
        column = columns[field]
        return (row.get(column) or "").strip() if column else ""

    created, skipped, seen = 0, [], set()
    for i, row in enumerate(reader, start=2):
        if i - 1 > MAX_IMPORT_ROWS:
            skipped.append(ImportRowIssue(row=i, reason=f"only the first {MAX_IMPORT_ROWS} rows are imported"))
            break
        name = get(row, "full_name")
        if not name:
            skipped.append(ImportRowIssue(row=i, reason="missing name"))
            continue
        email = get(row, "email").lower() or None
        if email and (email in seen or await _email_taken(db, current_user.id, email)):
            skipped.append(ImportRowIssue(row=i, reason=f"{email} is already in your talent pool"))
            continue
        try:
            years = float(get(row, "years_experience") or 0)
            assessment = float(get(row, "assessment_score") or 0)
        except ValueError:
            skipped.append(ImportRowIssue(row=i, reason="years or assessment score is not a number"))
            continue
        candidate = Candidate(
            owner_id=current_user.id, full_name=name, email=email, phone=get(row, "phone") or None,
            location=get(row, "location") or None, current_role=get(row, "current_role") or None,
            current_company=get(row, "current_company") or None, years_experience=years,
            skills=_split_skills(get(row, "skills")), bio=get(row, "bio") or None,
            linkedin_url=get(row, "linkedin_url") or None, github_url=get(row, "github_url") or None,
            assessment_score=assessment, source="csv_import",
        )
        _embed(candidate)
        db.add(candidate)
        if email:
            seen.add(email)
        created += 1
    await db.flush()
    return CandidateImportResult(created=created, skipped=skipped)


@router.patch("/{candidate_id}", response_model=CandidateResponse)
async def update_candidate(
    candidate_id: UUID,
    payload: CandidateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = await get_owned_candidate(db, candidate_id, current_user.id)
    changes = payload.model_dump(exclude_unset=True)
    if "full_name" in changes and not (changes["full_name"] or "").strip():
        raise HTTPException(status_code=422, detail="Name can't be empty")
    if changes.get("email"):
        changes["email"] = changes["email"].strip().lower()
        if await _email_taken(db, current_user.id, changes["email"], exclude_id=candidate.id):
            raise HTTPException(status_code=409, detail="Another candidate in your pool has this email")
    for key, value in changes.items():
        setattr(candidate, key, value)
    if changes.keys() & {"full_name", "current_role", "current_company", "bio", "skills"}:
        _embed(candidate)
    await db.flush()
    await db.refresh(candidate)
    return CandidateResponse.model_validate(candidate)


@router.delete("/{candidate_id}", status_code=204)
async def delete_candidate(
    candidate_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Permanently erase a candidate with their evaluations and messages (e.g. a privacy request)."""
    candidate = await get_owned_candidate(db, candidate_id, current_user.id)
    await db.delete(candidate)
    await db.flush()
    return Response(status_code=204)
