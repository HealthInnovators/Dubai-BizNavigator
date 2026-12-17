"""Authentication throttling: atomic Redis counters in deployment, bounded local dev state."""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any

from redis.asyncio import Redis

from app.core.config import Environment, Settings
from app.core.exceptions import BizNavigatorError, ExternalServiceError

_SCRIPT = (
    "local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],60) end; return n"
)


class AuthRateLimiter:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._redis: Any = None
        self._local: dict[str, tuple[float, int]] = {}

    async def check(self, peer: str) -> None:
        digest = hmac.new(
            self.settings.JWT_SECRET_KEY.get_secret_value().encode(), peer.encode(), hashlib.sha256
        ).hexdigest()
        key = "dbn:auth:" + digest
        if self.settings.ENVIRONMENT in {Environment.PRODUCTION, Environment.STAGING}:
            try:
                if self._redis is None:
                    self._redis = Redis.from_url(
                        self.settings.REDIS_URL,
                        socket_connect_timeout=2,
                        socket_timeout=2,
                        decode_responses=True,
                    )
                count = int(await self._redis.eval(_SCRIPT, 1, key))
            except Exception:
                raise ExternalServiceError(
                    "Authentication throttling is unavailable.", status_code=503
                ) from None
        else:
            now = time.monotonic()
            if len(self._local) >= 4096 and key not in self._local:
                self._local = {k: v for k, v in self._local.items() if v[0] > now}
                if len(self._local) >= 4096:
                    raise ExternalServiceError(
                        "Authentication throttling capacity reached.", status_code=503
                    )
            expires, count = self._local.get(key, (now + 60, 0))
            if expires <= now:
                expires, count = now + 60, 0
            count += 1
            self._local[key] = (expires, count)
        if count > self.settings.RATE_LIMIT_REQUESTS_PER_MINUTE:
            raise BizNavigatorError(
                "Authentication request limit exceeded.",
                status_code=429,
                error_code="AUTH_RATE_LIMITED",
            )

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.aclose()
            self._redis = None
