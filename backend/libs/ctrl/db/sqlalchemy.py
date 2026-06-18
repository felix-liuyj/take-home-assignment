from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime

from sqlalchemy import DateTime, MetaData, func, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.schema import CreateSchema

from configs import get_settings

POSTGRESQL_DRIVER_PREFIX = "postgresql+psycopg://"
INIT_DB_ADVISORY_LOCK_KEY = 4781921

_engine: AsyncEngine | None = None
_session_local: async_sessionmaker[AsyncSession] | None = None


def _schema_name() -> str | None:
    settings = get_settings()
    schema = settings.database_schema.strip()
    if not schema or schema == "public":
        return None
    return schema


class Base(DeclarativeBase):
    metadata = MetaData(schema=_schema_name())


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        _engine = create_async_engine(_database_url(), **_engine_kwargs())
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_local
    if _session_local is None:
        _session_local = async_sessionmaker(
            bind=get_engine(),
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
    return _session_local


def configure_database(database_url: str) -> None:
    settings = get_settings()
    settings.database_url = database_url
    reset_database()


def reset_database() -> None:
    global _engine, _session_local
    _engine = None
    _session_local = None


async def get_db() -> AsyncIterator[AsyncSession]:
    session_factory = get_session_factory()
    async with session_factory() as session:
        yield session


def new_async_session() -> AsyncSession:
    return get_session_factory()()


async def init_models(drop_existing: bool = False) -> None:
    import models  # noqa: F401

    engine = get_engine()
    await _ensure_schema_exists()
    async with engine.connect() as lock_conn:
        await lock_conn.execute(text("SELECT pg_advisory_lock(:key)"), {"key": INIT_DB_ADVISORY_LOCK_KEY})
        try:
            async with engine.begin() as conn:
                if drop_existing:
                    await conn.run_sync(Base.metadata.drop_all)
                await conn.run_sync(Base.metadata.create_all)
        finally:
            await lock_conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": INIT_DB_ADVISORY_LOCK_KEY})


def _database_url() -> str:
    settings = get_settings()
    database_url = settings.database_url.strip()
    if not database_url.startswith(POSTGRESQL_DRIVER_PREFIX):
        raise RuntimeError(f"DATABASE_URL must use {POSTGRESQL_DRIVER_PREFIX}")
    return database_url


def _engine_kwargs() -> dict[str, object]:
    return {"pool_pre_ping": True, "pool_recycle": 1800}


async def _ensure_schema_exists() -> None:
    schema = _schema_name()
    if schema is None:
        return
    async with get_engine().begin() as conn:
        await conn.execute(CreateSchema(schema, if_not_exists=True))
