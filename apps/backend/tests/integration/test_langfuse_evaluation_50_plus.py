"""Verify 56-scenario dataset coverage, official source grounding, & Langfuse quality gates."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from evals.run_langfuse_evals import DEFAULT_DATASET_PATH, run_evaluation_suite

REQUIRED_BUSINESS_CATEGORIES = {
    "technology_startup",
    "consulting",
    "ecommerce",
    "saas",
    "fintech",
    "trading",
    "international_holding",
    "corporate_branch",
}


def test_dataset_contains_at_least_50_expert_scenarios_and_official_sources() -> None:
    """Confirm 50+ scenarios across all 8 required business types with official citations."""
    cases = json.loads(Path(DEFAULT_DATASET_PATH).read_text(encoding="utf-8"))
    assert len(cases) >= 50

    categories_seen = {str(c["category"]) for c in cases}
    assert REQUIRED_BUSINESS_CATEGORIES.issubset(categories_seen)

    for item in cases:
        assert item["expected"]["pathway"] in {"Mainland_DET", "FreeZone"}
        assert len(item["expected"]["authorities"]) >= 1
        sources = item.get("supporting_official_sources") or []
        assert len(sources) >= 1
        for src in sources:
            assert str(src["url"]).startswith("https://")


@pytest.mark.asyncio
async def test_langfuse_evaluation_passes_all_prd_quality_gates_across_56_cases() -> None:
    """Run deterministic & agent evaluation pipeline across all 56 scenarios cleanly."""
    summary = await run_evaluation_suite(dry_run=True)
    assert summary["dataset_size"] >= 50
    assert summary["evaluation_version"] == "v2.0-56-scenarios"
    assert summary["quality_gates_passed"] is True, f"Failed gates: {summary['gate_checks']}"
    assert summary["metrics"]["avg_licensing_accuracy"] >= 0.95
    assert summary["metrics"]["avg_unsupported_citation_rate"] < 0.01
    assert summary["metrics"]["avg_pii_masking_integrity"] == 1.0
