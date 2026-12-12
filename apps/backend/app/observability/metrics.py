"""In-process AI performance, cost, latency, error, guardrail, and HITL KPI collector."""

from __future__ import annotations

import threading
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any


@dataclass
class PerformanceMetricsCollector:
    """Thread-safe collector tracking agent latency, tokens, cost, retries, and HITL waits."""

    _lock: threading.Lock = field(default_factory=threading.Lock)
    workflow_started_count: int = 0
    workflow_completed_count: int = 0
    workflow_failed_count: int = 0
    retry_count: int = 0
    guardrail_violation_count: int = 0
    pii_redaction_count: int = 0
    llm_tokens_input: int = 0
    llm_tokens_output: int = 0
    llm_cost_usd_total: float = 0.0
    agent_durations_ms: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))
    tool_durations_ms: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))
    llm_latencies_ms: list[float] = field(default_factory=list)
    hitl_wait_seconds: list[float] = field(default_factory=list)
    package_latencies_seconds: list[float] = field(default_factory=list)

    def record_agent_duration(self, agent_name: str, duration_ms: float) -> None:
        """Record execution duration in milliseconds for orchestrator or subagent."""
        with self._lock:
            self.agent_durations_ms[agent_name].append(round(duration_ms, 2))

    def record_tool_duration(self, tool_name: str, duration_ms: float) -> None:
        """Record external/internal tool latency in milliseconds."""
        with self._lock:
            self.tool_durations_ms[tool_name].append(round(duration_ms, 2))

    def record_llm_usage(
        self,
        *,
        latency_ms: float,
        input_tokens: int = 0,
        output_tokens: int = 0,
        estimated_cost_usd: float = 0.0,
    ) -> None:
        """Record LLM latency, token volume, and estimated USD cost."""
        with self._lock:
            self.llm_latencies_ms.append(round(latency_ms, 2))
            self.llm_tokens_input += max(0, input_tokens)
            self.llm_tokens_output += max(0, output_tokens)
            self.llm_cost_usd_total += max(0.0, estimated_cost_usd)

    def record_workflow_outcome(
        self,
        *,
        completed: bool,
        failed: bool = False,
        duration_seconds: float | None = None,
    ) -> None:
        """Update workflow completion vs failure counters and package latency distribution."""
        with self._lock:
            if completed:
                self.workflow_completed_count += 1
            if failed:
                self.workflow_failed_count += 1
            if duration_seconds is not None and duration_seconds >= 0.0:
                self.package_latencies_seconds.append(round(duration_seconds, 3))

    def record_workflow_start(self) -> None:
        """Increment started workflow count."""
        with self._lock:
            self.workflow_started_count += 1

    def record_retry(self, count: int = 1) -> None:
        """Increment tool/agent retry counter."""
        with self._lock:
            self.retry_count += max(0, count)

    def record_hitl_wait(self, wait_seconds: float) -> None:
        """Record elapsed time waiting for human HITL gate approval."""
        with self._lock:
            self.hitl_wait_seconds.append(round(max(0.0, wait_seconds), 3))

    def record_guardrail_event(
        self, *, violation: bool = False, pii_redacted: bool = False
    ) -> None:
        """Increment guardrail policy violation and PII redaction telemetry counters."""
        with self._lock:
            if violation:
                self.guardrail_violation_count += 1
            if pii_redacted:
                self.pii_redaction_count += 1

    def snapshot(self) -> dict[str, Any]:
        """Compute aggregate KPI summary without any PII."""
        with self._lock:
            total_finished = self.workflow_completed_count + self.workflow_failed_count
            completion_rate = (
                round(self.workflow_completed_count / total_finished, 4)
                if total_finished > 0
                else 1.0
            )
            error_rate = (
                round(self.workflow_failed_count / total_finished, 4) if total_finished > 0 else 0.0
            )
            sorted_lat = sorted(self.package_latencies_seconds)
            p95_sec = sorted_lat[int(0.95 * (len(sorted_lat) - 1))] if sorted_lat else 0.0
            avg_agent_ms = {
                k: round(sum(v) / len(v), 2) for k, v in self.agent_durations_ms.items() if v
            }
            avg_tool_ms = {
                k: round(sum(v) / len(v), 2) for k, v in self.tool_durations_ms.items() if v
            }
            avg_hitl_sec = (
                round(sum(self.hitl_wait_seconds) / len(self.hitl_wait_seconds), 3)
                if self.hitl_wait_seconds
                else 0.0
            )
            return {
                "workflow_started_count": self.workflow_started_count,
                "workflow_completed_count": self.workflow_completed_count,
                "workflow_failed_count": self.workflow_failed_count,
                "workflow_completion_rate": completion_rate,
                "error_rate": error_rate,
                "retry_count": self.retry_count,
                "guardrail_violation_count": self.guardrail_violation_count,
                "pii_redaction_count": self.pii_redaction_count,
                "llm_tokens_input": self.llm_tokens_input,
                "llm_tokens_output": self.llm_tokens_output,
                "llm_cost_usd_total": round(self.llm_cost_usd_total, 4),
                "package_latency_p95_seconds": p95_sec,
                "avg_hitl_wait_seconds": avg_hitl_sec,
                "avg_agent_duration_ms": avg_agent_ms,
                "avg_tool_duration_ms": avg_tool_ms,
            }
