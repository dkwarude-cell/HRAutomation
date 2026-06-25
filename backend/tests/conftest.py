import asyncio
import uuid
from datetime import datetime, timezone
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.database import Base, get_db
from app.models.user import User
from app.models.candidate import Candidate
from app.models.job_role import JobRole
from app.models.evaluation import Evaluation

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def engine():
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(engine) -> AsyncGenerator[AsyncSession, None]:
    """Async SQLite in-memory session for testing."""
    TestSessionLocal = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest.fixture
def mock_llm_service(mocker):
    """Mock LLM service returning valid JSON score response."""
    mock = mocker.patch("app.services.llm_service.llm_service")
    mock.chat_completion = AsyncMock(return_value={
        "choices": [{
            "message": {
                "content": '{"technical_score": 85, "experience_score": 80, "culture_score": 75, "assessment_score": 78, "availability_score": 90, "summary": "Strong candidate", "recommendation": "Highly recommended"}'
            }
        }]
    })
    mock.parse_json_response = MagicMock(return_value={
        "technical_score": 85,
        "experience_score": 80,
        "culture_score": 75,
        "assessment_score": 78,
        "availability_score": 90,
        "summary": "Strong candidate",
        "recommendation": "Highly recommended",
    })
    return mock


@pytest.fixture
def mock_user() -> User:
    """A mock User instance."""
    user = User(
        id=uuid.uuid4(),
        email="test@aria.ai",
        hashed_password="$2b$12$hashed_password_here",
        full_name="Test Recruiter",
        company="ARIA Test Inc",
        role="recruiter",
        is_active=True,
    )
    return user


@pytest.fixture
def mock_candidate() -> Candidate:
    """A mock Candidate instance with skills."""
    return Candidate(
        id=uuid.uuid4(),
        full_name="Alice Engineer",
        email="alice@example.com",
        current_role="Senior Software Engineer",
        current_company="TechCorp",
        years_experience=6.0,
        skills=["Python", "React", "AWS", "PostgreSQL", "Docker"],
        bio="Experienced full-stack engineer passionate about distributed systems.",
        assessment_score=82.0,
        activity_score=75.0,
        embedding=None,
    )


@pytest.fixture
def mock_job_role(mock_user) -> JobRole:
    """A mock JobRole instance."""
    return JobRole(
        id=uuid.uuid4(),
        recruiter_id=mock_user.id,
        title="Senior Full Stack Engineer",
        department="Engineering",
        location="Remote",
        description="We're looking for a senior full stack engineer to join our platform team.",
        required_skills=["Python", "React", "AWS"],
        nice_to_have_skills=["Kubernetes", "Go"],
        min_experience=4.0,
        max_experience=10.0,
        status="active",
    )


@pytest.fixture
def mock_evaluation(mock_candidate, mock_job_role) -> Evaluation:
    """A mock Evaluation instance with scores."""
    return Evaluation(
        id=uuid.uuid4(),
        candidate_id=mock_candidate.id,
        job_role_id=mock_job_role.id,
        overall_score=84.5,
        technical_score=85.0,
        experience_score=80.0,
        culture_score=75.0,
        assessment_score=82.0,
        availability_score=90.0,
        similarity_score=0.78,
        llm_summary="Strong candidate with relevant Python/React experience.",
        llm_recommendation="Highly recommended for senior role.",
        status="shortlisted",
        dimension_breakdown={
            "technical": 85.0,
            "experience": 80.0,
            "culture": 75.0,
            "assessment": 82.0,
            "availability": 90.0,
        },
    )


@pytest_asyncio.fixture
async def auth_client(db_session, mock_user) -> AsyncGenerator[AsyncClient, None]:
    """HTTP client with auth header for demo user."""
    from app.main import app
    from app.auth import create_access_token

    # Override the DB dependency
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    token = create_access_token({"sub": str(mock_user.id)})

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
        headers={"Authorization": f"Bearer {token}"},
    ) as client:
        yield client

    app.dependency_overrides.clear()
