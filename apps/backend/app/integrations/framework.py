"""Common External Integration Interface: Auth, Validation, Retries, Rate Limit, Breaker."""

from __future__ import annotations

import asyncio
import time
import uuid
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.agents.controls import CircuitBreaker, CircuitBreakerOpenError
from app.core.exceptions import BizNavigatorError
from app.core.logging import get_logger
from app.integrations.metadata import (
    IntegrationHealthSnapshot,
    ManualPortalWorkflowGuide,
    ProviderAvailabilityRecord,
)
from app.integrations.secrets import SecretsManagerPort

logger = get_logger("app.integrations.framework")


class IntegrationErrorCategory(StrEnum):
    """Deterministic classification of external provider & transport failures."""

    AUTHENTICATION = "authentication_error"
    AUTHORIZATION = "authorization_error"
    RATE_LIMITED = "rate_limited"
    TIMEOUT = "timeout"
    TRANSIENT_NETWORK = "transient_network"
    SERVER_ERROR = "server_error"
    VALIDATION_ERROR = "validation_error"
    CIRCUIT_OPEN = "circuit_open"
    API_UNAVAILABLE = "api_unavailable"
    SIGNATURE_INVALID = "signature_invalid"
    UNKNOWN = "unknown"


TRANSIENT_CATEGORIES: frozenset[IntegrationErrorCategory] = frozenset(
    {
        IntegrationErrorCategory.RATE_LIMITED,
        IntegrationErrorCategory.TIMEOUT,
        IntegrationErrorCategory.TRANSIENT_NETWORK,
        IntegrationErrorCategory.SERVER_ERROR,
    }
)


class ClassifiedIntegrationError(BizNavigatorError):
    """Structured error carrying classified failure type and transient retry eligibility."""

    def __init__(
        self,
        message: str,
        *,
        category: IntegrationErrorCategory,
        provider_key: str,
        status_code: int = 502,
        retryable: bool = False,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message,
            error_code=f"INTEGRATION_{category.value.upper()}",
            status_code=status_code,
            details={"provider_key": provider_key, "category": category.value, **(details or {})},
        )
        self.category = category
        self.provider_key = provider_key
        self.retryable = retryable


def classify_integration_error(exc: Exception, *, provider_key: str) -> ClassifiedIntegrationError:
    """Classify arbitrary HTTP, timeout, circuit-breaker, or Pydantic exceptions cleanly."""
    if isinstance(exc, ClassifiedIntegrationError):
        return exc
    if isinstance(exc, CircuitBreakerOpenError):
        return ClassifiedIntegrationError(
            str(exc),
            category=IntegrationErrorCategory.CIRCUIT_OPEN,
            provider_key=provider_key,
            status_code=503,
            retryable=False,
        )
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError, httpx.TimeoutException)):
        return ClassifiedIntegrationError(
            f"{provider_key} timed out: {exc}",
            category=IntegrationErrorCategory.TIMEOUT,
            provider_key=provider_key,
            status_code=504,
            retryable=True,
        )
    if isinstance(exc, (httpx.ConnectError, httpx.NetworkError, httpx.RemoteProtocolError)):
        return ClassifiedIntegrationError(
            f"{provider_key} transient network error: {exc}",
            category=IntegrationErrorCategory.TRANSIENT_NETWORK,
            provider_key=provider_key,
            status_code=502,
            retryable=True,
        )
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        if code == 401:
            cat = IntegrationErrorCategory.AUTHENTICATION
            retryable = False
        elif code == 403:
            cat = IntegrationErrorCategory.AUTHORIZATION
            retryable = False
        elif code == 429:
            cat = IntegrationErrorCategory.RATE_LIMITED
            retryable = True
        elif code == 400 or code == 422:
            cat = IntegrationErrorCategory.VALIDATION_ERROR
            retryable = False
        elif code >= 500:
            cat = IntegrationErrorCategory.SERVER_ERROR
            retryable = True
        else:
            cat = IntegrationErrorCategory.UNKNOWN
            retryable = False
        return ClassifiedIntegrationError(
            f"{provider_key} HTTP {code}: {exc}",
            category=cat,
            provider_key=provider_key,
            status_code=code if 400 <= code < 600 else 502,
            retryable=retryable,
        )
    return ClassifiedIntegrationError(
        f"{provider_key} error: {exc}",
        category=IntegrationErrorCategory.UNKNOWN,
        provider_key=provider_key,
        status_code=502,
        retryable=False,
    )


