"""Execution controls: step budgets, delegation depth, timeouts, retries, breakers, idempotency."""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field

from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    BizNavigatorError,
    GuardrailBlockedError,
    ValidationError,
)


class StepBudgetExceededError(BizNavigatorError):
    """Raised when workflow execution exceeds maximum permitted agent steps."""

    status_code = 429
    code = "STEP_BUDGET_EXCEEDED"


class DelegationDepthExceededError(BizNavigatorError):
    """Raised when nested subagent delegation exceeds configured maximum depth."""

    status_code = 400
    code = "DELEGATION_DEPTH_EXCEEDED"


class ToolTimeoutError(BizNavigatorError):
    """Raised when an external service or tool call exceeds its timeout bound."""

    status_code = 504
    code = "TOOL_TIMEOUT"


class CircuitBreakerOpenError(BizNavigatorError):
    """Raised when an external service circuit breaker is open due to repeated failures."""

    status_code = 503
    code = "CIRCUIT_BREAKER_OPEN"


class AgentErrorEnvelope(BaseModel):
    """Typed, chain-of-thought-free error structure streamed to callers."""

    code: str
    message: str
    agent_name: str
    phase: str
    recoverable: bool = False
    step_count: int = 0
    trace_id: str | None = None


class ExecutionControlConfig(BaseModel):
    """Bounded operational guardrails applied across root orchestrator and subagents."""

    max_execution_steps: int = Field(default=35, ge=5, le=200)
    max_delegation_depth: int = Field(default=2, ge=1, le=5)
    tool_timeout_seconds: float = Field(default=20.0, gt=0.0, le=120.0)
    max_retries: int = Field(default=2, ge=0, le=5)
    retry_backoff_seconds: float = Field(default=0.15, ge=0.0, le=5.0)
    circuit_failure_threshold: int = Field(default=3, ge=1, le=20)
    circuit_reset_seconds: float = Field(default=60.0, gt=0.0, le=600.0)
    max_audit_revisions: int = Field(default=1, ge=0, le=3)


class CircuitBreaker:
    """Async-safe circuit breaker isolating unreliable external UAE/search/banking APIs."""

    def __init__(
        self,
        *,
        name: str,
        failure_threshold: int = 3,
        reset_timeout_seconds: float = 60.0,
    ) -> None:
        self.name = name
        self._failure_threshold = failure_threshold
        self._reset_timeout = reset_timeout_seconds
        self._failures = 0
        self._opened_at: float | None = None

    @property
    def state(self) -> str:
        """Return current circuit breaker state ('closed', 'open', or 'half_open')."""
        if self._opened_at is None:
            return "closed"
        if (time.monotonic() - self._opened_at) >= self._reset_timeout:
            return "half_open"
        return "open"

    def ensure_closed(self) -> None:
        """Fail fast with typed error if circuit breaker is open."""
        if self.state == "open":
            raise CircuitBreakerOpenError(
                f"Circuit breaker '{self.name}' is OPEN after {self._failures} consecutive failures."
            )

    def record_success(self) -> None:
        """Reset failure counters on healthy external response."""
        self._failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        """Increment failure counter and trip breaker once threshold is reached."""
        self._failures += 1
        if self._failures >= self._failure_threshold:
            self._opened_at = time.monotonic()


@dataclass
class IdempotencyRegistry:
    """Deterministic key-deduplication store preventing duplicate external writes/submissions."""

    _results: dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def build_key(*, tenant_id: str, workflow_id: str, action: str, payload: Any) -> str:
        """Build a tenant-scoped SHA-256 idempotency key for an external action."""
        serialized = json.dumps(payload, sort_keys=True, default=str)
        digest = hashlib.sha256(
            f"{tenant_id}:{workflow_id}:{action}:{serialized}".encode()
        ).hexdigest()
        return f"idem_{digest[:32]}"

    async def execute_once[T](
        self,
        *,
        key: str,
        fn: Callable[[], Awaitable[T]],
    ) -> T:
        """Execute `fn` only once for `key`, returning cached result on retries/replays."""
        if key in self._results:
            cached: T = self._results[key]
            return cached
        result = await fn()
        self._results[key] = result
        return result


class ExecutionBudgetTracker:
    """Tracks workflow execution steps and subagent delegation depth."""

    def __init__(self, config: ExecutionControlConfig) -> None:
        self.config = config
        self.steps_taken = 0
        self._depth = 0

    def increment_step(self, label: str = "") -> int:
        """Advance step counter or raise `StepBudgetExceededError` if exhausted."""
        if self.steps_taken >= self.config.max_execution_steps:
            raise StepBudgetExceededError(
                f"Workflow exceeded max_execution_steps ({self.config.max_execution_steps}) "
                f"at '{label}'."
            )
        self.steps_taken += 1
        return self.steps_taken

    def enter_delegation(self, agent_name: str) -> None:
        """Verify subagent delegation depth does not exceed configured limit."""
        next_depth = self._depth + 1
        if next_depth > self.config.max_delegation_depth:
            raise DelegationDepthExceededError(
                f"Delegation to '{agent_name}' exceeds max_delegation_depth "
                f"({self.config.max_delegation_depth})."
            )
        self._depth = next_depth

    def exit_delegation(self) -> None:
        """Decrement delegation depth cleanly when returning from a subagent."""
        self._depth = max(0, self._depth - 1)


async def execute_with_controls[T](
    operation: Callable[[], Awaitable[T]],
    *,
    timeout_seconds: float,
    max_retries: int = 2,
    backoff_seconds: float = 0.15,
    circuit_breaker: CircuitBreaker | None = None,
    operation_name: str = "tool_call",
) -> T:
    """Execute an async tool/agent operation with circuit breaker, timeout, and retries."""
    if circuit_breaker is not None:
        circuit_breaker.ensure_closed()

    attempt = 0
    last_error: Exception | None = None

    while attempt <= max_retries:
        try:
            result = await asyncio.wait_for(operation(), timeout=timeout_seconds)
            if circuit_breaker is not None:
                circuit_breaker.record_success()
            return result
        except (
            AuthenticationError,
            AuthorizationError,
            ValidationError,
            GuardrailBlockedError,
            CircuitBreakerOpenError,
            StepBudgetExceededError,
            DelegationDepthExceededError,
        ):
            # Non-retryable domain/security errors surface immediately
            raise
        except TimeoutError as exc:
            if circuit_breaker is not None:
                circuit_breaker.record_failure()
            last_error = ToolTimeoutError(
                f"Operation '{operation_name}' timed out after {timeout_seconds}s."
            )
            last_error.__cause__ = exc
        except Exception as exc:
            if circuit_breaker is not None:
                circuit_breaker.record_failure()
            last_error = exc

        if attempt >= max_retries:
            break
        await asyncio.sleep(backoff_seconds * (2**attempt))
        attempt += 1

    assert last_error is not None
    raise last_error
