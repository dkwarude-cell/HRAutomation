import asyncio
import json
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.agent_log import AgentLog
from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.user import User
from app.agents.orchestrator import orchestrator
from app.agents.scout import ScoutAgent
from app.agents.evaluator import EvaluatorAgent
from app.agents.predictor import PredictorAgent
from app.auth import get_current_user, verify_token
from app.access import get_owned_job, log_scope
from app.services.redis_service import redis_service

router = APIRouter(prefix="/agents", tags=["agents"])


class AgentStatusResponse(BaseModel):
    name: str
    status: str
    last_run: Optional[datetime] = None
    total_runs: int
    success_rate: float


class AgentRunRequest(BaseModel):
    job_role_id: Optional[str] = None
    recruiter_id: Optional[str] = None


class QueueStats(BaseModel):
    evaluate_queues: dict
    outreach_queue: int


@router.get("/status", response_model=List[AgentStatusResponse])
async def get_agent_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    agent_names = ["Scout", "Evaluator", "Engager", "Predictor"]
    statuses = []

    for name in agent_names:
        logs_result = await db.execute(
            select(AgentLog)
            .where(AgentLog.agent_name == name, log_scope(current_user.id))
            .order_by(AgentLog.created_at.desc())
            .limit(50)
        )
        logs = logs_result.scalars().all()

        total = len(logs)
        success = sum(1 for l in logs if l.status == "success")
        last_run = logs[0].created_at if logs else None

        statuses.append(AgentStatusResponse(
            name=name,
            status="idle",
            last_run=last_run,
            total_runs=total,
            success_rate=(success / total * 100) if total > 0 else 0,
        ))

    return statuses


@router.post("/scout/run")
async def run_scout(
    payload: AgentRunRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not payload.job_role_id:
        raise HTTPException(status_code=400, detail="job_role_id is required")
    await get_owned_job(db, UUID(payload.job_role_id), current_user.id)
    agent = ScoutAgent()
    result = await agent.run(payload.job_role_id, db)
    return result


@router.post("/evaluator/run")
async def run_evaluator(
    payload: AgentRunRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not payload.job_role_id:
        raise HTTPException(status_code=400, detail="job_role_id is required")
    await get_owned_job(db, UUID(payload.job_role_id), current_user.id)
    agent = EvaluatorAgent()
    result = await agent.run(payload.job_role_id, db)
    return result


@router.post("/predictor/run")
async def run_predictor(
    payload: AgentRunRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Always the caller's own history: running it for another account is not allowed.
    if payload.recruiter_id and payload.recruiter_id != str(current_user.id):
        raise HTTPException(status_code=403, detail="You can only run predictions for your own account")
    recruiter_id = str(current_user.id)
    agent = PredictorAgent()
    result = await agent.run(recruiter_id, db)
    return result


@router.get("/logs")
async def get_agent_logs(
    limit: int = 50,
    agent_name: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(AgentLog).where(log_scope(current_user.id)).order_by(AgentLog.created_at.desc()).limit(min(limit, 200))
    if agent_name:
        query = query.where(AgentLog.agent_name == agent_name)

    result = await db.execute(query)
    logs = result.scalars().all()

    return [
        {
            "id": str(log.id),
            "agent_name": log.agent_name,
            "action": log.action,
            "status": log.status,
            "message": log.message,
            "details": log.details,
            "duration_ms": log.duration_ms,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.get("/fine-tune/export")
async def export_fine_tune_data(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from fastapi.responses import Response
    from app.services.fine_tune_collector import fine_tune_collector
    if current_user.role != "admin":
        # The training file combines decisions from every account on this server.
        raise HTTPException(status_code=403, detail="Only administrators can export training data")
    result = fine_tune_collector.export_training_data()
    if hasattr(result, "__await__"):
        result = await result
    if isinstance(result, (bytes, bytearray)):
        body = bytes(result)
    elif isinstance(result, str):
        # If it's a path, try to read; otherwise treat as JSONL content
        from pathlib import Path
        p = Path(result)
        body = p.read_bytes() if p.exists() else result.encode("utf-8")
    else:
        body = json.dumps(result).encode("utf-8")
    return Response(
        content=body,
        media_type="application/jsonl",
        headers={"Content-Disposition": "attachment; filename=aria_fine_tune.jsonl"},
    )


@router.get("/queue-stats", response_model=QueueStats)
async def get_queue_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models.job_role import JobRole
    job_result = await db.execute(
        select(JobRole.id).where(JobRole.recruiter_id == current_user.id)
    )
    job_ids = [str(row.id) for row in job_result.fetchall()]

    evaluate_queues = {}
    for job_id in job_ids:
        queue_key = f"aria:evaluate:{job_id}"
        length = await redis_service.get_queue_length(queue_key)
        if length > 0:
            evaluate_queues[job_id] = length

    outreach_queue = await redis_service.get_queue_length("aria:outreach:send")

    return QueueStats(evaluate_queues=evaluate_queues, outreach_queue=outreach_queue)


@router.websocket("/ws/agent-events")
async def websocket_agent_events(websocket: WebSocket, token: Optional[str] = None):
    """Live feed of the caller's own agent events. Requires ?token=<access token>."""
    try:
        user_id = UUID(verify_token(token or "")["sub"])
    except Exception:
        await websocket.close(code=4401)   # not authenticated
        return
    await websocket.accept()
    try:
        from app.database import AsyncSessionLocal
        last_log_count = 0
        while True:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(func.count(AgentLog.id)).where(log_scope(user_id))
                )
                current_count = result.scalar() or 0

                if current_count != last_log_count:
                    logs_result = await db.execute(
                        select(AgentLog).where(log_scope(user_id)).order_by(AgentLog.created_at.desc()).limit(5)
                    )
                    logs = logs_result.scalars().all()
                    for log in logs:
                        await websocket.send_json({
                            "type": "agent_log",
                            "agent": log.agent_name,
                            "action": log.action,
                            "status": log.status,
                            "message": log.message,
                            "timestamp": log.created_at.isoformat(),
                        })
                    last_log_count = current_count

            await asyncio.sleep(2)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.close()
        except Exception:
            pass
