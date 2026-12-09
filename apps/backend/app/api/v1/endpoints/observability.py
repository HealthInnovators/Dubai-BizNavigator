"""Observability KPI snapshot, Langfuse health, and PRD benchmark target endpoints."""

from __future__ import annotations

import os
from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import AppContainer, get_container, require_permission
from app.core.rbac import PermissionCode
from app.core.security import AuthContext

router = APIRouter(prefix="/observability", tags=["Observability & Evaluation"])


@router.get("/metrics")
async def get_observability_metrics(
    auth: AuthContext = Depends(require_permission(PermissionCode.ORG_READ)),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Return aggregated non-PII AI performance metrics, telemetry status, and PRD targets."""
    _ = auth
    obs = container.observability
    auth_ok = obs.auth_check()
    return {
        "langfuse_enabled": container.settings.LANGFUSE_ENABLED,
        "langfuse_degraded": obs.is_degraded,
        "langfuse_auth_ok": auth_ok,
        "langsmith_tracing": os.environ.get("LANGSMITH_TRACING", "false"),
        "langsmith_otel_enabled": os.environ.get("LANGSMITH_OTEL_ENABLED", "false"),
        "kpis": obs.metrics.snapshot(),
        "target_benchmarks": {
            "licensing_recommendation_accuracy_min": 0.95,
            "form_prefill_completeness_min": 0.90,
            "subagent_task_completion_min": 0.98,
            "unsupported_citation_rate_max": 0.01,
            "full_package_latency_p95_seconds_max": 90.0,
            "llm_cost_per_package_usd_max": 2.50,
            "note": "Configured target evaluation benchmarks, not claimed live metrics.",
        },
    }
