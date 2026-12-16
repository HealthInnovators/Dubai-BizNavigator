"""Resilient Langfuse SDK v5+ observability service with PII masking & zero OTLP conflict."""

from __future__ import annotations

import asyncio
import os
import re
import sys
import time
from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from types import TracebackType
from typing import Any, Literal

from langfuse import Langfuse, propagate_attributes

from app.core.config import Settings
from app.core.logging import get_logger
from app.observability.metrics import PerformanceMetricsCollector
from app.observability.redaction import (
    build_allowlisted_metadata,
    langfuse_mask_callback,
    mask_telemetry_payload,
)

logger = get_logger("biznavigator.observability")

_workflow_trace: ContextVar[str | None] = ContextVar("workflow_trace", default=None)
_observation_depth: ContextVar[int] = ContextVar("observation_depth", default=0)

ObservationType = Literal[
    "span",
    "generation",
    "agent",
    "tool",
    "chain",
    "retriever",
    "evaluator",
    "guardrail",
]


class LangfuseObservabilityService:
    """Manages Langfuse client lifecycle, nested agent traces, masking, scores, and KPIs."""

    def __init__(
        self,
        settings: Settings,
        client: Any | None = None,
        metrics: PerformanceMetricsCollector | None = None,
    ) -> None:
        # Enforce LangSmith & competing OTLP flags disabled
        os.environ["LANGSMITH_TRACING"] = "false"
        os.environ["LANGSMITH_OTEL_ENABLED"] = "false"

        self._settings = settings
        self._client: Any | None = client
        self._metrics = metrics or PerformanceMetricsCollector()
        self._degraded = False
        self._owns_client = False

        if (
            self._client is None
            and settings.LANGFUSE_ENABLED
            and settings.LANGFUSE_PUBLIC_KEY.strip()
        ):
            try:
                secret = settings.LANGFUSE_SECRET_KEY.get_secret_value().strip()
                if secret:
                    self._client = Langfuse(
                        public_key=settings.LANGFUSE_PUBLIC_KEY,
                        secret_key=secret,
                        base_url=settings.LANGFUSE_BASE_URL,
                        environment=settings.ENVIRONMENT.value,
                        release=settings.APP_VERSION,
                        mask=langfuse_mask_callback,
                        tracing_enabled=True,
                    )
                    self._owns_client = True
                else:
                    self._degraded = True
                    logger.warning("langfuse_missing_secret_degraded")
            except Exception as exc:
                self._degraded = True
                logger.warning("langfuse_init_failed_degraded_mode", error=type(exc).__name__)

    @property
    def client(self) -> Any | None:
        """Return active Langfuse client instance when available."""
        return self._client

    @property
    def metrics(self) -> PerformanceMetricsCollector:
        """Return attached performance metrics collector."""
        return self._metrics

    @property
    def is_degraded(self) -> bool:
        """Return True when Langfuse failed/unavailable and observability failed safely."""
        return self._degraded

    def auth_check(self) -> bool:
        """Verify Langfuse authentication safely when configured."""
        if not self._settings.LANGFUSE_ENABLED or self._client is None:
            return False
        try:
            ok = bool(self._client.auth_check())
            self._degraded = not ok
            return ok
        except Exception as exc:
            self._degraded = True
            logger.warning("langfuse_auth_check_failed", error=type(exc).__name__)
            return False

    def get_langchain_callback_handler(self) -> Any | None:
        """Return a Langfuse CallbackHandler when telemetry is enabled and healthy."""
        if (
            not self._settings.LANGFUSE_ENABLED
            or not self._settings.LANGFUSE_PUBLIC_KEY.strip()
            or self._client is None
        ):
            return None
        try:
            from langfuse.langchain import CallbackHandler

            return CallbackHandler(public_key=self._settings.LANGFUSE_PUBLIC_KEY)
        except Exception as exc:
            self._degraded = True
            logger.warning("langfuse_callback_handler_failed", error=type(exc).__name__)
            return None

    @staticmethod
    def mask_pii(payload: Any) -> Any:
        """Redact sensitive UAE identifiers, emails, financials, and credentials pre-ingest."""
        return mask_telemetry_payload(payload)

    @contextmanager
    def _context_boundary(self, stack: ExitStack) -> Generator[None, None, None]:
        """Finish SDK contexts without masking or suppressing application failures."""
        error_info: tuple[
            type[BaseException] | None, BaseException | None, TracebackType | None
        ] = (None, None, None)
        try:
            yield
        except BaseException:
            error_info = sys.exc_info()
            raise
        finally:
            try:
                stack.__exit__(*error_info)
            except Exception as exc:
                self._degraded = True
                logger.warning("langfuse_context_finish_failed", error=type(exc).__name__)

    @contextmanager
    def tenant_trace_context(
        self,
        *,
        tenant_id: str,
        session_id: str,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        trace_name: str | None = None,
    ) -> Generator[dict[str, Any], None, None]:
        """Propagate allowlisted multi-tenant attributes cleanly (never an auth substitute)."""
        enriched = {
            **(metadata or {}),
            "tenant_id": tenant_id,
            "organization_id": tenant_id,
            "session_id": session_id,
            "environment": self._settings.ENVIRONMENT.value,
            "application_version": self._settings.APP_VERSION,
        }
        clean_metadata = build_allowlisted_metadata(enriched)

        if not self._settings.LANGFUSE_ENABLED or self._client is None or self._degraded:
            yield {"user_id": tenant_id, "session_id": session_id, "metadata": clean_metadata}
            return

        context = {"user_id": tenant_id, "session_id": session_id, "metadata": clean_metadata}
        token = _workflow_trace.set(self.workflow_trace_id(tenant_id, session_id))
        stack = ExitStack()
        try:
            stack.enter_context(
                propagate_attributes(
                    user_id=tenant_id,
                    session_id=session_id,
                    tags=tags or ["dubai-biznavigator", self._settings.ENVIRONMENT.value],
                    metadata=clean_metadata,
                    version=self._settings.APP_VERSION,
                    environment=self._settings.ENVIRONMENT.value,
                    trace_name=trace_name,
                )
            )
        except Exception as exc:
            self._degraded = True
            logger.warning("langfuse_propagate_failed_degraded", error=type(exc).__name__)
        try:
            with self._context_boundary(stack):
                yield context
        finally:
            _workflow_trace.reset(token)

    @staticmethod
    def workflow_trace_id(tenant_id: str, session_id: str) -> str:
        """Use the installed SDK's valid trace format, stable across HITL resumes."""
        return str(Langfuse.create_trace_id(seed=f"{tenant_id}:{session_id}"))

    @contextmanager
    def observe_component(
        self,
        *,
        name: str,
        as_type: ObservationType = "span",
        metadata: dict[str, Any] | None = None,
        input_summary: Any | None = None,
    ) -> Generator[dict[str, Any], None, None]:
        """Trace a nested orchestrator, subagent, tool, guardrail, or HTTP span safely."""
        start = time.perf_counter()
        safe_meta = build_allowlisted_metadata(
            {
                **(metadata or {}),
                "environment": self._settings.ENVIRONMENT.value,
                "application_version": self._settings.APP_VERSION,
            }
        )
        safe_in = self.mask_pii(input_summary) if input_summary is not None else None
        span_ctx: dict[str, Any] = {"name": name, "as_type": as_type, "metadata": safe_meta}

        stack = ExitStack()
        otel_cm: Any | None = None
        if self._settings.LANGFUSE_ENABLED and self._client is not None and not self._degraded:
            try:
                otel_cm = self._client.start_as_current_observation(
                    name=name,
                    as_type=as_type,
                    input=safe_in,
                    metadata=safe_meta,
                    **(
                        {"trace_context": {"trace_id": _workflow_trace.get()}}
                        if _workflow_trace.get() and _observation_depth.get() == 0
                        else {}
                    ),
                )
                stack.enter_context(otel_cm)
            except Exception as exc:
                self._degraded = True
                logger.warning(
                    "langfuse_span_start_failed", component=name, error=type(exc).__name__
                )
                otel_cm = None

        depth_token = _observation_depth.set(_observation_depth.get() + 1)
        try:
            with self._context_boundary(stack):
                yield span_ctx
        finally:
            _observation_depth.reset(depth_token)
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            span_ctx["duration_ms"] = round(elapsed_ms, 2)
            if as_type == "agent":
                self._metrics.record_agent_duration(name, elapsed_ms)
            elif as_type == "tool":
                self._metrics.record_tool_duration(name, elapsed_ms)

    def record_score(
        self,
        *,
        trace_id: str,
        name: str,
        value: float,
        comment: str = "",
    ) -> None:
        """Record an automated evaluation or compliance score safely in Langfuse."""
        if not self._settings.LANGFUSE_ENABLED or self._client is None or self._degraded:
            return
        try:
            safe_comment = str(self.mask_pii(comment))[:500] if comment else ""
            self._client.create_score(
                trace_id=(
                    trace_id
                    if re.fullmatch(r"[0-9a-f]{32}", trace_id)
                    else Langfuse.create_trace_id(seed=trace_id)
                ),
                name=name,
                value=float(value),
                comment=safe_comment,
            )
        except Exception as exc:
            self._degraded = True
            logger.warning("langfuse_score_failed", score_name=name, error=type(exc).__name__)

    async def flush(self) -> None:
        """Flush buffered Langfuse telemetry safely before worker or app exit."""
        if (
            self._settings.LANGFUSE_ENABLED
            and self._client is not None
            and hasattr(self._client, "flush")
        ):
            try:
                await asyncio.to_thread(self._client.flush)
            except Exception as exc:
                self._degraded = True
                logger.warning("langfuse_flush_failed", error=type(exc).__name__)

    async def shutdown(self) -> None:
        """Release owned SDK workers; injected clients retain external ownership."""
        if self._settings.LANGFUSE_ENABLED and self._client is not None and self._owns_client:
            try:
                await asyncio.to_thread(self._client.shutdown)
            except Exception as exc:
                self._degraded = True
                logger.warning("langfuse_shutdown_failed", error=type(exc).__name__)
        else:
            await self.flush()
