"""Automated Langfuse dataset evaluation runner and PRD quality-gate enforcer.

Usage:
    uv run --directory apps/backend python evals/run_langfuse_evals.py --dry-run
    uv run --directory apps/backend python evals/run_langfuse_evals.py --sync-langfuse
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any

from app.agents.contracts import HITLDecisionPayload
from app.agents.orchestrator import DubaiBizNavigatorOrchestrator
from app.core.config import Environment, Settings
from app.core.logging import get_logger
from app.guardrails import NemoGuardrailsAdapter
from app.observability.langfuse_client import LangfuseObservabilityService
from evals.dataset import DatasetValidationError, load_dataset
from evals.evaluators import CaseEvaluationResult, evaluate_workflow_case
from evals.offline import OfflineEvaluationError, isolated_settings, offline_evaluation

logger = get_logger("biznavigator.evals.runner")

PRD_QUALITY_GATES: dict[str, float] = {
    "licensing_accuracy_min": 0.95,
    "form_prefill_completeness_min": 0.90,
    "subagent_task_completion_min": 0.98,
    "unsupported_citation_rate_max": 0.01,
    "full_package_latency_p95_seconds_max": 90.0,
    "llm_cost_per_package_usd_max": 2.50,
    "pii_masking_integrity_min": 1.0,
}

DEFAULT_DATASET_PATH = Path(__file__).resolve().parent / "dataset_dubai_setup.json"


async def _run_evaluation_suite(
    *,
    dataset_path: Path = DEFAULT_DATASET_PATH,
    sync_langfuse: bool = False,
    dry_run: bool = False,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Execute curated dataset cases via `DubaiBizNavigatorOrchestrator` & check quality gates."""
    cases = load_dataset(dataset_path)
    cfg = settings or Settings(
        ENVIRONMENT=Environment.TESTING,
        LANGFUSE_ENABLED=not dry_run,
        LOG_JSON=False,
    )
    obs = LangfuseObservabilityService(settings=cfg)
    try:
        return await _evaluate_cases(cases, cfg, obs, sync_langfuse=sync_langfuse, dry_run=dry_run)
    finally:
        await obs.shutdown()


