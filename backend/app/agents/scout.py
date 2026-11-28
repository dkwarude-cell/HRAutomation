import time
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base_agent import BaseAgent
from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.job_role import JobRole
from app.models.agent_log import AgentLog
from app.services.embedding_service import embedding_service
from app.services.redis_service import redis_service


class ScoutAgent(BaseAgent):
    name = "Scout"
    COOLDOWN_SECONDS = 2 * 60 * 60  # 2 hours

    async def should_run(self, job_role_id: str, redis=None) -> bool:
        """Return False if Scout ran for this job_role within the cooldown window."""
        redis_client = redis or redis_service
        key = f"aria:scout:last_run:{job_role_id}"
        try:
            value = await redis_client.get(key)
            return value is None
        except Exception:
            return True

    async def mark_run_complete(self, job_role_id: str, redis=None) -> None:
        """Set the cooldown key with TTL."""
        redis_client = redis or redis_service
        key = f"aria:scout:last_run:{job_role_id}"
        try:
            await redis_client.set(key, datetime.now(timezone.utc).isoformat(), ex=self.COOLDOWN_SECONDS)
        except Exception:
            pass

    async def is_already_evaluated(self, candidate_id: str, job_role_id: str, db: AsyncSession) -> bool:
        """Check both the evaluations table and the pending Redis queue."""
        try:
            result = await db.execute(
                select(Evaluation.id).where(
                    Evaluation.candidate_id == UUID(candidate_id),
                    Evaluation.job_role_id == UUID(job_role_id),
                )
            )
            if result.scalar_one_or_none():
                return True
        except Exception:
            pass

        try:
            queue_key = f"aria:evaluate:{job_role_id}"
            pending = await redis_service.list_queue(queue_key)
            if candidate_id in pending:
                return True
        except Exception:
            pass
        return False

    async def run(self, job_role_id: str, db: AsyncSession, force: bool = False) -> dict:
        """Match candidates to a role. `force` skips the cooldown (a recruiter asked to match now)."""
        if not force and not await self.should_run(job_role_id):
            await self._log(db, job_role_id, "cooldown_skip", "skipped", "Within 2h cooldown window")
            return {"job_role_id": job_role_id, "status": "skipped", "reason": "cooldown"}

        start_time = time.time()
        try:
            job_result = await db.execute(
                select(JobRole).where(JobRole.id == UUID(job_role_id))
            )
            job_role = job_result.scalar_one_or_none()
            if not job_role:
                return {"error": f"JobRole {job_role_id} not found"}

            job_text = f"{job_role.title} {job_role.department or ''} {job_role.description or ''} {' '.join(job_role.required_skills or [])}"
            try:
                job_embedding = embedding_service.encode(job_text)
                await db.execute(
                    update(JobRole)
                    .where(JobRole.id == job_role.id)
                    .values(embedding=job_embedding)
                )
                await db.flush()
            except Exception as e:
                await self._log(db, job_role_id, "embed_job", "error", str(e))
                job_embedding = None

            owner = job_role.recruiter_id   # only this recruiter's talent pool
            candidates_result = await db.execute(
                select(Candidate).where(Candidate.owner_id == owner, Candidate.embedding.is_(None)).limit(500)
            )
            candidates_without_embedding = candidates_result.scalars().all()

            embedded_count = 0
            if candidates_without_embedding:
                texts = [
                    f"{c.full_name} {c.current_role or ''} {c.current_company or ''} {c.bio or ''} "
                    f"{' '.join(c.skills or [])} {(c.resume_text or '')[:2000]}"
                    for c in candidates_without_embedding
                ]
                try:
                    embeddings = embedding_service.encode_batch(texts)
                    for candidate, emb in zip(candidates_without_embedding, embeddings):
                        await db.execute(
                            update(Candidate)
                            .where(Candidate.id == candidate.id)
                            .values(embedding=emb)
                        )
                    await db.flush()
                    embedded_count = len(candidates_without_embedding)
                except Exception as e:
                    await self._log(db, job_role_id, "embed_candidates", "error", str(e))

            matched_ids: list[str] = []
            if job_embedding is not None:
                try:
                    emb_str = "[" + ",".join(str(x) for x in job_embedding) + "]"
                    sim_query = text(
                        """
                        SELECT id, full_name, 1-(embedding<=>CAST(:job_emb AS vector)) AS sim
                        FROM candidates
                        WHERE embedding IS NOT NULL
                          AND owner_id = :owner
                          AND 1-(embedding<=>CAST(:job_emb AS vector)) > 0.3
                        ORDER BY sim DESC
                        LIMIT 200
                        """
                    )
                    sim_result = await db.execute(sim_query, {"job_emb": emb_str, "owner": owner})
                    rows = sim_result.fetchall()
                    matched_ids = [str(row.id) for row in rows]
                except Exception as e:
                    await self._log(db, job_role_id, "vector_search", "error", str(e))
                    all_result = await db.execute(select(Candidate.id).where(Candidate.owner_id == owner).limit(200))
                    matched_ids = [str(row.id) for row in all_result.fetchall()]
            else:
                all_result = await db.execute(select(Candidate.id).where(Candidate.owner_id == owner).limit(200))
                matched_ids = [str(row.id) for row in all_result.fetchall()]

            # Filter out already-evaluated candidates
            filtered: list[str] = []
            for cid in matched_ids:
                if not await self.is_already_evaluated(cid, job_role_id, db):
                    filtered.append(cid)

            queue_key = f"aria:evaluate:{job_role_id}"
            if filtered:
                await redis_service.push_to_queue(queue_key, *filtered)

            duration_ms = int((time.time() - start_time) * 1000)
            log_entry = AgentLog(
                agent_name=self.name,
                action="index_and_match",
                status="success",
                job_role_id=UUID(job_role_id),
                message=f"Indexed {embedded_count} candidates, matched {len(filtered)} new for '{job_role.title}'",
                details={
                    "job_role_id": job_role_id,
                    "embedded_count": embedded_count,
                    "matched_count": len(filtered),
                    "filtered_out": len(matched_ids) - len(filtered),
                },
                duration_ms=duration_ms,
            )
            db.add(log_entry)
            await db.flush()

            await self.mark_run_complete(job_role_id)

            return {
                "job_role_id": job_role_id,
                "embedded_candidates": embedded_count,
                "matched_candidates": len(filtered),
                "queue_key": queue_key,
            }

        except Exception as e:
            await self._log(db, job_role_id, "run", "error", str(e))
            raise

    async def _log(self, db: AsyncSession, job_role_id: str, action: str, status: str, message: str):
        try:
            log = AgentLog(
                agent_name=self.name,
                action=action,
                status=status,
                job_role_id=UUID(job_role_id) if job_role_id else None,
                message=message,
            )
            db.add(log)
            await db.flush()
        except Exception:
            pass
