"""Account isolation: one recruiter can never see or change another recruiter's data."""
import uuid
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.agents.scout import ScoutAgent
from app.auth import create_access_token
from app.models.agent_log import AgentLog
from app.models.candidate import Candidate
from app.models.outreach import OutreachCampaign, OutreachMessage
from app.models.user import User


@pytest_asyncio.fixture
async def other_user(db_session) -> User:
    u = User(email=f"other_{uuid.uuid4().hex[:8]}@example.com", hashed_password="x", full_name="Other Recruiter")
    db_session.add(u)
    await db_session.flush()
    return u


@pytest_asyncio.fixture
async def other_client(client, other_user):
    """The same HTTP client, logged in as the OTHER recruiter."""
    client.headers["Authorization"] = f"Bearer {create_access_token({'sub': str(other_user.id)})}"
    return client


@pytest_asyncio.fixture
async def message(db_session, job_role, candidate, evaluation):
    campaign = OutreachCampaign(job_role_id=job_role.id, name="Campaign")
    db_session.add(campaign)
    await db_session.flush()
    m = OutreachMessage(campaign_id=campaign.id, candidate_id=candidate.id, evaluation_id=evaluation.id,
                        subject="Hi", body="Hello", status="draft")
    db_session.add(m)
    await db_session.flush()
    return m


async def test_candidates_are_private(other_client, candidate):
    r = await other_client.get("/api/v1/candidates")
    assert r.status_code == 200 and r.json()["total"] == 0
    assert (await other_client.get(f"/api/v1/candidates/{candidate.id}")).status_code == 404
    assert (await other_client.get(f"/api/v1/candidates/{candidate.id}/evaluation")).status_code == 404
    r = await other_client.get(f"/api/v1/search?q={candidate.full_name.split()[0]}")
    assert r.json()["candidates"] == []


async def test_evaluations_are_private(other_client, evaluation):
    assert (await other_client.get(f"/api/v1/evaluations/{evaluation.id}")).status_code == 404
    with patch("app.routers.evaluations._run_engager", AsyncMock()):
        assert (await other_client.patch(f"/api/v1/evaluations/{evaluation.id}/approve")).status_code == 404
    assert (await other_client.patch(f"/api/v1/evaluations/{evaluation.id}/reject")).status_code == 404
    assert evaluation.status == "shortlisted"


async def test_jobs_and_exports_are_private(other_client, job_role):
    assert (await other_client.get(f"/api/v1/jobs/{job_role.id}/shortlist")).status_code == 404
    assert (await other_client.post("/api/v1/agents/scout/run", json={"job_role_id": str(job_role.id)})).status_code == 404
    assert (await other_client.get(f"/api/v1/analytics/export/shortlist?job_role_id={job_role.id}")).status_code == 404
    assert (await other_client.get(f"/api/v1/outreach/ab-tests?job_role_id={job_role.id}")).status_code == 404


async def test_messages_are_private(other_client, message):
    assert (await other_client.get("/api/v1/outreach/messages")).json() == []
    assert (await other_client.get("/api/v1/outreach/campaigns")).json() == []
    assert (await other_client.get(f"/api/v1/outreach/messages/{message.id}")).status_code == 404
    assert (await other_client.patch(f"/api/v1/outreach/messages/{message.id}", json={"body": "x"})).status_code == 404
    assert (await other_client.patch(f"/api/v1/outreach/messages/{message.id}/send")).status_code == 404
    r = await other_client.patch(f"/api/v1/outreach/messages/{message.id}/outcome", json={"outcome": "replied"})
    assert r.status_code == 404 and message.status == "draft"


async def test_dashboard_counts_only_own_data(evaluation, other_client):
    # `evaluation` exists (owned by the first recruiter); the other recruiter must not count it
    r = await other_client.get("/api/v1/dashboard/metrics")
    m = r.json()
    assert (m["total_candidates"], m["total_evaluations"], m["shortlisted_count"]) == (0, 0, 0)
    assert m["avg_time_to_shortlist_hours"] is None


async def test_owner_sees_own_counts(auth_client, evaluation):
    m = (await auth_client.get("/api/v1/dashboard/metrics")).json()
    assert (m["total_candidates"], m["total_evaluations"], m["shortlisted_count"]) == (1, 1, 1)
    assert m["avg_time_to_shortlist_hours"] is not None


async def test_activity_feed_is_private(db_session, other_client, job_role, user):
    db_session.add(AgentLog(agent_name="Scout", action="index_and_match", job_role_id=job_role.id, message="mine"))
    db_session.add(AgentLog(agent_name="Predictor", action="forecast_hiring", recruiter_id=user.id, message="mine too"))
    await db_session.flush()
    assert (await other_client.get("/api/v1/dashboard/activity")).json() == []
    assert (await other_client.get("/api/v1/agents/logs")).json() == []


async def test_same_email_allowed_per_owner_but_not_twice(auth_client, db_session, other_user):
    body = {"full_name": "Sam Lee", "email": "Sam@Example.com", "skills": ["Python"]}
    with patch("app.routers.candidates.embedding_service") as emb:
        emb.encode.return_value = [0.1] * 384
        assert (await auth_client.post("/api/v1/candidates", json=body)).status_code == 201
        assert (await auth_client.post("/api/v1/candidates", json=body)).status_code == 409
    db_session.add(Candidate(owner_id=other_user.id, full_name="Sam Lee", email="sam@example.com"))
    await db_session.flush()   # another recruiter may have the same person


async def test_scout_only_uses_owner_pool(db_session, job_role, candidate, other_user):
    stranger = Candidate(owner_id=other_user.id, full_name="Not Yours", email="x@example.com", skills=["Python"])
    db_session.add(stranger)
    await db_session.flush()
    with patch("app.agents.scout.embedding_service") as embed, patch("app.agents.scout.redis_service") as redis:
        embed.encode.return_value = [0.1] * 384
        embed.encode_batch.side_effect = lambda texts: [[0.1] * 384 for _ in texts]
        redis.get = AsyncMock(return_value=None)
        redis.set = AsyncMock()
        redis.list_queue = AsyncMock(return_value=[])
        redis.push_to_queue = AsyncMock()
        result = await ScoutAgent().run(str(job_role.id), db_session)
    queued = redis.push_to_queue.await_args.args[1:]
    assert str(candidate.id) in queued and str(stranger.id) not in queued
    assert result["embedded_candidates"] == 1


async def test_websocket_requires_token():
    from starlette.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect
    from app.main import app
    tc = TestClient(app)   # no lifespan: the refusal happens before any database access
    for url in ("/api/v1/agents/ws/agent-events", "/api/v1/agents/ws/agent-events?token=not-a-token"):
        with pytest.raises(WebSocketDisconnect) as exc:
            with tc.websocket_connect(url) as ws:
                ws.receive_json()
        assert exc.value.code == 4401
