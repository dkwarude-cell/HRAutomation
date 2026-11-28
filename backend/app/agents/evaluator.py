import asyncio
import math
import time
from uuid import UUID

from sqlalchemy import select, text, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base_agent import BaseAgent
from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.evaluator_feedback import EvaluatorFeedback
from app.models.job_role import JobRole
from app.models.agent_log import AgentLog
from app.services.llm_service import llm_service
from app.services.redis_service import redis_service

DEFAULT_WEIGHTS = {
    "technical": 0.35,
    "experience": 0.25,
    "culture": 0.20,
    "assessment": 0.15,
    "availability": 0.05,
}


class FeedbackLoop:
    """Inner class for processing rejection feedback and recalibrating weights."""

    async def process_rejection(self, evaluation_id: str, reason: str, db: AsyncSession) -> dict:
        """Persist a rejection signal as EvaluatorFeedback."""
        eval_res = await db.execute(
            select(Evaluation).where(Evaluation.id == UUID(evaluation_id))
        )
        evaluation = eval_res.scalar_one_or_none()
        if not evaluation:
            return {"error": "Evaluation not found"}

        # Map reason to a primary affected dimension
        reason_map = {
            "skills_mismatch": "technical",
            "not_enough_experience": "experience",
            "overqualified": "experience",
            "culture_mismatch": "culture",
            "low_assessment": "assessment",
            "unavailable": "availability",
        }
        dimension = reason_map.get(reason, "technical")

        feedback = EvaluatorFeedback(
            evaluation_id=evaluation.id,
            job_role_id=evaluation.job_role_id,
            candidate_id=evaluation.candidate_id,
            feedback_type="rejection",
            reason=reason,
            predicted_score=float(evaluation.overall_score or 0),
            dimension_scores={"flagged_dimension": dimension, "adjustment": -0.05},
        )
        db.add(feedback)
        evaluation.status = "rejected"
        await db.flush()

        # Recalibrate if we have enough feedback
        feedback_count = await db.scalar(
            select(func.count(EvaluatorFeedback.id)).where(
                EvaluatorFeedback.job_role_id == evaluation.job_role_id
            )
        )
        if (feedback_count or 0) >= 10:
            await self.recalibrate_weights(str(evaluation.job_role_id), db, redis_service)

        return {"evaluation_id": evaluation_id, "feedback_recorded": True}

    async def recalibrate_weights(self, job_role_id: str, db: AsyncSession, redis) -> dict:
        """Recompute per-dimension weights based on rejection feedback frequency."""
        result = await db.execute(
            select(EvaluatorFeedback).where(
                EvaluatorFeedback.job_role_id == UUID(job_role_id),
                EvaluatorFeedback.feedback_type == "rejection",
            )
        )
        feedbacks = result.scalars().all()
        dimension_counts: dict[str, int] = {}
        for fb in feedbacks:
            dim = (fb.dimension_scores or {}).get("flagged_dimension", "technical")
            dimension_counts[dim] = dimension_counts.get(dim, 0) + 1
        if not dimension_counts:
            return {"weights": DEFAULT_WEIGHTS, "changed": False}

        total = sum(dimension_counts.values())
        weights = dict(DEFAULT_WEIGHTS)
        for dim, count in dimension_counts.items():
            penalty = (count / total) * 0.10
            weights[dim] = max(0.05, weights.get(dim, 0.2) - penalty)

        # Re-normalize so weights sum to 1.0
        s = sum(weights.values())
        weights = {k: v / s for k, v in weights.items()}

        import json
        key = f"aria:evaluator:weights:{job_role_id}"
        try:
            await redis.set(key, json.dumps(weights), ex=86400 * 7)
        except Exception:
            pass

        return {"weights": weights, "changed": True}


