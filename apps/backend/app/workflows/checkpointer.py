"""PostgreSQL-backed LangGraph checkpointer with tenant-scoped authorization."""

from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.core.config import Settings
from app.core.exceptions import AuthorizationError
from app.database.session import DatabaseManager
from app.repositories.agent_repo import AgentExecutionRepository


class PostgresCheckpointerManager:
    """Manages psycopg connection pool and LangGraph AsyncPostgresSaver lifecycle."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._pool: AsyncConnectionPool[Any] | None = None
        self._saver: AsyncPostgresSaver | None = None

    async def startup(self) -> AsyncPostgresSaver:
        """Open connection pool and ensure LangGraph PostgreSQL checkpoint schema exists."""
        # Schema setup uses owner DSN so checkpoint DDL succeeds cleanly even when
        # runtime queries execute under `dbn_app`.
        setup_pool: AsyncConnectionPool[Any] = AsyncConnectionPool(
            conninfo=self._settings.MIGRATION_DATABASE_URL.replace(
                "postgresql+psycopg://", "postgresql://"
            ),
            min_size=1,
            max_size=2,
            open=False,
            kwargs={"autocommit": True, "row_factory": dict_row},
        )
        await setup_pool.open()
        try:
            setup_saver = AsyncPostgresSaver(setup_pool)
            await setup_saver.setup()
            async with setup_pool.connection() as conn:
                has_role = await (
                    await conn.execute("SELECT 1 FROM pg_roles WHERE rolname = 'dbn_app'")
                ).fetchone()
                if has_role:
                    await conn.execute(
                        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "
                        "checkpoints, checkpoint_blobs, checkpoint_writes, checkpoint_migrations "
                        "TO dbn_app;"
                    )
        finally:
            await setup_pool.close()

        self._pool = AsyncConnectionPool(
            conninfo=self._settings.psycopg_dsn,
            min_size=1,
            max_size=max(2, self._settings.DB_POOL_SIZE),
            open=False,
            kwargs={"autocommit": True, "row_factory": dict_row},
        )
        await self._pool.open()
        self._saver = AsyncPostgresSaver(self._pool)
        return self._saver

    @property
    def saver(self) -> AsyncPostgresSaver:
        """Return initialized AsyncPostgresSaver instance."""
        if self._saver is None:
            raise RuntimeError("PostgresCheckpointerManager has not been started.")
        return self._saver

    async def shutdown(self) -> None:
        """Close the async psycopg connection pool cleanly."""
        if self._pool is not None:
            await self._pool.close()
            self._pool = None
            self._saver = None

    @asynccontextmanager
    async def open(self) -> AsyncGenerator[AsyncPostgresSaver, None]:
        """Async context manager starting the checkpointer pool and closing on exit."""
        saver = await self.startup()
        try:
            yield saver
        finally:
            await self.shutdown()


class AuthorizedCheckpointerService:
    """Enforces database tenant ownership BEFORE reading or resuming any thread_id."""

    def __init__(
        self,
        *,
        db: DatabaseManager,
        checkpointer_manager: PostgresCheckpointerManager,
    ) -> None:
        self._db = db
        self._mgr = checkpointer_manager

    @staticmethod
    def build_thread_id(tenant_id: uuid.UUID, session_id: uuid.UUID) -> str:
        """Construct tenant-namespaced LangGraph thread identifier."""
        return f"{tenant_id}:{session_id}"

    async def verify_thread_access(self, *, tenant_id: uuid.UUID, thread_id: str) -> uuid.UUID:
        """Verify tenant owns `thread_id` via RLS-scoped agent_sessions table."""
        expected_prefix = f"{tenant_id}:"
        if not thread_id.startswith(expected_prefix):
            raise AuthorizationError("Thread identifier does not belong to authenticated tenant.")

        async with self._db.tenant_session(tenant_id) as db_sess:
            repo = AgentExecutionRepository(db_sess, tenant_id)
            agent_sess = await repo.assert_thread_authorized(thread_id=thread_id)
            return agent_sess.id

    async def get_latest_state(
        self, *, tenant_id: uuid.UUID, thread_id: str
    ) -> dict[str, Any] | None:
        """Read latest LangGraph checkpoint tuple only after tenant authorization passes."""
        await self.verify_thread_access(tenant_id=tenant_id, thread_id=thread_id)
        cfg = {"configurable": {"thread_id": thread_id}}
        tup = await self._mgr.saver.aget_tuple(cfg)  # type: ignore[arg-type]
        if tup is None:
            return None
        return {
            "thread_id": thread_id,
            "checkpoint_id": tup.checkpoint.get("id"),
            "channel_values": tup.checkpoint.get("channel_values", {}),
            "metadata": tup.metadata,
        }