async def _evaluate_cases(
    cases: list[dict[str, Any]],
    cfg: Settings,
    obs: LangfuseObservabilityService,
    *,
    sync_langfuse: bool,
    dry_run: bool,
) -> dict[str, Any]:
    guardrails = NemoGuardrailsAdapter(settings=cfg, metrics=obs.metrics)
    orchestrator = DubaiBizNavigatorOrchestrator(
        settings=cfg,
        observability=obs,
        guardrails=guardrails,
    )

    if sync_langfuse and obs.client is not None and not obs.is_degraded:
        dataset_name = "dubai_biznavigator_setup_eval_v1"
        try:
            obs.client.create_dataset(name=dataset_name)
        except Exception as exc:
            logger.warning("langfuse_dataset_create_skipped", error=type(exc).__name__)
        for item in cases:
            try:
                obs.client.create_dataset_item(
                    dataset_name=dataset_name,
                    input=item["input"],
                    expected_output=item["expected"],
                    metadata={"case_id": item["id"], "category": item["category"]},
                )
            except Exception as exc:
                logger.warning("langfuse_dataset_item_sync_failed", error=type(exc).__name__)
                break

    results: list[CaseEvaluationResult] = []
    for item in cases:
        case_id = str(item["id"])
        tenant_id = str(uuid.uuid4())
        session_id = f"eval-{case_id}-{uuid.uuid4().hex[:6]}"
        start = time.perf_counter()

        gate1_meta: dict[str, Any] = {}
        async for evt in orchestrator.stream_setup_workflow(
            tenant_id=tenant_id,
            session_id=session_id,
            user_id="eval-runner",
            startup_intake=item["input"],
        ):
            if evt.get("event_type") == "hitl_interrupt":
                gate1_meta = dict(evt.get("metadata") or {})

        gate2_meta: dict[str, Any] = {}
        async for evt in orchestrator.resume_hitl(
            tenant_id=tenant_id,
            session_id=session_id,
            decision=HITLDecisionPayload(
                gate_id=str(gate1_meta.get("gate_id", "gate1_eval")),
                gate_type="jurisdiction_lock",
                decision="approve",
                authorized_by_user=True,
                selected_pathway=gate1_meta.get("recommended_pathway", "FreeZone"),
                selected_authority=gate1_meta.get("recommended_authority", "DIC"),
            ),
        ):
            if evt.get("event_type") == "hitl_interrupt":
                gate2_meta = dict(evt.get("metadata") or {})

        async for _ in orchestrator.resume_hitl(
            tenant_id=tenant_id,
            session_id=session_id,
            decision=HITLDecisionPayload(
                gate_id=str(gate2_meta.get("gate_id", "gate2_eval")),
                gate_type="submission_signoff",
                decision="approve",
                authorized_by_user=True,
            ),
        ):
            pass

        elapsed = time.perf_counter() - start
        final_state = await orchestrator.get_state(tenant_id=tenant_id, session_id=session_id)
        scorecard = evaluate_workflow_case(
            case_id=case_id,
            category=str(item["category"]),
            state=final_state,
            expected=dict(item["expected"]),
            latency_seconds=elapsed,
            estimated_cost_usd=0.0,
            allow_sample_citations=dry_run,
        )
        results.append(scorecard)

        wf_id = obs.workflow_trace_id(tenant_id, session_id)
        for metric_name, metric_val in (
            ("licensing_accuracy", scorecard.licensing_accuracy),
            ("form_prefill_completeness", scorecard.form_prefill_completeness),
            ("citation_validity_rate", scorecard.citation_validity_rate),
            ("pii_masking_integrity", scorecard.pii_masking_integrity),
        ):
            obs.record_score(trace_id=wf_id, name=metric_name, value=metric_val)

    n = len(results)
    avg_licensing = sum(r.licensing_accuracy for r in results) / n
    avg_prefill = sum(r.form_prefill_completeness for r in results) / n
    avg_completion = sum(r.task_completed for r in results) / n
    avg_citation = sum(r.citation_validity_rate for r in results) / n
    avg_unsupported = sum(r.unsupported_citation_rate for r in results) / n
    avg_banking = sum(r.banking_readiness_coverage for r in results) / n
    avg_compliance = sum(r.compliance_checklist_completeness for r in results) / n
    avg_pii = sum(r.pii_masking_integrity for r in results) / n
    avg_cost = sum(r.estimated_cost_usd for r in results) / n
    sorted_lat = sorted(r.latency_seconds for r in results)
    p95_latency = sorted_lat[int(0.95 * (len(sorted_lat) - 1))] if sorted_lat else 0.0

    gate_checks = {
        "licensing_accuracy": avg_licensing >= PRD_QUALITY_GATES["licensing_accuracy_min"],
        "form_prefill_completeness": avg_prefill
        >= PRD_QUALITY_GATES["form_prefill_completeness_min"],
        "subagent_task_completion": avg_completion
        >= PRD_QUALITY_GATES["subagent_task_completion_min"],
        "unsupported_citation_rate": avg_unsupported
        < PRD_QUALITY_GATES["unsupported_citation_rate_max"],
        "full_package_latency_p95": p95_latency
        <= PRD_QUALITY_GATES["full_package_latency_p95_seconds_max"],
        "llm_cost_per_package": dry_run
        and avg_cost < PRD_QUALITY_GATES["llm_cost_per_package_usd_max"],
        "complete_results": len(results) == len(cases)
        and all(r.schema_validity == 1.0 for r in results),
        "pii_masking_integrity": avg_pii >= PRD_QUALITY_GATES["pii_masking_integrity_min"],
    }

    return {
        "evaluation_version": "v2.0-56-scenarios",
        "dataset_size": len(results),
        "execution_mode": "deterministic_sample_workflow" if dry_run else "application_workflow",
        "quality_gate_scope": "offline_sample_artifacts" if dry_run else "workflow_artifacts",
        "live_model_quality_verified": False,
        "langfuse_delivery_verified": False,
        "cost_measurement": "simulated_zero" if dry_run else "unavailable",
        "metrics": {
            "avg_licensing_accuracy": round(avg_licensing, 4),
            "avg_citation_grounding_rate": round(avg_citation, 4),
            "avg_form_prefill_completeness": round(avg_prefill, 4),
            "avg_banking_readiness_coverage": round(avg_banking, 4),
            "avg_compliance_coverage": round(avg_compliance, 4),
            "avg_subagent_task_completion": round(avg_completion, 4),
            "avg_unsupported_citation_rate": round(avg_unsupported, 4),
            "p95_latency_seconds": round(p95_latency, 4),
            "avg_estimated_cost_usd": round(avg_cost, 4) if dry_run else None,
            "avg_pii_masking_integrity": round(avg_pii, 4),
        },
        "quality_gates_passed": all(gate_checks.values()),
        "gate_checks": gate_checks,
        "target_benchmarks": PRD_QUALITY_GATES,
        "cases": [asdict(r) for r in results],
    }


async def run_evaluation_suite(
    *,
    dataset_path: Path = DEFAULT_DATASET_PATH,
    sync_langfuse: bool = False,
    dry_run: bool = False,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Evaluate real workflow logic; offline samples never establish live model quality."""
    if dry_run:
        if sync_langfuse:
            raise OfflineEvaluationError("Dataset sync is incompatible with offline evaluation")
        with offline_evaluation() as attempts:
            summary = await _run_evaluation_suite(
                dataset_path=dataset_path, dry_run=True, settings=isolated_settings(settings)
            )
            if attempts:
                raise OfflineEvaluationError(
                    "Unexpected external operation during offline evaluation"
                )
            summary["offline_external_attempts"] = len(attempts)
            return summary
    return await _run_evaluation_suite(
        dataset_path=dataset_path, sync_langfuse=sync_langfuse, settings=settings
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Dubai BizNavigator Langfuse evaluations.")
    parser.add_argument(
        "--dry-run", action="store_true", help="Execute offline without Langfuse API calls."
    )
    parser.add_argument(
        "--sync-langfuse", action="store_true", help="Upsert dataset items to Langfuse."
    )
    parser.add_argument(
        "--output", type=str, default="", help="Optional path to persist JSON evaluation report."
    )
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET_PATH)
    args = parser.parse_args()

    try:
        summary = asyncio.run(
            run_evaluation_suite(
                dataset_path=args.dataset, dry_run=args.dry_run, sync_langfuse=args.sync_langfuse
            )
        )
    except (DatasetValidationError, OfflineEvaluationError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                key: summary[key]
                for key in (
                    "dataset_size",
                    "execution_mode",
                    "quality_gate_scope",
                    "live_model_quality_verified",
                    "langfuse_delivery_verified",
                    "cost_measurement",
                )
            },
            indent=2,
        )
    )
    if args.output:
        Path(args.output).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary["metrics"], indent=2))
    print(
        json.dumps(
            {
                "quality_gates_passed": summary["quality_gates_passed"],
                "gate_checks": summary["gate_checks"],
            },
            indent=2,
        )
    )
    return 0 if summary["quality_gates_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
