"""Async SQLAlchemy 2 session management with transaction-local PostgreSQL RLS binding."""

from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings
from app.core.exceptions import AuthorizationError


class DatabaseManager:
    """Manages async SQLAlchemy pools and strict transaction-local RLS tenant isolation."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.engine: AsyncEngine = create_async_engine(
            settings.DATABASE_URL,
            echo=settings.DB_ECHO,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_pre_ping=True,
        )
        self.session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
            bind=self.engine,
            expire_on_commit=False,
            autoflush=False,
        )

    @asynccontextmanager
    async def tenant_session(self, tenant_id: uuid.UUID) -> AsyncGenerator[AsyncSession, None]:
        """Yield a transaction-scoped session with `SET LOCAL app.current_tenant_id`."""
        if not isinstance(tenant_id, uuid.UUID):
            raise AuthorizationError("Valid tenant UUID is required for database access.")

        async with self.session_factory() as session:
            async with session.begin():
                # Transaction-local setting automatically resets on commit/rollback,
                # preventing pooled connection tenant leakage across requests or workers.
                await session.execute(
                    text("SELECT set_config('app.current_tenant_id', :tid, true)"),
                    {"tid": str(tenant_id)},
                )
                yield session
                await session.flush()
                # On normal exit (no exception), explicitly clear transaction-local tenant
                # before COMMIT; on exception, `session.begin()` rolls back `SET LOCAL`.
                await session.execute(text("SELECT set_config('app.current_tenant_id', '', true)"))

    @asynccontextmanager
    async def worker_tenant_session(
        self, tenant_id: uuid.UUID
    ) -> AsyncGenerator[AsyncSession, None]:
        """Explicit worker helper enforcing isolated per-job transaction-local RLS context."""
        async with self.tenant_session(tenant_id) as session:
            yield session

    @asynccontextmanager
    async def system_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Non-tenant-scoped session for global catalog tables & authentication lookup."""
        async with self.session_factory() as session:
            async with session.begin():
                await session.execute(text("SELECT set_config('app.current_tenant_id', '', true)"))
                yield session

    async def get_tenant_session(self, tenant_id: uuid.UUID) -> AsyncGenerator[AsyncSession, None]:
        """FastAPI dependency helper wrapping `tenant_session`."""
        async with self.tenant_session(tenant_id) as session:
            yield session

    async def ping(self) -> bool:
        """Verify live PostgreSQL connectivity."""
        try:
            async with self.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    async def dispose(self) -> None:
        """Cleanly close database connection pools during shutdown."""
        await self.engine.dispose()