class EvaluatorAgent(BaseAgent):
    name = "Evaluator"

    def __init__(self):
        super().__init__()
        self.feedback_loop = FeedbackLoop()

    async def _load_weights(self, job_role_id: str) -> dict:
        import json
        key = f"aria:evaluator:weights:{job_role_id}"
        try:
            raw = await redis_service.get(key)
            if raw:
                return json.loads(raw)
        except Exception:
            pass
        return dict(DEFAULT_WEIGHTS)

    async def run(self, job_role_id: str, db: AsyncSession) -> dict:
        start_time = time.time()
        queue_key = f"aria:evaluate:{job_role_id}"

        job_result = await db.execute(
            select(JobRole).where(JobRole.id == UUID(job_role_id))
        )
        job_role = job_result.scalar_one_or_none()
        if not job_role:
            return {"error": f"JobRole {job_role_id} not found"}

        weights = await self._load_weights(job_role_id)

        candidate_ids = await redis_service.pop_from_queue(queue_key, 100)
        if not candidate_ids:
            all_result = await db.execute(
                select(Candidate.id).where(Candidate.owner_id == job_role.recruiter_id).limit(50))
            candidate_ids = [str(row.id) for row in all_result.fetchall()]

        evaluated = 0
        shortlisted = 0
        errors = 0

        batch_size = 10
        batches = [candidate_ids[i:i + batch_size] for i in range(0, len(candidate_ids), batch_size)]

        for batch_idx, batch in enumerate(batches):
            # 1) Load the batch with one query. An AsyncSession must never be used by
            #    concurrent tasks, so all database work stays sequential.
            candidates = await self._load_candidates(batch, db, owner_id=job_role.recruiter_id)

            # 2) Score concurrently. Scoring makes LLM calls only, no database access.
            scored = await asyncio.gather(
                *(self._score_candidate(c, job_role) for c in candidates),
                return_exceptions=True,
            )

            # 3) Persist one at a time on the shared session.
            for candidate, result in zip(candidates, scored):
                if isinstance(result, Exception):
                    errors += 1
                    await self.log_error(f"scoring failed for candidate {candidate.id}: {result!r}")
                    continue
                try:
                    saved = await self._persist_evaluation(candidate, job_role, weights, result, db)
                except Exception as e:  # keep the batch going; report the failure
                    errors += 1
                    await self.log_error(f"saving evaluation failed for candidate {candidate.id}: {e!r}")
                    continue
                evaluated += 1
                if saved["shortlisted"]:
                    shortlisted += 1

            if batch_idx < len(batches) - 1:
                await asyncio.sleep(0.5)

        duration_ms = int((time.time() - start_time) * 1000)
        log_entry = AgentLog(
            agent_name=self.name,
            action="batch_evaluate",
            status="success",
            job_role_id=UUID(job_role_id),
            message=f"Evaluated {evaluated} candidates, {shortlisted} shortlisted for '{job_role.title}'",
            details={
                "evaluated": evaluated,
                "shortlisted": shortlisted,
                "errors": errors,
            },
            duration_ms=duration_ms,
        )
        db.add(log_entry)
        await db.flush()

        return {"evaluated": evaluated, "shortlisted": shortlisted, "errors": errors}

    async def _call_llm(self, system_prompt: str, user_prompt: str) -> dict:
        raw = await llm_service.chat_completion(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format="json_object",
            temperature=0.2,
        )
        parsed = llm_service.parse_json_response(raw)
        if not parsed:
            raise ValueError("Empty LLM response")
        return parsed

    @staticmethod
    def _norm_skill(skill) -> str:
        return "".join(ch for ch in str(skill).lower() if ch.isalnum() or ch in "+#")

    async def fallback(self, candidate, job_role, *args, **kwargs) -> dict:
        """Deterministic scoring when the LLM is unavailable.

        Required-skill coverage drives the technical score, and a candidate with none of
        the required skills is capped at 40, so an LLM outage cannot fill the shortlist
        with unrelated profiles. Unknown values (0 / None in the database) are treated as
        unknown rather than as poor scores."""
        required = {self._norm_skill(s) for s in (job_role.required_skills or []) if str(s).strip()}
        have = {self._norm_skill(s) for s in (candidate.skills or []) if str(s).strip()}
        matched = required & have
        coverage = (len(matched) / len(required)) if required else 0.0
        cov_pct = coverage * 100

        assessment = float(candidate.assessment_score) if candidate.assessment_score else None
        technical = cov_pct * 0.7 + (assessment if assessment is not None else cov_pct) * 0.3
        if not matched:
            technical = min(technical, 40.0)

        years = float(candidate.years_experience or 0)
        lo = float(job_role.min_experience or 0)
        hi = float(job_role.max_experience) if job_role.max_experience else lo + 10
        if years < lo:
            experience = max(20.0, 90.0 * years / lo)
        elif years <= hi:
            experience = 90.0
        elif years <= hi + 3:
            experience = 80.0      # slightly over-qualified
        else:
            experience = 70.0      # well over the range: flag for the recruiter, mild penalty

        availability = float(candidate.activity_score) if candidate.activity_score else 70.0
        return {
            "technical_score": round(min(100.0, technical), 1),
            "experience_score": round(experience, 1),
            "culture_score": 55.0,   # neutral: a profile alone cannot show working-style fit
            "assessment_score": assessment,
            "availability_score": round(min(100.0, availability), 1),
            "summary": (f"Formula-based score (AI unavailable): {len(matched)} of {len(required)} required "
                        f"skills matched; {years:g} years vs {lo:g}-{hi:g} required."),
            "recommendation": "Formula-based score. Review the profile before deciding.",
            "_source": "fallback",
        }

    async def _load_candidates(self, candidate_ids: list, db: AsyncSession, owner_id=None) -> list:
        ids = []
        for cid in candidate_ids:
            try:
                ids.append(UUID(str(cid)))
            except ValueError:
                await self.log_error(f"skipping invalid candidate id in queue: {cid!r}")
        if not ids:
            return []
        query = select(Candidate).where(Candidate.id.in_(ids))
        if owner_id is not None:
            query = query.where(Candidate.owner_id == owner_id)   # never score another account's candidates
        result = await db.execute(query)
        by_id = {c.id: c for c in result.scalars().all()}
        return [by_id[i] for i in ids if i in by_id]   # keep queue order, drop deleted

    @staticmethod
    def _similarity(candidate: Candidate, job_role: JobRole) -> float:
        """Cosine similarity of the stored embeddings, in [0, 1]; 0.5 when unknown."""
        a, b = candidate.embedding, job_role.embedding
        if a is None or b is None:
            return 0.5
        a, b = [float(x) for x in a], [float(x) for x in b]
        if len(a) != len(b):
            return 0.5
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        if not na or not nb:
            return 0.5
        return max(0.0, min(1.0, dot / (na * nb)))

    async def _evaluate_candidate(self, candidate_id: str, job_role: JobRole, weights: dict, db: AsyncSession) -> dict:
        """Evaluate a single candidate (load, score, save). Used outside batch runs."""
        candidates = await self._load_candidates([candidate_id], db, owner_id=job_role.recruiter_id)
        if not candidates:
            return {}
        scored = await self._score_candidate(candidates[0], job_role)
        return await self._persist_evaluation(candidates[0], job_role, weights, scored, db)

    async def _score_candidate(self, candidate: Candidate, job_role: JobRole) -> dict:
        """LLM scoring with deterministic fallback. Makes no database calls, so it is
        safe to run concurrently for many candidates."""
        similarity_score = self._similarity(candidate, job_role)

        candidate_skills = candidate.skills or []
        required_skills = job_role.required_skills or []
        skill_overlap = len(set(candidate_skills) & set(required_skills))
        skill_overlap_pct = (skill_overlap / max(len(required_skills), 1)) * 100

        system_prompt = (
            "You are an expert technical recruiter AI. Evaluate the candidate for the job role. "
            "Return JSON with keys: technical_score (0-100), experience_score (0-100), "
            "culture_score (0-100), assessment_score (0-100), availability_score (0-100), "
            "summary (string), recommendation (string)."
        )
        user_prompt = f"""
Job Role: {job_role.title}
Department: {job_role.department or 'N/A'}
Required Skills: {', '.join(required_skills)}
Experience Required: {job_role.min_experience}-{job_role.max_experience} years
Description: {job_role.description or 'N/A'}

Candidate: {candidate.full_name}
Current Role: {candidate.current_role or 'N/A'}
Current Company: {candidate.current_company or 'N/A'}
Years Experience: {candidate.years_experience}
Skills: {', '.join(candidate_skills)}
Bio: {candidate.bio or 'N/A'}
Assessment Score: {candidate.assessment_score}
Skill Overlap: {skill_overlap_pct:.1f}%

Evaluate this candidate for the role. Be realistic and detailed.
"""
        try:
            llm_result = await self.with_retry(
                self._call_llm, system_prompt, user_prompt,
                fallback=lambda: self.fallback(candidate, job_role),
            )
        except Exception as e:  # e.g. a bug in fallback itself: still score deterministically
            await self.log_error(f"evaluation for {candidate.id} failed unexpectedly: {e!r}")
            llm_result = await self.fallback(candidate, job_role)

        if not isinstance(llm_result, dict):
            llm_result = await self.fallback(candidate, job_role)

        return {"result": llm_result, "similarity": similarity_score}

    async def _persist_evaluation(self, candidate: Candidate, job_role: JobRole, weights: dict,
                                  scored: dict, db: AsyncSession) -> dict:
        llm_result, similarity_score = scored["result"], scored["similarity"]
        candidate_id = str(candidate.id)

        technical = float(llm_result.get("technical_score", 70))
        experience = float(llm_result.get("experience_score", 70))
        culture = float(llm_result.get("culture_score", 70))
        raw_assessment = llm_result.get("assessment_score", candidate.assessment_score or None)
        assessment = float(raw_assessment) if raw_assessment is not None else None
        availability = float(llm_result.get("availability_score", 80))
        summary = llm_result.get("summary", "")
        recommendation = llm_result.get("recommendation", "")
        source = "aria-fallback" if llm_result.get("_source") == "fallback" else "aria"

        # Weighted mean over the dimensions that were actually assessed: an unknown
        # assessment is left out and its weight shared by the others.
        dims = {"technical": technical, "experience": experience, "culture": culture,
                "assessment": assessment, "availability": availability}
        present = {k: v for k, v in dims.items() if v is not None}
        wsum = sum(weights.get(k, DEFAULT_WEIGHTS[k]) for k in present) or 1.0
        llm_weighted = sum(v * weights.get(k, DEFAULT_WEIGHTS[k]) for k, v in present.items()) / wsum
        overall_score = llm_weighted * 0.85 + similarity_score * 100 * 0.15

        existing_result = await db.execute(
            select(Evaluation).where(
                Evaluation.candidate_id == UUID(candidate_id),
                Evaluation.job_role_id == job_role.id,
            )
        )
        existing = existing_result.scalar_one_or_none()

        is_shortlisted = overall_score >= 75

        breakdown = {
            "technical": technical,
            "experience": experience,
            "culture": culture,
            "assessment": assessment,
            "assessment_assessed": assessment is not None,
            "availability": availability,
            "similarity": similarity_score * 100,
            "scored_by": source,
        }
        stored_assessment = assessment if assessment is not None else 0.0  # API schema needs a number

        if existing:
            existing.overall_score = overall_score
            existing.technical_score = technical
            existing.experience_score = experience
            existing.culture_score = culture
            existing.assessment_score = stored_assessment
            existing.availability_score = availability
            existing.evaluated_by = source
            existing.similarity_score = similarity_score
            existing.llm_summary = summary
            existing.llm_recommendation = recommendation
            existing.dimension_breakdown = breakdown
            if is_shortlisted and existing.status == "pending":
                existing.status = "shortlisted"
        else:
            evaluation = Evaluation(
                candidate_id=UUID(candidate_id),
                job_role_id=job_role.id,
                overall_score=overall_score,
                technical_score=technical,
                experience_score=experience,
                culture_score=culture,
                assessment_score=stored_assessment,
                availability_score=availability,
                similarity_score=similarity_score,
                llm_summary=summary,
                llm_recommendation=recommendation,
                evaluated_by=source,
                status="shortlisted" if is_shortlisted else "pending",
                dimension_breakdown=breakdown,
            )
            db.add(evaluation)

        await db.flush()
        return {"candidate_id": candidate_id, "overall_score": overall_score, "shortlisted": is_shortlisted}
