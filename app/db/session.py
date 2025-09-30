"""Database engine and session management."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config.settings import get_settings
from app.db import models
from app.utils.logging import get_logger


logger = get_logger(__name__)

_settings = get_settings()
_engine = create_async_engine(
    _settings.database.dsn,
    echo=_settings.database.echo,
    pool_pre_ping=True,
)

AsyncSessionMaker = async_sessionmaker(
    bind=_engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


@asynccontextmanager
async def db_session() -> AsyncIterator[AsyncSession]:
    """Provide an async database session scoped to a request."""
    session = AsyncSessionMaker()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        logger.exception("db_session_error")
        raise
    finally:
        await session.close()


async def init_db() -> None:
    """Create database schema if it does not exist."""
    async with _engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)
        logger.info("database_initialized")
