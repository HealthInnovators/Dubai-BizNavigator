"""Concurrent performance benchmark runner validating PRD latency, streaming, DB & rate limits."""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from pathlib import Path
from typing import Any

from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.agents.contracts import HITLDecisionPayload
from app.agents.orchestrator import DubaiBizNavigatorOrchestrator
from app.core.config import Environment, Settings
from app.database.session import DatabaseManager
from app.guardrails import NemoGuardrailsAdapter
from app.integrations.framework import ClassifiedIntegrationError, TokenBucketRateLimiter
from app.licensing.intake import BusinessIntakeProfile, ShareholderEntry
from app.licensing.scoring_engine import evaluate_licensing_options
from app.main import create_app
from app.observability.langfuse_client import LangfuseObservabilityService


def _p95(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, int(0.95 * (len(ordered) - 1)))
    return round(ordered[idx], 4)


async def run_performance_benchmarks(*, concurrency: int = 8) -> dict[str, Any]:
    """Measure concurrent licensing, full setup, SSE TTFB, DB throughput & rate limiting."""
    settings = Settings(
        ENVIRONMENT=Environment.TESTING,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        MIGRATION_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator_test",
        LANGFUSE_ENABLED=False,
        EXPOSE_AUTH_DEBUG_TOKENS=True,
        LOG_JSON=False,
    )

    # 1. Concurrent Initial Recommendation Latency (target <= 30.0s p95)
    async def _one_rec(idx: int) -> float:
        t0 = time.perf_counter()
        profile = BusinessIntakeProfile(
            proposed_company_name=f"PerfVenture {idx}",
            industry_sector="B2B SaaS Software",
            business_description="Cloud SaaS startup performance benchmark",
            business_activity="Computer Programming & SaaS",
            revenue_model="B2B",
            saas_or_marketplace_model="saas",
            target_customers=["MENA Enterprise"],
            uae_local_market_required=idx % 2 == 0,
            international_trading_required=True,
            expected_annual_revenue_aed=600_000.0,
            number_of_founders=1,
            shareholding_structure=[
                ShareholderEntry(holder_name="Founder", ownership_percentage=100.0)
            ],
            number_of_employees=3,
            available_capital_aed=120_000.0,
            preferred_setup_budget_aed=40_000.0,
        )
        evaluate_licensing_options(profile)
        return time.perf_counter() - t0

    rec_latencies = await asyncio.gather(*(_one_rec(i) for i in range(concurrency)))

    # 2. Full Setup Package + First-Token SSE Stream Latency (targets <= 90s p95 & <= 2s TTFB)
    obs = LangfuseObservabilityService(settings=settings)
    guardrails = NemoGuardrailsAdapter(settings=settings, metrics=obs.metrics)
    orch = DubaiBizNavigatorOrchestrator(
        settings=settings, observability=obs, guardrails=guardrails
    )

    async def _one_full_workflow(idx: int) -> tuple[float, float]:
        t0 = time.perf_counter()
        first_event_latency = 0.0
        tenant_id = str(uuid.uuid4())
        session_id = f"perf-wf-{idx}-{uuid.uuid4().hex[:6]}"
        intake = {
            "company_name": f"PerfCloud {idx}",
            "industry_sector": "B2B SaaS Software",
            "revenue_model": "Annual B2B Subscriptions",
            "uae_local_trade": False,
            "visa_quota_needed": 2,
            "office_preference": "flexi_desk",
            "capital_aed": 90_000,
            "preferred_bank_tier": "digital",
            "founders": [
                {
                    "full_name": "Perf Founder",
                    "nationality": "UAE",
                    "is_uae_resident": True,
                    "ownership_percentage": 100.0,
                }
            ],
        }
        gate1_meta: dict[str, Any] = {}
        async for evt in orch.stream_setup_workflow(
            tenant_id=tenant_id,
            session_id=session_id,
            user_id="perf-runner",
            startup_intake=intake,
        ):
            if first_event_latency == 0.0:
                first_event_latency = time.perf_counter() - t0
            if evt.get("event_type") == "hitl_interrupt":
                gate1_meta = dict(evt.get("metadata") or {})

        gate2_meta: dict[str, Any] = {}
        async for evt in orch.resume_hitl(
            tenant_id=tenant_id,
            session_id=session_id,
            decision=HITLDecisionPayload(
                gate_id=str(gate1_meta.get("gate_id", "g1")),
                gate_type="jurisdiction_lock",
                decision="approve",
                authorized_by_user=True,
                selected_pathway=gate1_meta.get("recommended_pathway", "FreeZone"),
                selected_authority=gate1_meta.get("recommended_authority", "DIC"),
            ),
        ):
            if evt.get("event_type") == "hitl_interrupt":
                gate2_meta = dict(evt.get("metadata") or {})

        async for _ in orch.resume_hitl(
            tenant_id=tenant_id,
            session_id=session_id,
            decision=HITLDecisionPayload(
                gate_id=str(gate2_meta.get("gate_id", "g2")),
                gate_type="submission_signoff",
                decision="approve",
                authorized_by_user=True,
            ),
        ):
            pass

        return time.perf_counter() - t0, first_event_latency

    wf_pairs = await asyncio.gather(*(_one_full_workflow(i) for i in range(concurrency)))
    full_latencies = [p[0] for p in wf_pairs]
    stream_ttfb = [p[1] for p in wf_pairs]

    # 3. Concurrent Database Query Latency + API Health + Rate Limiter Validation
    db = DatabaseManager(settings)
    db_latencies: list[float] = []
    try:

        async def _db_ping() -> float:
            t0 = time.perf_counter()
            async with db.system_session() as sess:
                await sess.execute(text("SELECT 1"))
            return time.perf_counter() - t0

        db_latencies = list(await asyncio.gather(*(_db_ping() for _ in range(concurrency))))
    finally:
        await db.dispose()

    # 4. API health concurrency check
    app = create_app(settings)
    api_latencies: list[float] = []
    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:

            async def _api_hit() -> float:
                t0 = time.perf_counter()
                resp = await client.get("/api/v1/health")
                assert resp.status_code == 200
                return time.perf_counter() - t0

            api_latencies = list(await asyncio.gather(*(_api_hit() for _ in range(concurrency))))

    # 5. Rate limiter burst check
    limiter = TokenBucketRateLimiter(requests_per_minute=60, burst=5)
    rate_limited_triggered = False
    for _ in range(10):
        try:
            await limiter.acquire()
        except ClassifiedIntegrationError:
            rate_limited_triggered = True
            break

    return {
        "concurrency": concurrency,
        "initial_recommendation_p95_seconds": _p95(list(rec_latencies)),
        "full_package_p95_seconds": _p95(full_latencies),
        "stream_first_event_p95_seconds": _p95(stream_ttfb),
        "db_query_p95_seconds": _p95(db_latencies),
        "api_health_p95_seconds": _p95(api_latencies),
        "rate_limiter_enforced": rate_limited_triggered,
        "targets_met": {
            "initial_recommendation_lte_30s": _p95(list(rec_latencies)) <= 30.0,
            "full_package_lte_90s": _p95(full_latencies) <= 90.0,
            "streaming_starts_lte_2s": _p95(stream_ttfb) <= 2.0,
            "rate_limiting_active": rate_limited_triggered,
        },
        "disclaimer": (
            "Measured under controlled local concurrent workloads against test PostgreSQL & mock LLM/external transports; "
            "live external LLM/network latency varies with upstream provider response times."
        ),
    }


def main() -> None:
    if hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    report = asyncio.run(run_performance_benchmarks(concurrency=8))
    out = Path(__file__).resolve().parents[1] / "evals" / "latest_performance_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
