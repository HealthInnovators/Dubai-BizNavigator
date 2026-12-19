"""Redis-backed fixed-window HTTP rate limiting middleware."""

from __future__ import annotations

import math
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import redis.asyncio as aioredis
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError

from app.core.config import Settings
from app.core.logging import get_logger
from app.schemas.common import ErrorDetail, ErrorEnvelope

logger = get_logger("biznavigator.core.rate_limit")

_WINDOW_SECONDS = 60


@dataclass(frozen=True)
class RateLimitDecision:
    """Outcome of a single rate-limit quota check."""

    allowed: bool
    limit: int
    remaining: int
    retry_after: int
    reset_epoch: int


class RedisRateLimiter:
    """Per-client fixed-window rate limiter backed by Redis."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._redis: Any = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
        )

    def _classify_request(self, request: Request) -> tuple[str, int] | None:
        prefix = self._settings.API_V1_PREFIX.rstrip("/")
        path = request.url.path
        if path in {
            "/health",
            "/metrics",
            f"{prefix}/health",
            f"{prefix}/health/ready",
        }:
            return None

        base_limit = self._settings.RATE_LIMIT_REQUESTS_PER_MINUTE
        if path == f"{prefix}/auth" or path.startswith(f"{prefix}/auth/"):
            return "auth", max(1, base_limit // 3)
        if request.method.upper() == "POST" and path in {
            f"{prefix}/workflows/jobs",
            f"{prefix}/workflows/demo",
        }:
            return "workflow_create", max(1, base_limit // 6)
        return "default", base_limit

    async def check(self, request: Request) -> RateLimitDecision | None:
        """Increment counter for request tier; returns None when route is exempt or Redis is down."""
        classified = self._classify_request(request)
        if classified is None or self._redis is None:
            return None

        tier, limit = classified
        client_host = request.client.host if request.client and request.client.host else "unknown"
        now = time.time()
        window_id = int(now // _WINDOW_SECONDS)
        reset_epoch = (window_id + 1) * _WINDOW_SECONDS
        retry_after = max(1, int(math.ceil(reset_epoch - now)))
        key = f"dbn:ratelimit:{tier}:{client_host}:{window_id}"

        try:
            count = int(await self._redis.incr(key))
            if count == 1:
                await self._redis.expire(key, _WINDOW_SECONDS)
        except (RedisError, OSError) as exc:
            logger.warning(
                "rate_limit_redis_unavailable",
                tier=tier,
                error=type(exc).__name__,
            )
            return None

        remaining = max(0, limit - count)
        return RateLimitDecision(
            allowed=count <= limit,
            limit=limit,
            remaining=remaining,
            retry_after=retry_after,
            reset_epoch=reset_epoch,
        )

    async def close(self) -> None:
        """Close the underlying Redis connection pool cleanly."""
        if self._redis is not None and hasattr(self._redis, "aclose"):
            await self._redis.aclose()


async def rate_limit_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Enforce RATE_LIMIT_REQUESTS_PER_MINUTE per tier via RedisRateLimiter."""
    limiter: RedisRateLimiter | None = getattr(request.app.state, "rate_limiter", None)
    if limiter is None:
        return await call_next(request)

    decision = await limiter.check(request)
    if decision is None:
        return await call_next(request)

    if not decision.allowed:
        trace_id = getattr(request.state, "trace_id", None)
        envelope = ErrorEnvelope(
            error=ErrorDetail(
                code="RATE_LIMITED",
                message="Rate limit exceeded. Try again shortly.",
                trace_id=trace_id,
                details={"retry_after_seconds": decision.retry_after},
            )
        )
        return JSONResponse(
            status_code=429,
            content=envelope.model_dump(mode="json"),
            headers={
                "Retry-After": str(decision.retry_after),
                "X-RateLimit-Limit": str(decision.limit),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(decision.reset_epoch),
            },
        )

    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(decision.limit)
    response.headers["X-RateLimit-Remaining"] = str(decision.remaining)
    response.headers["X-RateLimit-Reset"] = str(decision.reset_epoch)
    return response
