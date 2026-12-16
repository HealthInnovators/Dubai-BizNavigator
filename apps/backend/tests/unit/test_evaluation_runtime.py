"""Offline dataset, score, isolation and CLI regressions; no model/server claims."""

from __future__ import annotations

import copy
import inspect
import json
import socket
from pathlib import Path

import pytest
from pydantic import SecretStr

from app.core.config import Settings
from evals.dataset import DatasetValidationError, load_dataset
from evals.evaluators import (
    eval_citation_grounding,
    eval_pii_masking_integrity,
    evaluate_workflow_case,
)
from evals.offline import OfflineEvaluationError, isolated_settings, offline_evaluation
from evals.run_langfuse_evals import (
    DEFAULT_DATASET_PATH,
    PRD_QUALITY_GATES,
    main,
    run_evaluation_suite,
)


def test_valid_dataset() -> None:
    cases = load_dataset(DEFAULT_DATASET_PATH)
    assert len(cases) == 56
    assert len({case["id"] for case in cases}) == 56


@pytest.mark.parametrize(
    "change",
    [
        "empty",
        "object",
        "duplicate",
        "missing_input",
        "missing_expected",
        "bad_source",
        "bad_profile",
    ],
)
def test_invalid_dataset(change: str, tmp_path: Path) -> None:
    case = load_dataset(DEFAULT_DATASET_PATH)[0]
    values: object = [case]
    if change == "empty":
        values = []
    elif change == "object":
        values = {}
    elif change == "duplicate":
        values = [case, copy.deepcopy(case)]
    elif change.startswith("missing_"):
        case.pop(change.removeprefix("missing_"))
    elif change == "bad_source":
        case["supporting_official_sources"][0]["url"] = "https://untrusted.invalid/"
    else:
        case["input"]["company_name"] = ""
    path = tmp_path / "synthetic_dataset.json"
    path.write_text(json.dumps(values), encoding="utf-8")
    with pytest.raises(DatasetValidationError):
        load_dataset(path)


@pytest.mark.parametrize(
    ("verified", "sample", "url", "allowed", "expected"),
    [
        (True, False, "https://tax.gov.ae/", False, 1.0),
        (False, False, "https://tax.gov.ae/", False, 0.0),
        (True, True, "https://tax.gov.ae/", False, 0.0),
        (True, True, "https://tax.gov.ae/", True, 1.0),
        (True, False, "https://untrusted.invalid/", True, 0.0),
    ],
)
def test_citation_scoring(
    verified: bool, sample: bool, url: str, allowed: bool, expected: float
) -> None:
    state = {
        "regulatory_research": {
            "citations": [{"url": url, "verified": verified, "is_sample_data": sample}]
        }
    }
    assert eval_citation_grounding(state, allow_sample_citations=allowed) == (
        expected,
        1.0 - expected,
    )


def test_missing_results_do_not_pass() -> None:
    result = evaluate_workflow_case(
        case_id="synthetic",
        category="test",
        state={},
        expected={"pathway": "FreeZone"},
        latency_seconds=0,
    )
    assert result.schema_validity == result.task_completed == result.licensing_accuracy == 0
    assert result.pii_masking_integrity == 0
    assert result.form_prefill_completeness == result.calculation_correctness == 0


def test_unverified_duplicate_does_not_inherit_verified_status() -> None:
    state = {
        "regulatory_research": {
            "citations": [
                {"url": "https://tax.gov.ae/", "verified": True},
                {"url": "https://tax.gov.ae/", "verified": False},
            ]
        }
    }
    assert eval_citation_grounding(state) == (0.5, 0.5)


def test_missing_citation_url_is_unsupported() -> None:
    assert eval_citation_grounding(
        {"regulatory_research": {"citations": [{"verified": True}]}}
    ) == (0.0, 1.0)


