from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.job_role import JobRole
from app.models.evaluation import Evaluation
from app.models.candidate import Candidate
from app.models.user import User
from app.schemas.job_role import JobRoleCreate, JobRoleResponse, JobRoleUpdate
from app.schemas.evaluation import EvaluationSummary
from app.auth import get_current_user
from app.access import candidate_scope, get_owned_job
from app.agents.orchestrator import orchestrator

router = APIRouter(prefix="/jobs", tags=["jobs"])


async def _run_pipeline(job_role_id: str, force: bool = False):
    from app.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        try:
            await orchestrator.on_job_role_created(job_role_id, db, force=force)
            await db.commit()
        except Exception as e:
            await db.rollback()
            print(f"Pipeline error for job {job_role_id}: {e}")


@router.get("", response_model=List[JobRoleResponse])
async def list_jobs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(JobRole)
        .where(JobRole.recruiter_id == current_user.id)
        .order_by(JobRole.created_at.desc())
    )
    return [JobRoleResponse.model_validate(j) for j in result.scalars().all()]


@router.post("", response_model=JobRoleResponse, status_code=201)
async def create_job(
    payload: JobRoleCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job_role = JobRole(**payload.model_dump(), recruiter_id=current_user.id)
    db.add(job_role)
    await db.flush()
    job_id = str(job_role.id)
    response = JobRoleResponse.model_validate(job_role)
    background_tasks.add_task(_run_pipeline, job_id)
    return response


@router.get("/{job_id}", response_model=JobRoleResponse)
async def get_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(JobRole).where(JobRole.id == job_id, JobRole.recruiter_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job role not found")
    return JobRoleResponse.model_validate(job)


@router.patch("/{job_id}", response_model=JobRoleResponse)
async def update_job(
    job_id: UUID,
    payload: JobRoleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(JobRole).where(JobRole.id == job_id, JobRole.recruiter_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job role not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(job, key, value)

    await db.flush()
    await db.refresh(job)  # reload server-generated columns (updated_at) before serialising
    return JobRoleResponse.model_validate(job)


@router.delete("/{job_id}", status_code=204)
async def delete_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(JobRole).where(JobRole.id == job_id, JobRole.recruiter_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job role not found")
    await db.delete(job)
    await db.flush()


COMMON_SKILLS = [
    "Python", "JavaScript", "TypeScript", "React", "Next.js", "Node.js", "Go", "Rust",
    "Java", "Kotlin", "Swift", "C++", "C#", ".NET", "Ruby", "Rails", "Django", "FastAPI",
    "Flask", "Express", "Vue", "Angular", "Svelte", "GraphQL", "REST", "gRPC",
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Cassandra", "DynamoDB", "Elasticsearch",
    "Kafka", "RabbitMQ", "AWS", "GCP", "Azure", "Docker", "Kubernetes", "Terraform",
    "Ansible", "Jenkins", "GitHub Actions", "CI/CD", "Linux", "Bash", "Microservices",
    "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "NLP", "Computer Vision",
    "Data Engineering", "Spark", "Airflow", "dbt", "Snowflake", "BigQuery",
    "iOS", "Android", "React Native", "Flutter", "DevOps", "SRE", "Security",
]


@router.get("/skills-taxonomy")
async def skills_taxonomy(current_user: User = Depends(get_current_user)):
    return {"skills": COMMON_SKILLS}


@router.get("/preview")
async def preview_matches(
    skills: str = "",
    experience_min: float = 0,
    experience_max: float = 99,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    skill_list = [s.strip() for s in skills.split(",") if s.strip()]
    from sqlalchemy import select as sa_select, func as sa_func
    query = sa_select(sa_func.count(Candidate.id)).where(
        candidate_scope(current_user.id),
        Candidate.years_experience >= experience_min,
        Candidate.years_experience <= experience_max,
    )
    total = await db.scalar(query) or 0

    matched = 0
    if skill_list:
        for cand in (await db.execute(
            sa_select(Candidate).where(
                candidate_scope(current_user.id),
                Candidate.years_experience >= experience_min,
                Candidate.years_experience <= experience_max,
            ).limit(1000)
        )).scalars().all():
            have = {str(x).lower() for x in (cand.skills or [])}
            if any(s.lower() in have for s in skill_list):
                matched += 1
    else:
        matched = total

    return {
        "estimated_matches": matched,
        "total_candidates": total,
        "skills": skill_list,
    }


class ExtractSkillsRequest(BaseModel):
    job_description: str


@router.post("/extract-skills")
async def extract_skills(
    payload: ExtractSkillsRequest,
    current_user: User = Depends(get_current_user),
):
    from app.services.llm_service import llm_service
    try:
        raw = await llm_service.chat_completion(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Extract a list of technical skills from a job description. Return JSON: {\"skills\": [\"...\"]}."},
                {"role": "user", "content": payload.job_description[:4000]},
            ],
            response_format="json_object",
            temperature=0.1,
        )
        result = llm_service.parse_json_response(raw) or {}
        skills = result.get("skills", [])
        return {"skills": skills[:20]}
    except Exception:
        # Fallback: keyword match against common skills
        text_lower = payload.job_description.lower()
        found = [s for s in COMMON_SKILLS if s.lower() in text_lower]
        return {"skills": found[:20]}


@router.get("/{job_id}/shortlist", response_model=List[EvaluationSummary])
async def get_shortlist(
    job_id: UUID,
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await get_owned_job(db, job_id, current_user.id)
    result = await db.execute(
        select(Evaluation, Candidate)
        .join(Candidate, Evaluation.candidate_id == Candidate.id)
        .where(Evaluation.job_role_id == job_id)
        .order_by(Evaluation.overall_score.desc())
        .limit(limit)
    )
    rows = result.all()
    return [
        EvaluationSummary(
            id=ev.id,
            candidate_id=cand.id,
            candidate_name=cand.full_name,
            candidate_role=cand.current_role,
            candidate_company=cand.current_company,
            candidate_skills=cand.skills or [],
            overall_score=ev.overall_score,
            technical_score=ev.technical_score,
            experience_score=ev.experience_score,
            status=ev.status,
            similarity_score=ev.similarity_score,
        )
        for ev, cand in rows
    ]


@router.post("/{job_id}/match", status_code=202)
async def match_now(
    job_id: UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Match and score the recruiter's candidates against this role now (e.g. right after
    adding candidates), skipping Scout's cooldown. Runs in the background."""
    await get_owned_job(db, job_id, current_user.id)
    background_tasks.add_task(_run_pipeline, str(job_id), True)
    return {"status": "started", "job_role_id": str(job_id)}


@router.get("/{job_id}/weights")
async def scoring_weights(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """How the Evaluator currently weighs each dimension for this role, and how much
    rejection feedback has shaped it (weights adapt after 10 rejections with reasons)."""
    from app.agents.evaluator import DEFAULT_WEIGHTS, EvaluatorAgent
    from app.models.evaluator_feedback import EvaluatorFeedback
    await get_owned_job(db, job_id, current_user.id)
    weights = await EvaluatorAgent()._load_weights(str(job_id))
    rows = (await db.execute(
        select(EvaluatorFeedback.dimension_scores).where(
            EvaluatorFeedback.job_role_id == job_id, EvaluatorFeedback.feedback_type == "rejection")
    )).scalars().all()
    by_dimension: dict[str, int] = {}
    for d in rows:
        dim = (d or {}).get("flagged_dimension", "technical")
        by_dimension[dim] = by_dimension.get(dim, 0) + 1
    return {
        "weights": weights,
        "default": DEFAULT_WEIGHTS,
        "recalibrated": any(abs(weights.get(k, 0) - v) > 1e-6 for k, v in DEFAULT_WEIGHTS.items()),
        "rejections": len(rows),
        "rejections_needed": 10,
        "rejections_by_dimension": by_dimension,
    }