def validate_uuid4_idempotency_key(candidate: str | None) -> str:
    """Validate an incoming UUIDv4 idempotency key or generate a fresh compliant UUIDv4."""
    if candidate is None or not candidate.strip():
        return str(uuid.uuid4())
    parsed = uuid.UUID(candidate.strip(), version=4)
    return str(parsed)


class TokenBucketRateLimiter:
    """Async-safe per-provider token-bucket rate limiter."""

    def __init__(self, *, requests_per_minute: int = 60, burst: int | None = None) -> None:
        self._capacity = float(burst or max(1, requests_per_minute))
        self._rate_per_second = float(requests_per_minute) / 60.0
        self._tokens = self._capacity
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Consume one request token or raise RATE_LIMITED when burst capacity is exhausted."""
        async with self._lock:
            now = time.monotonic()
            elapsed = max(0.0, now - self._last_refill)
            self._tokens = min(self._capacity, self._tokens + elapsed * self._rate_per_second)
            self._last_refill = now
            if self._tokens < 1.0:
                raise ClassifiedIntegrationError(
                    "Client-side rate limit exceeded for external provider",
                    category=IntegrationErrorCategory.RATE_LIMITED,
                    provider_key="rate_limiter",
                    status_code=429,
                    retryable=True,
                )
            self._tokens -= 1.0


class ConnectorResilienceConfig(BaseModel):
    """Per-connector timeout, retry/backoff, rate-limit, and breaker bounds."""

    timeout_seconds: float = Field(default=15.0, gt=0.0, le=120.0)
    max_retries: int = Field(default=3, ge=0, le=5)
    backoff_base_seconds: float = Field(default=0.1, ge=0.0, le=5.0)
    backoff_max_seconds: float = Field(default=4.0, ge=0.0, le=30.0)
    requests_per_minute: int = Field(default=60, ge=1, le=6000)
    circuit_failure_threshold: int = Field(default=3, ge=1, le=20)
    circuit_reset_seconds: float = Field(default=30.0, gt=0.0, le=600.0)


class BaseExternalConnector[ReqT: BaseModel, RespT: BaseModel](ABC):
    """Abstract base implementing the 10 mandatory Phase 14 integration cross-cutting concerns."""

    provider_key: str
    provider_name: str
    request_model: type[ReqT]
    response_model: type[RespT]

    def __init__(
        self,
        *,
        secrets: SecretsManagerPort,
        environment: str = "sandbox",
        config: ConnectorResilienceConfig | None = None,
    ) -> None:
        self._secrets = secrets
        self.environment = environment
        self.config = config or ConnectorResilienceConfig()
        self._rate_limiter = TokenBucketRateLimiter(
            requests_per_minute=self.config.requests_per_minute
        )
        self._breaker = CircuitBreaker(
            name=self.provider_key,
            failure_threshold=self.config.circuit_failure_threshold,
            reset_timeout_seconds=self.config.circuit_reset_seconds,
        )
        self._idempotency_cache: dict[str, RespT] = {}
        self.last_successful_test: datetime | None = None
        self.last_error_classification: str | None = None

    @abstractmethod
    def availability_metadata(self) -> ProviderAvailabilityRecord:
        """Declare honest integration status, API docs, auth type, and limitations."""

    def manual_workflow_guide(
        self, request: ReqT | None = None
    ) -> ManualPortalWorkflowGuide | None:
        """Return official portal handoff instructions when no authorized API exists."""
        _ = request
        return None

    async def build_auth_headers(self) -> dict[str, str]:
        """Inject provider credentials cleanly from SecretsManager without exposing secrets."""
        return {}

    def validate_request(self, payload: dict[str, Any] | ReqT) -> ReqT:
        """Validate outbound payload strictly with connector Pydantic schema."""
        if isinstance(payload, self.request_model):
            return payload
        return self.request_model.model_validate(payload)

    def validate_response(self, raw_payload: dict[str, Any] | RespT) -> RespT:
        """Validate provider response strictly with connector Pydantic schema."""
        if isinstance(raw_payload, self.response_model):
            return raw_payload
        return self.response_model.model_validate(raw_payload)

    @abstractmethod
    async def _dispatch(
        self,
        request: ReqT,
        *,
        headers: dict[str, str],
        idempotency_key: str,
    ) -> dict[str, Any] | RespT:
        """Connector-specific transport or manual-workflow execution."""

    @abstractmethod
    async def _probe_health(self) -> tuple[bool, str]:
        """Connector-specific lightweight connectivity or readiness probe."""

    async def execute(
        self,
        payload: dict[str, Any] | ReqT,
        *,
        idempotency_key: str | None = None,
    ) -> RespT:
        """Execute validated request with auth, idempotency, rate limit, retries, timeout & breaker."""
        idem_key = validate_uuid4_idempotency_key(idempotency_key)
        if idem_key in self._idempotency_cache:
            logger.info(
                "integration_idempotency_hit",
                provider_key=self.provider_key,
                environment=self.environment,
                idempotency_key=idem_key,
            )
            return self._idempotency_cache[idem_key]

        try:
            validated_req = self.validate_request(payload)
        except Exception as exc:
            raise ClassifiedIntegrationError(
                f"Invalid outbound payload for {self.provider_key}: {exc}",
                category=IntegrationErrorCategory.VALIDATION_ERROR,
                provider_key=self.provider_key,
                status_code=422,
                retryable=False,
            ) from exc

        try:
            self._breaker.ensure_closed()
        except CircuitBreakerOpenError as exc:
            classified_open = classify_integration_error(exc, provider_key=self.provider_key)
            self.last_error_classification = classified_open.category.value
            raise classified_open from exc

        await self._rate_limiter.acquire()
        auth_headers = await self.build_auth_headers()
        req_headers = {**auth_headers, "Idempotency-Key": idem_key}

        last_err: ClassifiedIntegrationError | None = None
        for attempt in range(self.config.max_retries + 1):
            try:
                raw = await asyncio.wait_for(
                    self._dispatch(
                        validated_req,
                        headers=req_headers,
                        idempotency_key=idem_key,
                    ),
                    timeout=self.config.timeout_seconds,
                )
                result: RespT = self.validate_response(raw)
                self._breaker.record_success()
                self._idempotency_cache[idem_key] = result
                self.last_error_classification = None
                logger.info(
                    "integration_execute_succeeded",
                    provider_key=self.provider_key,
                    environment=self.environment,
                    idempotency_key=idem_key,
                    attempt=attempt + 1,
                )
                return result
            except Exception as exc:
                classified = classify_integration_error(exc, provider_key=self.provider_key)
                self.last_error_classification = classified.category.value
                last_err = classified
                logger.warning(
                    "integration_execute_attempt_failed",
                    provider_key=self.provider_key,
                    environment=self.environment,
                    category=classified.category.value,
                    retryable=classified.retryable,
                    attempt=attempt + 1,
                    circuit_state=self._breaker.state,
                )
                if not classified.retryable or attempt >= self.config.max_retries:
                    self._breaker.record_failure()
                    raise classified from exc
                delay = min(
                    self.config.backoff_max_seconds,
                    self.config.backoff_base_seconds * (2**attempt),
                )
                if delay > 0:
                    await asyncio.sleep(delay)

        assert last_err is not None
        raise last_err

    async def check_health(self) -> IntegrationHealthSnapshot:
        """Execute safe health check, recording latency and updating last_successful_test."""
        started = time.monotonic()
        now = datetime.now(UTC)
        try:
            healthy, details = await asyncio.wait_for(
                self._probe_health(),
                timeout=self.config.timeout_seconds,
            )
            latency_ms = int((time.monotonic() - started) * 1000)
            if healthy:
                self.last_successful_test = now
                self.last_error_classification = None
            return IntegrationHealthSnapshot(
                provider_key=self.provider_key,
                environment=self.environment,
                healthy=healthy,
                latency_ms=latency_ms,
                circuit_state=self._breaker.state,
                error_category=None if healthy else self.last_error_classification,
                details=details,
                checked_at=now,
            )
        except Exception as exc:
            classified = classify_integration_error(exc, provider_key=self.provider_key)
            self.last_error_classification = classified.category.value
            return IntegrationHealthSnapshot(
                provider_key=self.provider_key,
                environment=self.environment,
                healthy=False,
                latency_ms=int((time.monotonic() - started) * 1000),
                circuit_state=self._breaker.state,
                error_category=classified.category.value,
                details=classified.message,
                checked_at=now,
            )


async def run_with_retry_budget(
    fn: Callable[[], Awaitable[Any]],
    *,
    max_retries: int = 5,
    backoff_base_seconds: float = 0.05,
) -> Any:
    """Reusable helper enforcing bounded exponential backoff over transient errors."""
    for attempt in range(max_retries + 1):
        try:
            return await fn()
        except Exception as exc:
            classified = classify_integration_error(exc, provider_key="helper")
            if not classified.retryable or attempt >= max_retries:
                raise classified from exc
            await asyncio.sleep(backoff_base_seconds * (2**attempt))
    raise ClassifiedIntegrationError(
        "Retry budget exhausted",
        category=IntegrationErrorCategory.UNKNOWN,
        provider_key="helper",
    )
