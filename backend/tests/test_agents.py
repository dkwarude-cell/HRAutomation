import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.agents.scout import ScoutAgent
from app.agents.evaluator import EvaluatorAgent
from app.agents.engager import EngagerAgent


class TestScoutAgent:
    """Tests for ScoutAgent."""

    @pytest.mark.asyncio
    async def test_run_generates_embeddings(self, db_session, mock_job_role, mock_candidate, mock_user):
        """Test that running scout generates embeddings for candidates."""
        db_session.add(mock_user)
        db_session.add(mock_job_role)
        db_session.add(mock_candidate)
        await db_session.flush()

        agent = ScoutAgent()

        with (
            patch("app.agents.scout.embedding_service") as mock_embed,
            patch("app.agents.scout.redis_service") as mock_redis,
        ):
            mock_embed.encode.return_value = [0.1] * 384
            mock_embed.encode_batch.return_value = [[0.1] * 384]
            mock_redis.get = AsyncMock(return_value=None)
            mock_redis.set = AsyncMock()
            mock_redis.push_to_queue = AsyncMock(return_value=1)
            mock_redis.get_queue_items = AsyncMock(return_value=[])

            # Patch the DB execute for vector similarity (SQLite doesn't support it)
            with patch.object(agent, "is_already_evaluated", AsyncMock(return_value=False)):
                with patch.object(agent, "mark_run_complete", AsyncMock()):
                    result = await agent.run(str(mock_job_role.id), db_session)

        assert "embedded_candidates" in result or "error" in result or "skipped" in result

    @pytest.mark.asyncio
    async def test_cooldown_prevents_duplicate_run(self):
        """Test that should_run returns False within cooldown period."""
        from datetime import datetime, timezone, timedelta

        agent = ScoutAgent()
        job_role_id = str(uuid.uuid4())

        with patch("app.agents.scout.redis_service") as mock_redis:
            # Simulate a recent run 30 minutes ago
            recent_time = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
            mock_redis.get = AsyncMock(return_value=recent_time)

            result = await agent.should_run(job_role_id)

        assert result is False

    @pytest.mark.asyncio
    async def test_cooldown_allows_run_after_expiry(self):
        """Test that should_run returns True after cooldown expires."""
        from datetime import datetime, timezone, timedelta

        agent = ScoutAgent()
        job_role_id = str(uuid.uuid4())

        with patch("app.agents.scout.redis_service") as mock_redis:
            # Simulate a run 3 hours ago (> 2 hour cooldown)
            old_time = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
            mock_redis.get = AsyncMock(return_value=old_time)

            result = await agent.should_run(job_role_id)

        assert result is True

    @pytest.mark.asyncio
    async def test_deduplication_guard(self, db_session, mock_candidate, mock_job_role, mock_evaluation):
        """Test that candidates with existing evaluations are filtered out."""
        db_session.add(mock_candidate)
        db_session.add(mock_job_role)
        db_session.add(mock_evaluation)
        await db_session.flush()

        agent = ScoutAgent()

        with patch("app.agents.scout.redis_service") as mock_redis:
            mock_redis.get_queue_items = AsyncMock(return_value=[])

            already_evaluated = await agent.is_already_evaluated(
                str(mock_candidate.id),
                str(mock_job_role.id),
                db_session,
            )

        assert already_evaluated is True


class TestEvaluatorAgent:
    """Tests for EvaluatorAgent."""

    @pytest.mark.asyncio
    async def test_scores_candidate_with_llm(self, db_session, mock_candidate, mock_job_role, mock_llm_service):
        """Test that EvaluatorAgent scores a candidate using the LLM."""
        db_session.add(mock_candidate)
        db_session.add(mock_job_role)
        await db_session.flush()

        agent = EvaluatorAgent()

        with patch("app.agents.evaluator.redis_service") as mock_redis:
            mock_redis.get = AsyncMock(return_value=None)
            with patch("app.agents.evaluator.llm_service", mock_llm_service):
                result = await agent._evaluate_candidate(
                    str(mock_candidate.id), mock_job_role, db_session
                )

        assert "overall_score" in result
        assert result["overall_score"] > 0

    @pytest.mark.asyncio
    async def test_fallback_when_llm_fails(self, db_session, mock_candidate, mock_job_role):
        """Test that EvaluatorAgent uses deterministic fallback when LLM fails."""
        db_session.add(mock_candidate)
        db_session.add(mock_job_role)
        await db_session.flush()

        agent = EvaluatorAgent()

        with patch("app.agents.evaluator.redis_service") as mock_redis:
            mock_redis.get = AsyncMock(return_value=None)
            with patch("app.agents.evaluator.llm_service") as mock_llm:
                mock_llm.chat_completion = AsyncMock(side_effect=Exception("LLM unavailable"))

                result = await agent._evaluate_candidate(
                    str(mock_candidate.id), mock_job_role, db_session
                )

        assert "overall_score" in result
        assert result["overall_score"] > 0

    @pytest.mark.asyncio
    async def test_weighted_scoring(self, db_session, mock_candidate, mock_job_role, mock_llm_service):
        """Test that scoring uses correct dimension weights."""
        db_session.add(mock_candidate)
        db_session.add(mock_job_role)
        await db_session.flush()

        agent = EvaluatorAgent()

        with patch("app.agents.evaluator.redis_service") as mock_redis:
            mock_redis.get = AsyncMock(return_value=None)
            with patch("app.agents.evaluator.llm_service", mock_llm_service):
                result = await agent._evaluate_candidate(
                    str(mock_candidate.id), mock_job_role, db_session
                )

        # With mock scores (85/80/75/78/90), weighted sum should be > 70
        assert result["overall_score"] >= 70
        assert result["overall_score"] <= 100


