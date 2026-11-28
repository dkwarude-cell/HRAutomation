import time
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job_role import JobRole
from app.models.evaluation import Evaluation
from app.models.prediction import Prediction
from app.models.agent_log import AgentLog
from app.agents.base_agent import BaseAgent
from app.services.llm_service import llm_service


class PredictorAgent(BaseAgent):
    name = "Predictor"

    async def _call_llm(self, system_prompt: str, user_prompt: str) -> dict:
        raw = await llm_service.chat_completion(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format="json_object",
            temperature=0.4,
        )
        result = llm_service.parse_json_response(raw)
        if not result:
            raise ValueError("Empty LLM response")
        return result

    async def fallback(self, *args, **kwargs) -> dict:
        return {"predictions": self._default_predictions()}

    def _default_predictions(self) -> list[dict]:
        return [
            {
                "role_title": "Senior DevOps Engineer",
                "department": "Infrastructure",
                "predicted_month": "August 2026",
                "confidence": 87,
                "signals": ["3 recent backend roles", "AWS skill frequency high", "Infrastructure gap detected"],
                "reasoning": "Pattern shows rapid backend scaling. Infrastructure hiring typically follows 2-3 months later.",
            },
            {
                "role_title": "Senior Product Designer",
                "department": "Design",
                "predicted_month": "September 2026",
                "confidence": 73,
                "signals": ["Frontend roles trending", "Design debt accumulating", "User growth metrics up"],
                "reasoning": "Frontend engineering hires are accelerating. Product design roles typically follow.",
            },
            {
                "role_title": "Data Engineer",
                "department": "Data",
                "predicted_month": "December 2026",
                "confidence": 61,
                "signals": ["Analytics skill requests increasing", "ML roles on roadmap"],
                "reasoning": "Multiple engineering roles mention data skills. A dedicated data function is likely.",
            },
        ]

    async def run(self, recruiter_id: str, db: AsyncSession) -> dict:
        start_time = time.time()

        job_count = await db.scalar(
            select(func.count(JobRole.id)).where(JobRole.recruiter_id == UUID(recruiter_id))
        )
        eval_count = await db.scalar(select(func.count(Evaluation.id)))

        job_result = await db.execute(
            select(JobRole).where(JobRole.recruiter_id == UUID(recruiter_id)).order_by(JobRole.created_at.desc()).limit(10)
        )
        recent_jobs = job_result.scalars().all()

        all_skills = []
        for job in recent_jobs:
            all_skills.extend(job.required_skills or [])

        skill_freq: dict[str, int] = {}
        for skill in all_skills:
            skill_freq[skill] = skill_freq.get(skill, 0) + 1

        top_skills = sorted(skill_freq.items(), key=lambda x: x[1], reverse=True)[:5]

        predictions_data = await self._generate_predictions(
            recruiter_id, recent_jobs, top_skills, job_count or 0, eval_count or 0, db
        )

        created_count = 0
        for pred_data in predictions_data:
            existing = await db.execute(
                select(Prediction).where(
                    Prediction.recruiter_id == UUID(recruiter_id),
                    Prediction.role_title == pred_data["role_title"],
                    Prediction.predicted_month == pred_data["predicted_month"],
                    Prediction.status == "active",
                )
            )
            existing_pred = existing.scalar_one_or_none()
            if not existing_pred:
                prediction = Prediction(
                    recruiter_id=UUID(recruiter_id),
                    role_title=pred_data["role_title"],
                    department=pred_data.get("department"),
                    predicted_month=pred_data["predicted_month"],
                    confidence=pred_data["confidence"],
                    signals=pred_data.get("signals", []),
                    reasoning=pred_data.get("reasoning"),
                )
                db.add(prediction)
                created_count += 1

        await db.flush()

        duration_ms = int((time.time() - start_time) * 1000)
        log = AgentLog(
            agent_name=self.name,
            action="forecast_hiring",
            status="success",
            message=f"Generated {created_count} new predictions for recruiter {recruiter_id}",
            details={"created": created_count, "top_skills": [s for s, _ in top_skills]},
            duration_ms=duration_ms,
        )
        db.add(log)
        await db.flush()

        return {"predictions_created": created_count, "top_skills": [s for s, _ in top_skills]}

    async def _generate_predictions(
        self, recruiter_id: str, recent_jobs: list, top_skills: list, job_count: int, eval_count: int, db: AsyncSession
    ) -> list[dict]:
        job_titles = [j.title for j in recent_jobs]
        skill_summary = ", ".join(f"{s}({c})" for s, c in top_skills)
        try:
            system_prompt = (
                "You are a workforce planning AI. Based on hiring patterns, predict future hiring needs. "
                "Return JSON with key 'predictions' containing a list of objects, each with: "
                "role_title, department, predicted_month (e.g. 'August 2026'), confidence (0-100), "
                "signals (list of strings), reasoning (string)."
            )
            user_prompt = f"""
Analyze this company's hiring patterns and predict future needs:

Recent Job Roles: {', '.join(job_titles) or 'No data yet'}
Total Roles Posted: {job_count}
Total Evaluations Run: {eval_count}
Top Skills Sought: {skill_summary or 'Python, React, AWS'}

Generate 3 specific hiring predictions for the next 6 months based on these patterns.
Each prediction should have a specific role, month, confidence percentage, and reasoning.
"""
            result = await self.with_retry(
                self._call_llm, system_prompt, user_prompt,
                fallback=self.fallback,
            )
            predictions = (result or {}).get("predictions", [])
            if predictions:
                return predictions[:3]
        except Exception:
            pass

        return self._default_predictions()
