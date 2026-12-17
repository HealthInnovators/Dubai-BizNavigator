"""Standalone async background worker for agent execution & UAE regulatory monitoring."""

from __future__ import annotations

import argparse
import asyncio
import os
import tempfile
import time
import uuid
from collections.abc import Awaitable, Callable
from pathlib import Path

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.database.session import DatabaseManager
from app.observability.langfuse_client import LangfuseObservabilityService
from app.regulatory.monitoring import RegulatoryMonitoringService
from app.repositories.workflow_repo import WorkflowRepository
from app.workflows.engine import AgentExecutionEngine
from app.workflows.events import WorkflowEventBus

logger = get_logger("biznavigator.workers.runner")

WORKER_HEARTBEAT_PATH = Path(
    os.environ.get("WORKER_HEARTBEAT_PATH") or Path(tempfile.gettempdir()) / "dbn_worker_heartbeat"
)


def touch_worker_heartbeat(worker_role: str) -> Path:
    """Update local liveness probe heartbeat file consumed by Docker/Kubernetes probes."""
    try:
        WORKER_HEARTBEAT_PATH.write_text(
            f"{worker_role}:{int(time.time())}",
            encoding="utf-8",
        )
    except OSError:
        pass
    return WORKER_HEARTBEAT_PATH


class BackgroundWorkerRunner:
    """Executes periodic or queued background tasks outside the web request path."""

    def __init__(
        self,
        *,
        settings: Settings,
        observability: LangfuseObservabilityService,
        database: DatabaseManager | None = None,
    ) -> None:
        self._settings = settings
        self._observability = observability
        self._database = database or DatabaseManager(settings)
        self._workflow_engine: AgentExecutionEngine | None = None

    async def dispatch_workflow_once(self, tenant_id: uuid.UUID) -> bool:
        """One serial job in an explicitly configured tenant; never scan all tenants."""
        if not isinstance(tenant_id, uuid.UUID):
            raise ValueError("An explicit tenant UUID is required.")
        if self._workflow_engine is None:
            repository = WorkflowRepository(self._database)
            self._workflow_engine = AgentExecutionEngine(
                settings=self._settings,
                observability=self._observability,
                event_bus=WorkflowEventBus(repository),
                repository=repository,
            )
        touch_worker_heartbeat("workflow_dispatch")
        dispatched = await self._workflow_engine.dispatch_queued_diagnostic(str(tenant_id))
        touch_worker_heartbeat("workflow_dispatch")
        return dispatched

    async def run_workflow_dispatch(self, tenant_id: uuid.UUID, *, repeat: bool = False) -> None:
        failures = 0
        try:
            while True:
                try:
                    await self.dispatch_workflow_once(tenant_id)
                    failures = 0
                except Exception as exc:
                    failures = min(failures + 1, 5)
                    logger.warning("workflow_dispatch_poll_failed", error=type(exc).__name__)
                    if not repeat:
                        raise
                if not repeat:
                    return
                await asyncio.sleep(
                    min(60.0, self._settings.WORKFLOW_DISPATCH_POLL_SECONDS * 2**failures)
                )
        finally:
            await self.shutdown_workflows()

    async def shutdown_workflows(self) -> None:
        if self._workflow_engine is not None:
            await self._workflow_engine.shutdown()
            self._workflow_engine = None

    async def run_task(self, task_name: str, fn: Callable[[], Awaitable[None]]) -> None:
        """Execute a background task once, ensuring Langfuse telemetry flush on exit."""
        logger.info("worker_task_started", task_name=task_name)
        touch_worker_heartbeat(task_name)
        try:
            await fn()
            touch_worker_heartbeat(task_name)
            logger.info("worker_task_completed", task_name=task_name)
        finally:
            await self._observability.flush()

    async def run_regulatory_monitor_once(self) -> int:
        """Execute one scheduled sweep over configured official UAE regulatory sources."""
        monitor = RegulatoryMonitoringService(settings=self._settings, database=self._database)
        outcomes: list[object] = []

        async def _sweep() -> None:
            res = await monitor.run_monitoring_sweep()
            outcomes.extend(res)
            logger.info(
                "regulatory_monitor_sweep_finished",
                sources_checked=len(res),
                changes_detected=sum(1 for r in res if r.changed),
                alerts_created=sum(r.alerts_created for r in res),
            )

        await self.run_task("uae_regulatory_monitoring_sweep", _sweep)
        return len(outcomes)

    async def run_agent_worker_tick(self) -> None:
        """Verify PostgreSQL checkpointer readiness & refresh agent worker heartbeat."""

        async def _tick() -> None:
            async with self._database.system_session() as sess:
                from sqlalchemy import text

                await sess.execute(text("SELECT 1"))
            logger.info("agent_worker_ready_tick", environment=self._settings.ENVIRONMENT.value)

        await self.run_task("agent_worker", _tick)


async def main() -> None:
    """Worker CLI supporting heartbeat, agent_worker, and regulatory_monitor modes."""
    parser = argparse.ArgumentParser(description="Dubai BizNavigator background worker")
    parser.add_argument(
        "--task",
        choices=["heartbeat", "agent_worker", "regulatory_monitor", "workflow_dispatch"],
        default="regulatory_monitor",
    )
    parser.add_argument(
        "--loop", action="store_true", help="Run continuously on configured interval"
    )
    parser.add_argument(
        "--tenant-id", type=uuid.UUID, help="Explicit tenant scope required for workflow_dispatch"
    )
    args = parser.parse_args()
    if args.task == "workflow_dispatch" and args.tenant_id is None:
        parser.error(
            "workflow_dispatch requires --tenant-id; global tenant discovery is unsupported"
        )

    settings = get_settings()
    configure_logging(log_level=settings.LOG_LEVEL, json_logs=settings.LOG_JSON)
    obs = LangfuseObservabilityService(settings=settings)
    db = DatabaseManager(settings)
    runner = BackgroundWorkerRunner(settings=settings, observability=obs, database=db)

    try:
        if args.task == "workflow_dispatch":
            await runner.run_workflow_dispatch(args.tenant_id, repeat=args.loop)
            return
        if args.task == "heartbeat":

            async def _heartbeat() -> None:
                logger.info("worker_foundation_heartbeat", environment=settings.ENVIRONMENT.value)

            await runner.run_task("foundation_heartbeat", _heartbeat)
            return

        if args.task == "agent_worker":
            while True:
                await runner.run_agent_worker_tick()
                if not args.loop:
                    break
                await asyncio.sleep(15)
            return

        while True:
            await runner.run_regulatory_monitor_once()
            if not args.loop:
                break
            await asyncio.sleep(settings.REGULATORY_MONITOR_INTERVAL_MINUTES * 60)
    finally:
        await runner.shutdown_workflows()
        await db.dispose()


if __name__ == "__main__":
    asyncio.run(main())
