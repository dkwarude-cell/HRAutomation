import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from sqlalchemy import func, select

from app.agents.base_agent import BaseAgent, LLMUnavailableError
from app.agents.engager import EngagerAgent
from app.agents.evaluator import DEFAULT_WEIGHTS, EvaluatorAgent, FeedbackLoop
from app.agents.scout import ScoutAgent
from app.models.candidate import Candidate
from app.models.evaluation import Evaluation
from app.models.evaluator_feedback import EvaluatorFeedback
from app.models.outreach import OutreachMessage


# --------------------------------------------------------------------------- Scout

class TestScoutAgent:
    async def test_run_embeds_and_queues_candidates(self, db_session, job_role, candidate):
        agent = ScoutAgent()
        with patch("app.agents.scout.embedding_service") as embed, \
                patch("app.agents.scout.redis_service") as redis:
            embed.encode.return_value = [0.1] * 384
            embed.encode_batch.return_value = [[0.1] * 384]
            redis.get = AsyncMock(return_value=None)
            redis.set = AsyncMock()
            redis.list_queue = AsyncMock(return_value=[])
            redis.push_to_queue = AsyncMock(return_value=1)
            result = await agent.run(str(job_role.id), db_session)

        assert result["embedded_candidates"] == 1
        assert result["matched_candidates"] == 1          # identical vectors -> similarity 1.0
        redis.push_to_queue.assert_awaited_once_with(result["queue_key"], str(candidate.id))
        await db_session.refresh(candidate)
        assert candidate.embedding is not None

    async def test_cooldown_prevents_duplicate_run(self):
        # The cooldown key exists only while Redis keeps it (TTL = 2 h).
        with patch("app.agents.scout.redis_service") as redis:
            redis.get = AsyncMock(return_value="2026-01-01T00:00:00+00:00")
            assert await ScoutAgent().should_run(str(uuid.uuid4())) is False

    async def test_cooldown_allows_run_after_expiry(self):
        # After the TTL expires Redis returns nothing for the key.
        with patch("app.agents.scout.redis_service") as redis:
            redis.get = AsyncMock(return_value=None)
            assert await ScoutAgent().should_run(str(uuid.uuid4())) is True

    async def test_mark_run_complete_sets_two_hour_ttl(self):
        with patch("app.agents.scout.redis_service") as redis:
            redis.set = AsyncMock()
            await ScoutAgent().mark_run_complete("job-1")
        assert redis.set.await_args.kwargs["ex"] == 2 * 60 * 60

    async def test_deduplication_guard(self, db_session, candidate, job_role, evaluation):
        with patch("app.agents.scout.redis_service") as redis:
            redis.list_queue = AsyncMock(return_value=[])
            assert await ScoutAgent().is_already_evaluated(str(candidate.id), str(job_role.id), db_session)


# --------------------------------------------------------------------------- Evaluator

class TestEvaluatorAgent:
    async def test_scores_candidate_with_llm(self, db_session, candidate, job_role, mock_llm_service):
        with patch("app.agents.evaluator.llm_service", mock_llm_service):
            result = await EvaluatorAgent()._evaluate_candidate(
                str(candidate.id), job_role, dict(DEFAULT_WEIGHTS), db_session)
        saved = await db_session.scalar(select(Evaluation).where(Evaluation.candidate_id == candidate.id))
        assert saved.evaluated_by == "aria"
        assert saved.overall_score == pytest.approx(result["overall_score"])

    async def test_weighted_scoring(self, db_session, candidate, job_role, mock_llm_service):
        with patch("app.agents.evaluator.llm_service", mock_llm_service):
            result = await EvaluatorAgent()._evaluate_candidate(
                str(candidate.id), job_role, dict(DEFAULT_WEIGHTS), db_session)
        weighted = 85 * .35 + 80 * .25 + 75 * .20 + 78 * .15 + 90 * .05
        # no embeddings -> similarity 0.5
        assert result["overall_score"] == pytest.approx(weighted * 0.85 + 50 * 0.15)

    async def test_fallback_when_llm_fails(self, db_session, candidate, job_role):
        with patch("app.agents.evaluator.llm_service") as llm:
            llm.chat_completion = AsyncMock(side_effect=LLMUnavailableError("down"))
            result = await EvaluatorAgent()._evaluate_candidate(
                str(candidate.id), job_role, dict(DEFAULT_WEIGHTS), db_session)
        saved = await db_session.scalar(select(Evaluation).where(Evaluation.candidate_id == candidate.id))
        assert result["overall_score"] > 0
        assert saved.evaluated_by == "aria-fallback"

    async def test_fallback_caps_candidates_without_required_skills(self, job_role):
        agent = EvaluatorAgent()
        ios = Candidate(skills=["Swift", "SwiftUI"], years_experience=6, assessment_score=95, activity_score=95)
        match = Candidate(skills=["python", "react", "aws"], years_experience=5, assessment_score=0, activity_score=0)
        ios_scores = await agent.fallback(ios, job_role)
        match_scores = await agent.fallback(match, job_role)
        assert ios_scores["technical_score"] <= 40                 # no required skills -> capped
        assert match_scores["technical_score"] == 100              # case-insensitive full match
        assert match_scores["assessment_score"] is None            # 0 means "not assessed"

    async def test_batch_run_has_no_session_errors(self, db_session, user, job_role):
        """Regression: concurrent scoring used to share one AsyncSession and fail."""
        ids = []
        for i in range(25):
            c = Candidate(owner_id=user.id, full_name=f"Cand {i}", email=f"batch{i}_{uuid.uuid4().hex[:6]}@example.com",
                          skills=["Python", "AWS"] if i % 2 else ["Java"], years_experience=i % 9,
                          assessment_score=60, activity_score=60)
            db_session.add(c)
            ids.append(c)
        await db_session.flush()
        with patch("app.agents.evaluator.redis_service") as redis:
            redis.get = AsyncMock(return_value=None)
            redis.pop_from_queue = AsyncMock(return_value=[str(c.id) for c in ids])
            result = await EvaluatorAgent().run(str(job_role.id), db_session)
        rows = await db_session.scalar(select(func.count(Evaluation.id)).where(Evaluation.job_role_id == job_role.id))
        assert result == {"evaluated": 25, "shortlisted": result["shortlisted"], "errors": 0}
        assert rows == 25


