"""Resilient async HTTP client base with timeout, idempotency, and retry support."""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

import httpx

from app.core.exceptions import ExternalServiceError


class ResilientHttpClient:
    """Shared async HTTP transport foundation for Tavily, Banking, and webhook clients."""

    def __init__(
        self,
        *,
        base_url: str,
        timeout_seconds: float = 10.0,
        max_retries: int = 3,
        backoff_base_seconds: float = 0.2,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.backoff_base_seconds = backoff_base_seconds
        self._transport = transport

    def build_client(self) -> httpx.AsyncClient:
        """Instantiate configured async HTTP client."""
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout_seconds,
            transport=self._transport,
        )

    async def request_json(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Execute an HTTP request with retry/backoff and optional idempotency key."""
        req_headers = dict(headers or {})
        if method.upper() in {"POST", "PUT", "PATCH"} and idempotency_key is None:
            idempotency_key = str(uuid.uuid4())
        if idempotency_key is not None:
            req_headers["Idempotency-Key"] = idempotency_key

        async with self.build_client() as client:
            for attempt in range(self.max_retries):
                try:
                    response = await client.request(
                        method=method,
                        url=path,
                        headers=req_headers,
                        json=json_body,
                    )
                    if response.status_code < 500:
                        response.raise_for_status()
                        parsed = response.json()
                        return parsed if isinstance(parsed, dict) else {"data": parsed}
                    raise httpx.HTTPStatusError(
                        f"Server error {response.status_code}",
                        request=response.request,
                        response=response,
                    )
                except (httpx.RequestError, httpx.HTTPStatusError) as exc:
                    if attempt == self.max_retries - 1:
                        raise ExternalServiceError(
                            f"External request {method} {path} failed: {exc}"
                        ) from exc
                    await asyncio.sleep(self.backoff_base_seconds * (2**attempt))

        raise ExternalServiceError(f"Exhausted retries for {method} {path}")
