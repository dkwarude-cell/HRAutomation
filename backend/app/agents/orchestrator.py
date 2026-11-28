from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.scout import ScoutAgent
from app.agents.evaluator import EvaluatorAgent
from app.agents.engager import EngagerAgent
from app.agents.predictor import PredictorAgent
from app.models.agent_log import AgentLog


class AgentOrchestrator:
    def __init__(self):
        self.scout = ScoutAgent()
        self.evaluator = EvaluatorAgent()
        self.engager = EngagerAgent()
        self.predictor = PredictorAgent()

    async def on_job_role_created(self, job_role_id: str, db: AsyncSession, force: bool = False) -> dict:
        results = {}

        log_start = AgentLog(
            agent_name="Orchestrator",
            action="pipeline_start",
            job_role_id=UUID(job_role_id),
            status="running",
            message=f"Starting Scout → Evaluator pipeline for job {job_role_id}",
        )
        db.add(log_start)
        await db.flush()

        try:
            scout_result = await self.scout.run(job_role_id, db, force=force)
            results["scout"] = scout_result
        except Exception as e:
            results["scout"] = {"error": str(e)}
            return results

        try:
            eval_result = await self.evaluator.run(job_role_id, db)
            results["evaluator"] = eval_result
        except Exception as e:
            results["evaluator"] = {"error": str(e)}

        log_done = AgentLog(
            agent_name="Orchestrator",
            action="pipeline_complete",
            job_role_id=UUID(job_role_id),
            status="success",
            message=f"Pipeline complete: {results.get('scout', {}).get('matched_candidates', 0)} matched, "
                    f"{results.get('evaluator', {}).get('shortlisted', 0)} shortlisted",
        )
        db.add(log_done)
        await db.flush()

        return results

    async def on_candidate_approved(self, evaluation_id: str, db: AsyncSession) -> dict:
        try:
            draft_result = await self.engager.draft_message(evaluation_id, db)

            log = AgentLog(
                agent_name="Orchestrator",
                action="candidate_approved",
                status="success",
                message=f"Outreach drafted for evaluation {evaluation_id}",
            )
            db.add(log)
            await db.flush()

            return {"engager": draft_result}
        except Exception as e:
            log = AgentLog(
                agent_name="Orchestrator",
                action="candidate_approved",
                status="error",
                message=str(e),
            )
            db.add(log)
            await db.flush()
            return {"error": str(e)}


orchestrator = AgentOrchestrator()
