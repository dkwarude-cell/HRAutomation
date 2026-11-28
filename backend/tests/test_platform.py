"""Configuration and schema guarantees."""
import pytest
from pydantic import ValidationError
from sqlalchemy import inspect, text

from app.config import Settings
from app.database import async_engine


class TestJwtSecret:
    @pytest.mark.parametrize("secret", ["", "short", "aria-super-secret-jwt-key-2026"])
    def test_production_rejects_weak_secret(self, secret):
        with pytest.raises(ValidationError):
            Settings(environment="production", jwt_secret=secret, _env_file=None)

    def test_production_accepts_strong_secret(self):
        s = Settings(environment="production", jwt_secret="k" * 40, _env_file=None)
        assert s.jwt_secret == "k" * 40

    def test_development_never_uses_public_default(self):
        s = Settings(environment="development", jwt_secret="", _env_file=None)
        assert len(s.jwt_secret) >= 32
        assert s.jwt_secret != "aria-super-secret-jwt-key-2026"

    def test_demo_seeding_off_by_default(self):
        assert Settings(_env_file=None, jwt_secret="k" * 40).seed_demo_data is False


class TestMigrations:
    async def test_schema_at_head_with_expected_objects(self, database):
        def facts(sync_conn):
            insp = inspect(sync_conn)
            version = sync_conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
            msg_cols = {c["name"] for c in insp.get_columns("outreach_messages")}
            indexes = {i["name"] for t in insp.get_table_names() for i in insp.get_indexes(t)}
            return version, msg_cols, indexes

        async with async_engine.connect() as conn:
            version, msg_cols, indexes = await conn.run_sync(facts)
        assert version == "006"
        assert "ab_variant" in msg_cols
        assert {"ix_candidates_embedding_ivfflat", "ix_evaluations_candidate_job"} <= indexes


class TestCors:
    @pytest.mark.parametrize("origin", ["http://localhost:3000", "http://localhost"])
    async def test_frontend_origins_allowed(self, client, origin):
        r = await client.options("/api/v1/auth/login", headers={
            "Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
        assert r.status_code == 200
        assert r.headers["access-control-allow-origin"] == origin

    async def test_unknown_origin_refused(self, client):
        r = await client.options("/api/v1/auth/login", headers={
            "Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
        assert "access-control-allow-origin" not in r.headers


class TestSettingsEndpoints:
    async def test_system_status_reports_integrations(self, auth_client):
        r = await auth_client.get("/api/v1/dashboard/system")
        assert r.status_code == 200
        assert r.json()["ai_scoring"] is False          # no key in tests
        assert set(r.json()) >= {"ai_scoring", "email_sending", "environment"}

    async def test_update_profile(self, auth_client):
        r = await auth_client.patch("/api/v1/auth/me", json={"full_name": "New Name", "company": "DW SYSTEMS"})
        assert r.status_code == 200 and r.json()["company"] == "DW SYSTEMS"
        assert (await auth_client.patch("/api/v1/auth/me", json={"full_name": "  "})).status_code == 422

    async def test_weights_endpoint(self, auth_client, job_role, evaluation):
        from unittest.mock import AsyncMock, patch
        with patch("app.agents.evaluator.redis_service") as redis:
            redis.get = AsyncMock(return_value=None)
            r = await auth_client.get(f"/api/v1/jobs/{job_role.id}/weights")
        body = r.json()
        assert r.status_code == 200 and body["recalibrated"] is False and body["rejections"] == 0
        assert abs(sum(body["weights"].values()) - 1) < 1e-6


class TestDatabaseUrl:
    @pytest.mark.parametrize("given,expected", [
        ("postgresql://u:p@ep-x.neon.tech/neondb?sslmode=require&channel_binding=require",
         "postgresql+asyncpg://u:p@ep-x.neon.tech/neondb?ssl=require"),
        ("postgres://u:p@host:5432/db", "postgresql+asyncpg://u:p@host:5432/db"),
        ("postgresql+asyncpg://aria_user:aria_secret@postgres:5432/aria_db",
         "postgresql+asyncpg://aria_user:aria_secret@postgres:5432/aria_db"),
    ])
    def test_hosted_urls_are_converted(self, given, expected):
        assert Settings(database_url=given, jwt_secret="k" * 40, _env_file=None).database_url == expected