def test_pii_scoring_and_determinism() -> None:
    state = {"files": {"file.md": {"content": "passport_number: N12345678"}}}
    assert eval_pii_masking_integrity(state) == 0
    args = {
        "case_id": "synthetic",
        "category": "test",
        "state": state,
        "expected": {"pathway": "FreeZone"},
        "latency_seconds": 1.0,
    }
    assert evaluate_workflow_case(**args) == evaluate_workflow_case(**args)
    assert PRD_QUALITY_GATES["licensing_accuracy_min"] == 0.95
    assert PRD_QUALITY_GATES["unsupported_citation_rate_max"] == 0.01


def test_offline_settings_override_explicit_credentials() -> None:
    cfg = Settings(
        _env_file=None,
        ENVIRONMENT="testing",
        LANGFUSE_ENABLED=True,
        OPENAI_API_KEY=SecretStr("synthetic-only"),
    )
    isolated = isolated_settings(cfg)
    assert not isolated.LANGFUSE_ENABLED and not isolated.MEM0_ENABLED
    assert not isolated.OPENAI_API_KEY.get_secret_value()
    assert cfg.LANGFUSE_ENABLED  # Original caller settings remain unchanged.


def test_offline_guard_restores_sockets() -> None:
    original = socket.getaddrinfo
    with offline_evaluation() as attempts:
        with pytest.raises(OfflineEvaluationError):
            socket.getaddrinfo("synthetic.invalid", 443)
        left, right = socket.socketpair()
        left.close()
        right.close()
    assert len(attempts) == 1
    assert socket.getaddrinfo is original


async def test_sync_rejected_in_dry_run() -> None:
    with pytest.raises(OfflineEvaluationError):
        await run_evaluation_suite(dry_run=True, sync_langfuse=True)


async def test_real_workflow_fails_wrong_ground_truth(tmp_path: Path) -> None:
    case = load_dataset(DEFAULT_DATASET_PATH)[0]
    case["expected"]["pathway"] = (
        "Mainland_DET" if case["expected"]["pathway"] == "FreeZone" else "FreeZone"
    )
    path = tmp_path / "wrong_ground_truth.json"
    path.write_text(json.dumps([case]), encoding="utf-8")
    summary = await run_evaluation_suite(dataset_path=path, dry_run=True)
    assert not summary["quality_gates_passed"]
    assert not summary["gate_checks"]["licensing_accuracy"]
    assert summary["metrics"]["avg_licensing_accuracy"] == 0
    assert summary["offline_external_attempts"] == 0


@pytest.mark.parametrize(("passed", "exit_code"), [(True, 0), (False, 1)])
def test_cli_gate_exit(monkeypatch: pytest.MonkeyPatch, passed: bool, exit_code: int) -> None:
    import evals.run_langfuse_evals as runner

    async def fake_suite(**kwargs: object) -> dict[str, object]:
        return {
            "dataset_size": 1,
            "execution_mode": "synthetic",
            "quality_gate_scope": "fixture",
            "live_model_quality_verified": False,
            "langfuse_delivery_verified": False,
            "cost_measurement": "simulated_zero",
            "metrics": {},
            "gate_checks": {"synthetic": passed},
            "quality_gates_passed": passed,
        }

    monkeypatch.setattr(runner, "run_evaluation_suite", fake_suite)
    monkeypatch.setattr("sys.argv", ["eval", "--dry-run"])
    assert main() == exit_code


def test_cli_invalid_dataset_exit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["eval", "--dry-run", "--dataset", str(path)])
    assert main() == 2


def test_installed_sdk_interfaces() -> None:
    from langfuse import Langfuse, propagate_attributes
    from langfuse.langchain import CallbackHandler

    inspect.signature(Langfuse).bind(
        public_key="synthetic-public",
        secret_key="synthetic-secret",
        tracing_enabled=False,
        mask=lambda **kwargs: None,
    )
    inspect.signature(propagate_attributes).bind(
        user_id="tenant", session_id="session", metadata={}
    )
    inspect.signature(CallbackHandler).bind(public_key="synthetic-public")
    inspect.signature(Langfuse.create_score).bind(
        object(), trace_id="a" * 32, name="test", value=1.0
    )
