"""Generic async SQLAlchemy engine/session lifecycle helper (M1).

NOTE: ORM models, database schema, Alembic migrations, and Row-Level Security
policies belong strictly to M2 and are NOT implemented here.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.interfaces import DependencyCheck


class DatabaseSessionManager:
    """Manages an optional SQLAlchemy async engine without owning schema/models."""

    def __init__(self, database_url: str | None, *, timeout_seconds: float = 2.0) -> None:
        self._timeout_seconds = timeout_seconds
        self._engine: AsyncEngine | None = None
        self._sessionmaker: async_sessionmaker[AsyncSession] | None = None
        if database_url:
            self._engine = create_async_engine(
                database_url,
                pool_pre_ping=True,
                future=True,
            )
            self._sessionmaker = async_sessionmaker(
                bind=self._engine,
                expire_on_commit=False,
                class_=AsyncSession,
            )

    def is_configured(self) -> bool:
        return self._engine is not None

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        if self._sessionmaker is None:
            raise RuntimeError("Database URL is not configured.")
        async with self._sessionmaker() as db_session:
            yield db_session

    async def check_connectivity(self) -> DependencyCheck:
        if self._engine is None:
            return DependencyCheck(
                state="not_configured",
                detail="KIZUNA_DATABASE_URL is not set.",
            )
        started = time.perf_counter()
        try:
            async with asyncio.timeout(self._timeout_seconds):
                async with self._engine.connect() as conn:
                    await conn.execute(text("SELECT 1"))
            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return DependencyCheck(state="healthy", latency_ms=latency_ms)
        except Exception as exc:  # noqa: BLE001 - readiness probe must report failure safely
            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return DependencyCheck(
                state="unhealthy",
                latency_ms=latency_ms,
                detail=f"{type(exc).__name__}: connectivity check failed.",
            )

    async def close(self) -> None:
        if self._engine is not None:
            await self._engine.dispose()