# --------------------------------------------------------------------------- Retry helper

class _Agent(BaseAgent):
    RETRY_DELAYS = [0, 0, 0]
    RATE_LIMIT_WAIT = 0

    async def log_error(self, message):
        pass


def _http_error(code):
    req = httpx.Request("POST", "http://llm")
    return httpx.HTTPStatusError("err", request=req, response=httpx.Response(code, request=req))


class TestRetryHelper:
    @pytest.mark.parametrize("error,attempts", [
        (httpx.ReadTimeout("t"), 3), (_http_error(503), 3), (_http_error(429), 3),
        (ValueError("bad json"), 3), (_http_error(401), 1), (LLMUnavailableError("no key"), 1),
    ])
    async def test_fallback_receives_agent_inputs(self, error, attempts):
        calls = []

        async def llm(*args):
            calls.append(args)
            raise error

        fallback = AsyncMock(return_value="fallback-result")
        result = await _Agent().with_retry(llm, "system prompt", "user prompt", fallback=fallback)
        assert result == "fallback-result"
        assert len(calls) == attempts
        fallback.assert_awaited_once_with()   # never called with the prompts

    async def test_raises_without_fallback(self):
        async def llm():
            raise httpx.ReadTimeout("t")
        with pytest.raises(LLMUnavailableError):
            await _Agent().with_retry(llm)

    async def test_no_network_call_without_api_key(self):
        from app.services.llm_service import llm_service
        with patch("httpx.AsyncClient.post", AsyncMock()) as post:
            with pytest.raises(LLMUnavailableError):
                await llm_service.chat_completion("model", [{"role": "user", "content": "Candidate: Jane"}])
        post.assert_not_called()


# --------------------------------------------------------------------------- Engager

class TestEngagerAgent:
    async def test_draft_message_creates_record(self, db_session, user, candidate, job_role, evaluation,
                                                mock_llm_service):
        mock_llm_service.parse_json_response = MagicMock(return_value={
            "subject": "Great role for you", "body": "Hi Alice, we think you'd be a great fit."})
        with patch("app.agents.engager.llm_service", mock_llm_service):
            result = await EngagerAgent().draft_message(str(evaluation.id), db_session)
        assert result["status"] == "draft"
        msg = await db_session.get(OutreachMessage, uuid.UUID(result["message_id"]))
        assert msg.subject == "Great role for you"
        assert msg.ab_variant == result["ab_variant"]      # regression: variant is persisted

    async def test_ab_variant_assignment(self, db_session, job_role):
        agent = EngagerAgent()
        ab = await agent._get_or_create_ab_test(job_role.id, db_session)
        assert agent._select_variant(ab) == "A"
        ab.variant_a_sends = 1
        assert agent._select_variant(ab) == "B"
        ab.winner = "A"
        assert agent._select_variant(ab) == "A"


# --------------------------------------------------------------------------- Feedback loop

class TestFeedbackLoop:
    async def test_rejection_stored(self, db_session, evaluation):
        result = await FeedbackLoop().process_rejection(str(evaluation.id), "overqualified", db_session)
        fb = await db_session.scalar(select(EvaluatorFeedback).where(EvaluatorFeedback.evaluation_id == evaluation.id))
        assert result["feedback_recorded"] is True
        assert fb.feedback_type == "rejection"
        assert fb.dimension_scores["flagged_dimension"] == "experience"
        assert fb.predicted_score == pytest.approx(evaluation.overall_score)
        assert evaluation.status == "rejected"

    async def test_weights_recalibrated(self, db_session, evaluation, job_role):
        for _ in range(3):
            await FeedbackLoop().process_rejection(str(evaluation.id), "skills_mismatch", db_session)
        redis = MagicMock()
        redis.set = AsyncMock()
        result = await FeedbackLoop().recalibrate_weights(str(job_role.id), db_session, redis)
        weights = result["weights"]
        assert result["changed"] is True
        assert abs(sum(weights.values()) - 1.0) < 1e-6
        assert weights["technical"] < DEFAULT_WEIGHTS["technical"]   # blamed dimension loses weight
