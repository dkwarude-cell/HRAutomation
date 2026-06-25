import json
import os
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.evaluation import Evaluation
from app.models.candidate import Candidate
from app.models.job_role import JobRole
from app.core.logging import logger

DATA_DIR = Path(os.getenv("FINE_TUNE_DATA_DIR", "/app/data/fine_tune"))


class FineTuneCollector:
    """Collects evaluation outcomes to build LLM fine-tuning datasets."""

    def build_evaluation_prompt(self, candidate: Candidate, job_role: JobRole) -> str:
        """Build the user prompt string used during evaluation."""
        candidate_skills = candidate.skills or []
        required_skills = job_role.required_skills or []
        skill_overlap = len(set(candidate_skills) & set(required_skills))
        skill_overlap_pct = (skill_overlap / max(len(required_skills), 1)) * 100

        return (
            f"Job Role: {job_role.title}\n"
            f"Department: {job_role.department or 'N/A'}\n"
            f"Required Skills: {', '.join(required_skills)}\n"
            f"Experience Required: {job_role.min_experience}-{job_role.max_experience} years\n"
            f"Description: {job_role.description or 'N/A'}\n\n"
            f"Candidate: {candidate.full_name}\n"
            f"Current Role: {candidate.current_role or 'N/A'}\n"
            f"Current Company: {candidate.current_company or 'N/A'}\n"
            f"Years Experience: {candidate.years_experience}\n"
            f"Skills: {', '.join(candidate_skills)}\n"
            f"Bio: {candidate.bio or 'N/A'}\n"
            f"Assessment Score: {candidate.assessment_score}\n"
            f"Skill Overlap: {skill_overlap_pct:.1f}%\n\n"
            f"Evaluate this candidate for the role. Be realistic and detailed."
        )

    async def record_outcome(
        self,
        evaluation_id: str,
        outcome: str,
        db: AsyncSession,
    ) -> str:
        """Fetch evaluation details and append training example to JSONL file."""
        eval_result = await db.execute(
            select(Evaluation).where(Evaluation.id == UUID(evaluation_id))
        )
        evaluation = eval_result.scalar_one_or_none()
        if not evaluation:
            logger.warning("fine_tune_record_skipped", reason="evaluation_not_found", evaluation_id=evaluation_id)
            return ""

        candidate_result = await db.execute(
            select(Candidate).where(Candidate.id == evaluation.candidate_id)
        )
        candidate = candidate_result.scalar_one_or_none()

        job_result = await db.execute(
            select(JobRole).where(JobRole.id == evaluation.job_role_id)
        )
        job_role = job_result.scalar_one_or_none()

        if not candidate or not job_role:
            return ""

        system_prompt = (
            "You are an expert technical recruiter AI. Evaluate the candidate for the job role. "
            "Return JSON with keys: technical_score (0-100), experience_score (0-100), "
            "culture_score (0-100), assessment_score (0-100), availability_score (0-100), "
            "summary (string), recommendation (string)."
        )
        user_prompt = self.build_evaluation_prompt(candidate, job_role)

        assistant_response = {
            "technical_score": evaluation.technical_score,
            "experience_score": evaluation.experience_score,
            "culture_score": evaluation.culture_score,
            "assessment_score": evaluation.assessment_score,
            "availability_score": evaluation.availability_score,
            "summary": evaluation.llm_summary or "",
            "recommendation": evaluation.llm_recommendation or "",
            "outcome": outcome,
        }

        training_example = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
                {"role": "assistant", "content": json.dumps(assistant_response)},
            ],
            "metadata": {
                "evaluation_id": evaluation_id,
                "outcome": outcome,
                "overall_score": evaluation.overall_score,
                "department": job_role.department or "unknown",
            },
        }

        department = (job_role.department or "general").lower().replace(" ", "_")
        output_path = DATA_DIR / f"{department}.jsonl"
        DATA_DIR.mkdir(parents=True, exist_ok=True)

        with open(output_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(training_example) + "\n")

        logger.info(
            "fine_tune_example_recorded",
            evaluation_id=evaluation_id,
            outcome=outcome,
            file=str(output_path),
        )
        return str(output_path)

    def export_training_data(self) -> str:
        """Combine all department JSONL files into one and return the output path."""
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        output_path = DATA_DIR / "combined_training_data.jsonl"
        lines_written = 0

        with open(output_path, "w", encoding="utf-8") as out_f:
            for jsonl_file in DATA_DIR.glob("*.jsonl"):
                if jsonl_file.name == "combined_training_data.jsonl":
                    continue
                try:
                    with open(jsonl_file, "r", encoding="utf-8") as in_f:
                        for line in in_f:
                            line = line.strip()
                            if line:
                                out_f.write(line + "\n")
                                lines_written += 1
                except Exception as e:
                    logger.error("fine_tune_export_file_failed", file=str(jsonl_file), error=str(e))

        logger.info("fine_tune_export_complete", lines=lines_written, output=str(output_path))
        return str(output_path)


fine_tune_collector = FineTuneCollector()
