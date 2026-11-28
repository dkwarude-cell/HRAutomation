from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import settings
from app.database import init_db, AsyncSessionLocal
from app.routers import (
    auth, candidates, jobs, evaluations, outreach, agents,
    dashboard, predictions, team, search, analytics, notifications,
)
from app.routers.candidates import candidate_portal_router
from app.middleware.sanitize import SanitizeMiddleware
from app.middleware.rate_limit import limiter, RateLimitExceeded, _rate_limit_exceeded_handler
from app.core.logging import configure_logging, logger as struct_logger

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def scheduled_scout():
    from app.models.job_role import JobRole
    from app.agents.scout import ScoutAgent
    from sqlalchemy import select
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(JobRole).where(JobRole.status == "active").limit(5))
            jobs = result.scalars().all()
            scout = ScoutAgent()
            for job in jobs:
                try:
                    await scout.run(str(job.id), db)
                except Exception as e:
                    logger.error(f"Scout scheduled run failed for job {job.id}: {e}")
            await db.commit()
        except Exception as e:
            logger.error(f"Scheduled scout failed: {e}")


async def scheduled_predictor():
    from app.models.user import User
    from app.agents.predictor import PredictorAgent
    from sqlalchemy import select
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(User).where(User.is_active == True).limit(10))
            users = result.scalars().all()
            predictor = PredictorAgent()
            for user in users:
                try:
                    await predictor.run(str(user.id), db)
                except Exception as e:
                    logger.error(f"Predictor scheduled run failed for user {user.id}: {e}")
            await db.commit()
        except Exception as e:
            logger.error(f"Scheduled predictor failed: {e}")


async def scheduled_weekly_digest():
    from app.models.user import User
    from app.services.digest_service import digest_service
    from sqlalchemy import select
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(User).where(User.is_active == True))
            users = result.scalars().all()
            for user in users:
                try:
                    await digest_service.send_weekly_digest(str(user.id), db)
                except Exception as e:
                    logger.error(f"Digest failed for {user.id}: {e}")
        except Exception as e:
            logger.error(f"Weekly digest failed: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    struct_logger.info("aria_startup", env=settings.environment)

    outcome = await init_db()
    struct_logger.info("database_initialized", migrations=outcome)

    if settings.seed_demo_data:
        async with AsyncSessionLocal() as db:
            try:
                from app.seed import run_if_empty
                await run_if_empty(db)
                await db.commit()
            except Exception as e:
                logger.error(f"Seeding failed: {e}")
                await db.rollback()

    try:
        from app.services.embedding_service import embedding_service
        embedding_service.get_model()
        struct_logger.info("embedding_model_loaded")
    except Exception as e:
        logger.warning(f"Embedding model load failed (will retry on first use): {e}")

    scheduler.add_job(scheduled_scout, "interval", hours=6, id="scout")
    scheduler.add_job(scheduled_predictor, "interval", hours=24, id="predictor")
    scheduler.add_job(
        scheduled_weekly_digest,
        CronTrigger(day_of_week="mon", hour=8, minute=0),
        id="weekly_digest",
    )
    scheduler.start()
    struct_logger.info("scheduler_started")

    yield

    scheduler.shutdown()
    struct_logger.info("aria_shutdown_complete")


app = FastAPI(
    title="ARIA Recruitment Intelligence API",
    description="Multi-agent AI system for autonomous recruitment",
    version="1.0.0",
    lifespan=lifespan,
)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Middleware
app.add_middleware(SanitizeMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted({
        settings.frontend_url,
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost",       # through the nginx proxy on port 80
        "http://127.0.0.1",
        *[o.strip() for o in settings.extra_cors_origins.split(",") if o.strip()],
    }),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"

app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(candidates.router, prefix=API_PREFIX)
app.include_router(candidate_portal_router, prefix=API_PREFIX)
app.include_router(jobs.router, prefix=API_PREFIX)
app.include_router(evaluations.router, prefix=API_PREFIX)
app.include_router(outreach.router, prefix=API_PREFIX)
app.include_router(agents.router, prefix=API_PREFIX)
app.include_router(dashboard.router, prefix=API_PREFIX)
app.include_router(predictions.router, prefix=API_PREFIX)
app.include_router(team.router, prefix=API_PREFIX)
app.include_router(search.router, prefix=API_PREFIX)
app.include_router(analytics.router, prefix=API_PREFIX)
app.include_router(notifications.router, prefix=API_PREFIX)


@app.get("/health")
async def health():
    """Health check: DB + Redis + embedding model. Returns 503 if any subsystem is degraded."""
    from fastapi.responses import JSONResponse
    from sqlalchemy import text
    from app.services.redis_service import redis_service
    from app.services.embedding_service import embedding_service

    db_ok = False
    redis_ok = False
    embed_ok = False

    try:
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass

    try:
        redis_ok = await redis_service.ping()
    except Exception:
        pass

    try:
        embed_ok = embedding_service.get_model() is not None
    except Exception:
        pass

    healthy = db_ok and redis_ok and embed_ok
    body = {
        "status": "ok" if healthy else "degraded",
        "service": "ARIA Recruitment Intelligence",
        "version": "1.0.0",
        "checks": {
            "database": "ok" if db_ok else "fail",
            "redis": "ok" if redis_ok else "fail",
            "embedding_model": "ok" if embed_ok else "fail",
        },
    }
    return JSONResponse(content=body, status_code=200 if healthy else 503)
