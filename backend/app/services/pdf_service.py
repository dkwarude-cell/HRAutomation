from datetime import datetime
from pathlib import Path
from uuid import UUID

from jinja2 import Environment, FileSystemLoader
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.job_role import JobRole
from app.models.outreach import OutreachMessage
from app.models.prediction import Prediction
from app.models.agent_log import AgentLog
from app.models.user import User
from app.core.logging import logger

TEMPLATES_DIR = Path(__file__).parent.parent.parent / "templates"


class PDFService:
    """Service for generating PDF hiring reports using Jinja2 + WeasyPrint."""

    def __init__(self):
        self._jinja_env = Environment(
            loader=FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=True,
        )

    async def generate_hiring_report(
        self,
        recruiter_id: str,
        job_role_id: str,
        db: AsyncSession,
    ) -> bytes:
        """Generate a PDF hiring report for a job role."""
        job_result = await db.execute(select(JobRole).where(JobRole.id == UUID(job_role_id)))
        job_role = job_result.scalar_one_or_none()

        recruiter_result = await db.execute(select(User).where(User.id == UUID(recruiter_id)))
        recruiter = recruiter_result.scalar_one_or_none()

        # Top 10 candidates
        shortlist_result = await db.execute(
            select(Evaluation, Candidate)
            .join(Candidate, Evaluation.candidate_id == Candidate.id)
            .where(Evaluation.job_role_id == UUID(job_role_id))
            .order_by(Evaluation.overall_score.desc())
            .limit(10)
        )
        shortlist_rows = shortlist_result.all()
        top_candidates = [
            {
                "rank": i + 1,
                "name": c.full_name,
                "company": c.current_company or "",
                "role": c.current_role or "",
                "score": round(e.overall_score, 1),
                "recommendation": e.llm_recommendation or "",
                "status": e.status,
            }
            for i, (e, c) in enumerate(shortlist_rows)
        ]

        # Funnel stats
        total_candidates = await db.scalar(select(func.count(Candidate.id)).where(Candidate.owner_id == UUID(recruiter_id)))
        total_evaluated = await db.scalar(
            select(func.count(Evaluation.id)).where(Evaluation.job_role_id == UUID(job_role_id))
        )
        shortlisted = await db.scalar(
            select(func.count(Evaluation.id)).where(
                Evaluation.job_role_id == UUID(job_role_id),
                Evaluation.status == "shortlisted",
            )
        )
        approved = await db.scalar(
            select(func.count(Evaluation.id)).where(
                Evaluation.job_role_id == UUID(job_role_id),
                Evaluation.status == "approved",
            )
        )
        sent_count = await db.scalar(
            select(func.count(OutreachMessage.id)).where(
                OutreachMessage.status.in_(["sent", "opened", "replied"])
            )
        )

        funnel = [
            {"stage": "Targeted", "count": total_candidates or 0},
            {"stage": "Shortlisted", "count": shortlisted or 0},
            {"stage": "Approved", "count": approved or 0},
            {"stage": "Outreach Sent", "count": sent_count or 0},
        ]

        # Agent activity
        agent_logs_result = await db.execute(
            select(
                AgentLog.agent_name,
                func.count(AgentLog.id).label("runs"),
                func.sum(func.cast(AgentLog.status == "success", type_=None)).label("successes"),
            )
            .group_by(AgentLog.agent_name)
        )
        agent_activity = [
            {
                "agent": row.agent_name,
                "runs": row.runs,
                "success_rate": f"{(row.successes or 0) / max(row.runs, 1) * 100:.0f}%",
            }
            for row in agent_logs_result.all()
        ]

        # Predictions
        preds_result = await db.execute(
            select(Prediction)
            .where(Prediction.recruiter_id == UUID(recruiter_id), Prediction.status == "active")
            .order_by(Prediction.confidence.desc())
            .limit(5)
        )
        predictions = [
            {
                "role": p.role_title,
                "department": p.department or "",
                "month": p.predicted_month,
                "confidence": f"{p.confidence:.0f}%",
            }
            for p in preds_result.scalars().all()
        ]

        context = {
            "job_role": {
                "title": job_role.title if job_role else "Unknown Role",
                "department": job_role.department if job_role else "",
                "location": job_role.location if job_role else "",
                "description": job_role.description if job_role else "",
                "required_skills": job_role.required_skills if job_role else [],
                "min_experience": job_role.min_experience if job_role else 0,
                "max_experience": job_role.max_experience if job_role else 0,
                "employment_type": job_role.employment_type if job_role else "",
            },
            "company_name": recruiter.company if recruiter else "Your Company",
            "recruiter_name": recruiter.full_name if recruiter else "Recruiter",
            "generated_date": datetime.now().strftime("%B %d, %Y"),
            "top_candidates": top_candidates,
            "funnel": funnel,
            "agent_activity": agent_activity,
            "predictions": predictions,
            "total_evaluated": total_evaluated or 0,
        }

        try:
            template = self._jinja_env.get_template("hiring_report.html")
            html_string = template.render(**context)
        except Exception as e:
            logger.error("pdf_template_render_failed", error=str(e))
            raise

        try:
            from weasyprint import HTML
            pdf_bytes = HTML(string=html_string).write_pdf()
            logger.info("pdf_generated", job_role_id=job_role_id, size_bytes=len(pdf_bytes))
            return pdf_bytes
        except Exception as e:
            logger.error("pdf_weasyprint_failed", error=str(e))
            raise


pdf_service = PDFService()
