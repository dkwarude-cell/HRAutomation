import os

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import text
from app.config import settings

def _engine_args(url: str) -> tuple[str, dict]:
    """Connection pools such as PgBouncer (Neon's '-pooler' hosts) in transaction mode
    can't keep prepared statements, so asyncpg's statement caches are turned off there:
    asyncpg's own cache via connect_args, SQLAlchemy's via the URL parameter."""
    options: dict = {"echo": settings.debug, "pool_pre_ping": True, "pool_size": 5, "max_overflow": 5}
    if "-pooler." in url or "pgbouncer=true" in url:
        options["connect_args"] = {"statement_cache_size": 0}
        if "prepared_statement_cache_size" not in url:
            url += ("&" if "?" in url else "?") + "prepared_statement_cache_size=0"
    return url, options


_url, _options = _engine_args(settings.database_url)
async_engine = create_async_engine(_url, **_options)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

Base = declarative_base()


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MIGRATION_LOCK_ID = 727274  # pg_advisory_lock key: one migrator at a time
# Revision whose tables match what Base.metadata.create_all used to build.
_LEGACY_BASELINE = "002"


def _alembic_config(connection):
    from alembic.config import Config

    cfg = Config(os.path.join(_BACKEND_DIR, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(_BACKEND_DIR, "alembic"))
    cfg.attributes["connection"] = connection
    cfg.attributes["configure_logger"] = False  # keep the app's logging setup
    return cfg


def _run_migrations(connection) -> str:
    """Bring the schema to the latest migration. Returns what was done."""
    from alembic import command
    from sqlalchemy import inspect

    tables = set(inspect(connection).get_table_names())
    cfg = _alembic_config(connection)
    if "alembic_version" not in tables and "users" in tables:
        # Created by the old create_all startup code: record it as the matching
        # baseline, then let later migrations add what create_all never built.
        command.stamp(cfg, _LEGACY_BASELINE)
        command.upgrade(cfg, "head")
        return f"legacy database stamped at {_LEGACY_BASELINE} and upgraded to head"
    command.upgrade(cfg, "head")
    return "upgraded to head"


async def init_db() -> str:
    """Create or upgrade the schema with Alembic migrations (not create_all, which
    never alters existing tables)."""
    async with async_engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": _MIGRATION_LOCK_ID})
        return await conn.run_sync(_run_migrations)
