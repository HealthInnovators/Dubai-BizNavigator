"""Performance benchmark validation tests against PRD latency & concurrency targets."""

from __future__ import annotations

import pytest

from scripts.run_performance_benchmark import run_performance_benchmarks


@pytest.mark.asyncio
async def test_concurrent_performance_targets_met() -> None:
    """Validate concurrent licensing, full setup, SSE TTFB, DB throughput & rate limiting."""
    report = await run_performance_benchmarks(concurrency=5)
    assert report["targets_met"]["initial_recommendation_lte_30s"] is True
    assert report["targets_met"]["full_package_lte_90s"] is True
    assert report["targets_met"]["streaming_starts_lte_2s"] is True
    assert report["targets_met"]["rate_limiting_active"] is True
    assert report["db_query_p95_seconds"] < 2.0