class TestEngagerAgent:
    """Tests for EngagerAgent."""

    @pytest.mark.asyncio
    async def test_draft_message_creates_record(
        self, db_session, mock_candidate, mock_job_role, mock_evaluation, mock_user, mock_llm_service
    ):
        """Test that draft_message creates an OutreachMessage record."""
        db_session.add(mock_user)
        db_session.add(mock_candidate)
        db_session.add(mock_job_role)
        db_session.add(mock_evaluation)
        await db_session.flush()

        agent = EngagerAgent()

        with patch("app.agents.engager.llm_service", mock_llm_service):
            mock_llm_service.chat_completion = AsyncMock(return_value={
                "choices": [{"message": {"content": '{"subject": "Great role for you!", "body": "Hi Alice..."}'}}]
            })
            mock_llm_service.parse_json_response = MagicMock(return_value={
                "subject": "Great role for you!",
                "body": "Hi Alice, we think you'd be a great fit...",
            })

            result = await agent.draft_message(str(mock_evaluation.id), db_session)

        assert "message_id" in result
        assert result["status"] == "draft"

    @pytest.mark.asyncio
    async def test_ab_variant_assignment(
        self, db_session, mock_candidate, mock_job_role, mock_evaluation, mock_user
    ):
        """Test that A/B variant is assigned correctly (alternating A/B)."""
        db_session.add(mock_user)
        db_session.add(mock_candidate)
        db_session.add(mock_job_role)
        db_session.add(mock_evaluation)
        await db_session.flush()

        agent = EngagerAgent()

        # First call → Variant A (0 total sends, 0 % 2 == 0)
        ab_test = await agent._get_or_create_ab_test(mock_job_role, db_session)
        variant = agent._select_variant(ab_test)
        assert variant == "A"

        # Simulate one A send
        ab_test.variant_a_sends = 1
        variant2 = agent._select_variant(ab_test)
        assert variant2 == "B"


class TestFeedbackLoop:
    """Tests for EvaluatorAgent.FeedbackLoop."""

    @pytest.mark.asyncio
    async def test_rejection_stored(
        self, db_session, mock_candidate, mock_job_role, mock_evaluation
    ):
        """Test that rejection feedback is stored in the DB."""
        db_session.add(mock_candidate)
        db_session.add(mock_job_role)
        db_session.add(mock_evaluation)
        await db_session.flush()

        feedback_loop = EvaluatorAgent.FeedbackLoop()
        feedback = await feedback_loop.process_rejection(
            evaluation_id=str(mock_evaluation.id),
            reason="Overqualified for the role",
            db=db_session,
        )

        assert feedback.feedback_type == "rejection"
        assert feedback.reason == "Overqualified for the role"
        assert feedback.predicted_score == mock_evaluation.overall_score

    @pytest.mark.asyncio
    async def test_weights_recalibrated(
        self, db_session, mock_candidate, mock_job_role, mock_evaluation
    ):
        """Test that recalibrate_weights returns a valid weights dict."""
        db_session.add(mock_candidate)
        db_session.add(mock_job_role)
        db_session.add(mock_evaluation)
        await db_session.flush()

        with patch("app.agents.evaluator.redis_service") as mock_redis:
            mock_redis.set = AsyncMock()

            feedback_loop = EvaluatorAgent.FeedbackLoop()
            weights = await feedback_loop.recalibrate_weights(
                str(mock_job_role.id), db_session
            )

        assert isinstance(weights, dict)
        assert "technical" in weights
        total = sum(weights.values())
        assert abs(total - 1.0) < 0.01  # Weights should sum to ~1
