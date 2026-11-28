"""Test fixtures: a real PostgreSQL (with pgvector) database built by the Alembic
migrations, one rolled-back transaction per test, and factory fixtures that insert
rows in foreign-key order.

Run inside the backend container (see README, "Running the tests"):
    docker compose run --rm backend sh -c "pip install -q -r requirements-dev.txt && pytest"
"""
import os
import uuid
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

# Configure the app for tests BEFORE any app module is imported: app.config and
# app.database read these at import time.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://aria_user:aria_secret@postgres:5432/aria_test"
)
if "test" not in TEST_DATABASE_URL.rsplit("/", 1)[-1]:
    raise RuntimeError(f"Refusing to run tests against a database not named *test*: {TEST_DATABASE_URL}")
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["REDIS_URL"] = os.environ.get("TEST_REDIS_URL", "redis://redis:6379/15")
os.environ["OPENROUTER_API_KEY"] = ""
os.environ["ENVIRONMENT"] = "test"
os.environ["JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ["SEED_DEMO_DATA"] = "false"

import asyncpg  # noqa: E402
import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.database import async_engine, get_db, init_db  # noqa: E402
from app.models.candidate import Candidate  # noqa: E402
from app.models.evaluation import Evaluation  # noqa: E402
from app.models.job_role import JobRole  # noqa: E402
from app.models.user import User  # noqa: E402


def pytest_collection_modifyitems(items):
    """Run every async test on the session event loop, the one the database engine's
    connections belong to."""
    session_loop = pytest.mark.asyncio(loop_scope="session")
    for item in items:
        if pytest_asyncio.is_async_test(item):
            item.add_marker(session_loop, append=False)


async def _ensure_database():
    """Create the test database if it does not exist yet."""
    url = TEST_DATABASE_URL.replace("+asyncpg", "")
    base, name = url.rsplit("/", 1)
    conn = await asyncpg.connect(f"{base}/postgres")
    try:
        if not await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", name):
            await conn.execute(f'CREATE DATABASE "{name}"')
    finally:
        await conn.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def database():
    """Fresh schema for the whole run, built by the real migrations."""
    await _ensure_database()
    async with async_engine.begin() as conn:
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
    outcome = await init_db()
    yield outcome
    await async_engine.dispose()


@pytest_asyncio.fixture
async def db_session(database) -> AsyncGenerator[AsyncSession, None]:
    """A session inside a transaction that is rolled back after the test. Code under
    test may call commit(): it only releases a savepoint."""
    async with async_engine.connect() as conn:
        trans = await conn.begin()
        session = AsyncSession(bind=conn, expire_on_commit=False,
                               join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            await session.close()
            await trans.rollback()


@pytest.fixture(autouse=True)
def reset_rate_limits():
    from app.middleware.rate_limit import limiter
    limiter.reset()
    yield


# ---------------------------------------------------------------------------- data

@pytest_asyncio.fixture
async def user(db_session) -> User:
    u = User(id=uuid.uuid4(), email=f"recruiter_{uuid.uuid4().hex[:8]}@example.com",
             hashed_password="$2b$12$notarealhash", full_name="Test Recruiter",
             company="ARIA Test Inc", role="recruiter", is_active=True)
    db_session.add(u)
    await db_session.flush()
    return u


@pytest_asyncio.fixture
async def job_role(db_session, user) -> JobRole:
    j = JobRole(id=uuid.uuid4(), recruiter_id=user.id, title="Senior Full Stack Engineer",
                department="Engineering", location="Remote",
                description="Senior full stack engineer for our platform team.",
                required_skills=["Python", "React", "AWS"], nice_to_have_skills=["Kubernetes", "Go"],
                min_experience=4.0, max_experience=10.0, status="active")
    db_session.add(j)
    await db_session.flush()
    return j


@pytest_asyncio.fixture
async def candidate(db_session, user) -> Candidate:
    c = Candidate(id=uuid.uuid4(), owner_id=user.id, full_name="Alice Engineer", email=f"alice_{uuid.uuid4().hex[:6]}@example.com",
                  current_role="Senior Software Engineer", current_company="TechCorp", years_experience=6.0,
                  skills=["Python", "React", "AWS", "PostgreSQL", "Docker"],
                  bio="Full-stack engineer working on distributed systems.",
                  assessment_score=82.0, activity_score=75.0, embedding=None)
    db_session.add(c)
    await db_session.flush()
    return c


@pytest_asyncio.fixture
async def evaluation(db_session, candidate, job_role) -> Evaluation:
    e = Evaluation(id=uuid.uuid4(), candidate_id=candidate.id, job_role_id=job_role.id,
                   overall_score=84.5, technical_score=85.0, experience_score=80.0, culture_score=75.0,
                   assessment_score=82.0, availability_score=90.0, similarity_score=0.78,
                   llm_summary="Strong Python/React experience.", llm_recommendation="Interview.",
                   status="shortlisted",
                   dimension_breakdown={"technical": 85.0, "experience": 80.0, "culture": 75.0,
                                        "assessment": 82.0, "availability": 90.0})
    db_session.add(e)
    await db_session.flush()
    return e


@pytest.fixture
def mock_llm_service():
    """Stand-in for llm_service returning fixed evaluator scores."""
    mock = MagicMock()
    mock.configured = True
    mock.chat_completion = AsyncMock(return_value="{}")
    mock.parse_json_response = MagicMock(return_value={
        "technical_score": 85, "experience_score": 80, "culture_score": 75,
        "assessment_score": 78, "availability_score": 90,
        "summary": "Strong candidate", "recommendation": "Highly recommended",
    })
    return mock


# ---------------------------------------------------------------------------- HTTP

@pytest_asyncio.fixture
async def client(db_session) -> AsyncGenerator[AsyncClient, None]:
    """Unauthenticated client whose requests use the test transaction."""
    from app.main import app

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as c:
        yield c
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_client(client, user) -> AsyncClient:
    from app.auth import create_access_token
    client.headers["Authorization"] = f"Bearer {create_access_token({'sub': str(user.id)})}"
    return client
