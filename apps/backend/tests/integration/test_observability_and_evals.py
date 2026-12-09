"""Integration & resilience tests for Phase 7 Langfuse observability, masking, KPIs, and evals."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

from httpx import ASGITransport, AsyncClient

from app.core.config import Environment, Settings
from app.main import create_app
from app.observability import (
    ALLOWLISTED_METADATA_KEYS,
    LangfuseObservabilityService,
    build_allowlisted_metadata,
    mask_telemetry_payload,
)
from evals.run_langfuse_evals import run_evaluation_suite


def test_telemetry_masking_and_strict_metadata_allowlist() -> None:
    """Verify telemetry redaction scrubs inputs, outputs, exceptions, raw docs & non-allowlisted keys."""
    raw_event = {
        "model_input": "Founder passport_number: N12345678, Emirates ID 784-1990-1234567-1",
        "tool_result": {"iban": "AE070331234567890123456", "phone": "+971 50 123 4567"},
        "raw_document": "base64-sensitive-kyc-bytes-do-not-ship",
        "email": "founder@secret.ae",
        "exception": RuntimeError("Failed for IBAN AE070331234567890123456"),
    }
    scrubbed = mask_telemetry_payload(raw_event)
    serialized = json.dumps(scrubbed, default=str)
    for forbidden in (
        "N12345678",
        "784-1990-1234567-1",
        "AE070331234567890123456",
        "base64-sensitive-kyc-bytes-do-not-ship",
        "founder@secret.ae",
    ):
        assert forbidden not in serialized

    assert os.environ.get("LANGSMITH_TRACING") == "false"
    assert os.environ.get("LANGSMITH_OTEL_ENABLED") == "false"

    meta = build_allowlisted_metadata(
        {
            "tenant_id": "t1",
            "organization_id": "t1",
            "agent_name": "licensing-strategist",
            "arbitrary_pii_field": "SHOULD_BE_DROPPED",
        }
    )
    assert set(meta.keys()).issubset(ALLOWLISTED_METADATA_KEYS)
    assert "arbitrary_pii_field" not in meta


async def test_langfuse_outage_resilience_and_metrics_api(test_settings: Settings) -> None:
    """Verify workflows and HTTP routes succeed cleanly when Langfuse SDK/server fails."""
    broken_client = MagicMock()
    broken_client.auth_check.side_effect = ConnectionError("Langfuse Cloud unreachable")
    broken_client.start_as_current_observation.side_effect = RuntimeError("OTel export timeout")
    broken_client.create_score.side_effect = RuntimeError("Score write timeout")
    broken_client.flush.side_effect = RuntimeError("Flush timeout")

    enabled_settings = test_settings.model_copy(update={"LANGFUSE_ENABLED": True})
    app = create_app(enabled_settings)
    slug = f"obs-{uuid.uuid4().hex[:8]}"

    async with app.router.lifespan_context(app):
        # Replace observability client with failing mock simulating Langfuse outage
        obs = LangfuseObservabilityService(settings=enabled_settings, client=broken_client)
        app.state.container.observability = obs
        app.state.container.execution_engine._observability = obs
        app.state.container.execution_engine.orchestrator._observability = obs

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "organization_name": "Telemetry Resilience LLC",
                    "organization_slug": slug,
                    "email": f"ops@{slug}.ae",
                    "password": "StrongPassword123!",
                    "full_name": "Tariq Ops",
                },
            )
            assert reg.status_code == 201
            assert "X-Trace-ID" in reg.headers
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            # Run full demo workflow even while Langfuse SDK fails completely -> must succeed
            demo = await client.post("/api/v1/workflows/demo", headers=headers)
            assert demo.status_code == 200
            assert demo.json()["phase"] == "COMPLETED"

            metrics_resp = await client.get("/api/v1/observability/metrics", headers=headers)
            assert metrics_resp.status_code == 200
            m = metrics_resp.json()
            assert m["langfuse_degraded"] is True
            assert m["langsmith_tracing"] == "false"
            assert m["langsmith_otel_enabled"] == "false"
            assert m["kpis"]["workflow_completed_count"] >= 1
            assert "avg_agent_duration_ms" in m["kpis"]


async def test_langfuse_dataset_eval_suite_meets_quality_gates() -> None:
    """Execute curated Dubai setup dataset eval suite & verify PRD quality gates pass cleanly."""
    summary = await run_evaluation_suite(
        dry_run=True,
        settings=Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=False),
    )
    assert summary["dataset_size"] >= 50
    assert summary["quality_gates_passed"] is True
    assert summary["metrics"]["avg_licensing_accuracy"] >= 0.95
    assert summary["metrics"]["avg_form_prefill_completeness"] >= 0.90
    assert summary["metrics"]["avg_subagent_task_completion"] >= 0.98
    assert summary["metrics"]["avg_unsupported_citation_rate"] < 0.01
    assert summary["metrics"]["p95_latency_seconds"] <= 90.0
    assert summary["metrics"]["avg_pii_masking_integrity"] == 1.0


def test_langfuse_dashboard_configurations() -> None:
    """Verify all 8 required Langfuse evaluation dashboard configurations exist cleanly."""
    dash_path = Path(__file__).resolve().parents[2] / "evals" / "langfuse_dashboards.json"
    dashboards: dict[str, Any] = json.loads(dash_path.read_text(encoding="utf-8"))
    assert len(dashboards["dashboards"]) == 8
    ids = {d["id"] for d in dashboards["dashboards"]}
    assert ids == {
        "agent_performance",
        "workflow_completion",
        "cost_analysis",
        "latency",
        "citation_accuracy",
        "guardrail_violations",
        "failed_executions",
        "pii_protection_events",
    }
