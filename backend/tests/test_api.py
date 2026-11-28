import secrets
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import select

from app.auth import hash_password
from app.models.evaluator_feedback import EvaluatorFeedback
from app.models.refresh_token import RefreshToken
from app.models.user import User


async def _user_with_password(db_session, password):
    u = User(email=f"u_{uuid.uuid4().hex[:8]}@example.com", hashed_password=hash_password(password),
             full_name="Login User", company="Test Corp")
    db_session.add(u)
    await db_session.flush()
    return u


class TestAuthRoutes:
    async def test_register(self, client):
        email = f"new_{uuid.uuid4().hex[:8]}@example.com"
        r = await client.post("/api/v1/auth/register", json={
            "email": email, "password": "SecurePass123!", "full_name": "Test User", "company": "ARIA Test"})
        assert r.status_code == 201
        assert r.json()["user"]["email"] == email
        assert r.json()["access_token"]

    async def test_register_duplicate_email(self, client, user):
        r = await client.post("/api/v1/auth/register", json={
            "email": user.email, "password": "SecurePass123!", "full_name": "Dup"})
        assert r.status_code == 400

    async def test_login_returns_tokens(self, client, db_session):
        u = await _user_with_password(db_session, "TestPass456!")
        r = await client.post("/api/v1/auth/login", json={"email": u.email, "password": "TestPass456!"})
        assert r.status_code == 200
        assert r.json()["access_token"]

    async def test_login_wrong_password(self, client, db_session):
        u = await _user_with_password(db_session, "TestPass456!")
        r = await client.post("/api/v1/auth/login", json={"email": u.email, "password": "nope"})
        assert r.status_code == 401

    async def test_demo_account_not_seeded(self, client):
        r = await client.post("/api/v1/auth/login", json={"email": "demo@techcorp.io", "password": "demo1234"})
        assert r.status_code == 401

    async def test_refresh_token(self, client, db_session, user):
        token = secrets.token_urlsafe(64)
        db_session.add(RefreshToken(user_id=user.id, token=token,
                                    expires_at=datetime.now(timezone.utc) + timedelta(days=30)))
        await db_session.flush()
        r = await client.post("/api/v1/auth/refresh", cookies={"refresh_token": token})
        assert r.status_code == 200
        assert r.json()["access_token"]

    async def test_logout(self, auth_client, db_session, user):
        token = secrets.token_urlsafe(64)
        db_session.add(RefreshToken(user_id=user.id, token=token,
                                    expires_at=datetime.now(timezone.utc) + timedelta(days=30)))
        await db_session.flush()
        r = await auth_client.post("/api/v1/auth/logout", cookies={"refresh_token": token})
        assert r.status_code == 200

    async def test_rate_limiting(self, client):
        codes = [(await client.post("/api/v1/auth/login",
                                    json={"email": "ratelimit@example.com", "password": "wrong"})).status_code
                 for _ in range(7)]
        assert codes[:5] == [401] * 5
        assert 429 in codes[5:]


class TestJobRoutes:
    async def test_create_job_triggers_pipeline(self, auth_client):
        with patch("app.routers.jobs._run_pipeline", AsyncMock()) as pipeline:
            r = await auth_client.post("/api/v1/jobs", json={
                "title": "Backend Engineer", "department": "Engineering",
                "required_skills": ["Python", "PostgreSQL"], "min_experience": 2.0, "max_experience": 8.0})
        assert r.status_code == 201
        assert r.json()["title"] == "Backend Engineer"
        pipeline.assert_called_once()

    async def test_update_job(self, auth_client, job_role):
        """Regression: PATCH used to fail with HTTP 500 (expired updated_at)."""
        r = await auth_client.patch(f"/api/v1/jobs/{job_role.id}", json={"location": "Pune"})
        assert r.status_code == 200
        assert r.json()["location"] == "Pune"

    async def test_get_shortlist(self, auth_client, job_role, evaluation):
        r = await auth_client.get(f"/api/v1/jobs/{job_role.id}/shortlist")
        assert r.status_code == 200
        assert [e["id"] for e in r.json()] == [str(evaluation.id)]


class TestEvaluationRoutes:
    async def test_approve_triggers_engager(self, auth_client, evaluation):
        """Regression: approve used to fail with HTTP 500."""
        with patch("app.routers.evaluations._run_engager", AsyncMock()) as engager:
            r = await auth_client.patch(f"/api/v1/evaluations/{evaluation.id}/approve")
        assert r.status_code == 200
        assert r.json()["status"] == "approved"
        engager.assert_called_once_with(str(evaluation.id))

    async def test_reject_without_reason(self, auth_client, evaluation, db_session):
        r = await auth_client.patch(f"/api/v1/evaluations/{evaluation.id}/reject")
        assert r.status_code == 200
        assert r.json()["status"] == "rejected"
        assert await db_session.scalar(select(EvaluatorFeedback).where(
            EvaluatorFeedback.evaluation_id == evaluation.id)) is None

    async def test_reject_with_reason_stores_feedback(self, auth_client, evaluation, db_session):
        r = await auth_client.patch(f"/api/v1/evaluations/{evaluation.id}/reject",
                                    json={"reason": "not_enough_experience"})
        assert r.status_code == 200
        assert r.json()["status"] == "rejected"
        fb = await db_session.scalar(select(EvaluatorFeedback).where(EvaluatorFeedback.evaluation_id == evaluation.id))
        assert fb.reason == "not_enough_experience"
        assert fb.dimension_scores["flagged_dimension"] == "experience"

    async def test_unknown_evaluation(self, auth_client):
        r = await auth_client.patch(f"/api/v1/evaluations/{uuid.uuid4()}/approve")
        assert r.status_code == 404

    async def test_requires_login(self, client, evaluation):
        r = await client.patch(f"/api/v1/evaluations/{evaluation.id}/approve")
        assert r.status_code == 401


class TestSearchRoute:
    async def test_search_returns_candidates(self, auth_client, candidate, job_role):
        r = await auth_client.get("/api/v1/search?q=Alice")
        assert r.status_code == 200
        data = r.json()
        assert {"candidates", "jobs", "messages"} <= set(data)
        assert any(c["id"] == str(candidate.id) for c in data["candidates"])
