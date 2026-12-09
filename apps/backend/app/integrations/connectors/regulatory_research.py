"""Regulatory Research Provider Connector (Tavily Official-Domain Restricted Search)."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.core.config import Settings
from app.integrations.framework import (
    BaseExternalConnector,
    ClassifiedIntegrationError,
    ConnectorResilienceConfig,
    IntegrationErrorCategory,
)
from app.integrations.metadata import ProviderAvailabilityRecord
from app.integrations.secrets import SecretsManagerPort


class RegulatorySearchRequest(BaseModel):
    """Outbound search payload strictly scoped to approved UAE official domains."""

    query: str = Field(..., min_length=3, max_length=1000)
    include_domains: list[str] = Field(
        default_factory=lambda: [
            "dubaidet.gov.ae",
            "investindubai.gov.ae",
            "dmcc.ae",
            "difc.ae",
            "dic.ae",
            "tax.gov.ae",
            "u.ae",
        ]
    )
    max_results: int = Field(default=5, ge=1, le=20)
    search_depth: str = Field(default="advanced")


class RegulatorySearchResultItem(BaseModel):
    """Verified search hit from external regulatory search provider."""

    title: str
    url: str
    content: str
    score: float = 0.0


class RegulatorySearchResponse(BaseModel):
    """Normalized regulatory search response."""

    provider_key: str = "regulatory_research"
    mode: str
    query: str
    results: list[RegulatorySearchResultItem] = Field(default_factory=list)


class RegulatoryResearchConnector(
    BaseExternalConnector[RegulatorySearchRequest, RegulatorySearchResponse]
):
    """Connector wrapping Tavily domain-restricted regulatory research API."""

    provider_key = "regulatory_research"
    provider_name = "Regulatory Research Provider (Tavily Official Search)"
    request_model = RegulatorySearchRequest
    response_model = RegulatorySearchResponse

    def __init__(
        self,
        *,
        settings: Settings,
        secrets: SecretsManagerPort,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(
            secrets=secrets,
            environment=settings.INTEGRATION_ENVIRONMENT,
            config=ConnectorResilienceConfig(
                timeout_seconds=settings.REGULATORY_FETCH_TIMEOUT_SECONDS,
                max_retries=3,
                requests_per_minute=settings.INTEGRATION_RATE_LIMIT_PER_MIN,
            ),
        )
        self._settings = settings
        self._transport = transport

    def availability_metadata(self) -> ProviderAvailabilityRecord:
        has_key = self._secrets.has_secret("TAVILY_API_KEY", environment=self.environment)
        return ProviderAvailabilityRecord(
            provider_key=self.provider_key,
            provider_name=self.provider_name,
            category="regulatory_research",
            environment=self.environment,
            integration_status="configured" if has_key else "connected_sandbox",
            api_availability="public_api_available" if has_key else "sandbox_api_only",
            api_documentation_url="https://docs.tavily.com/documentation/api-reference/endpoint/search",
            authentication_type="api_key",
            sandbox_availability=True,
            production_availability=has_key,
            supported_operations=["official_domain_search", "page_extract"],
            last_successful_test=self.last_successful_test,
            known_limitations=[
                "Strict include_domains allowlist ensures authoritative claims come only from official UAE portals.",
                "Falls back to curated local sandbox search when TAVILY_API_KEY is unset.",
            ],
            circuit_state=self._breaker.state,
            last_error_classification=self.last_error_classification,
        )

    async def build_auth_headers(self) -> dict[str, str]:
        return {"Content-Type": "application/json"}

    async def _dispatch(
        self,
        request: RegulatorySearchRequest,
        *,
        headers: dict[str, str],
        idempotency_key: str,
    ) -> dict[str, Any] | RegulatorySearchResponse:
        _ = idempotency_key
        api_key = self._secrets.get_secret("TAVILY_API_KEY", environment=self.environment)
        if not api_key or not api_key.get_secret_value():
            if self.environment == "production" and not self._settings.is_testing:
                raise ClassifiedIntegrationError(
                    "TAVILY_API_KEY is missing in production environment",
                    category=IntegrationErrorCategory.AUTHENTICATION,
                    provider_key=self.provider_key,
                    status_code=401,
                )
            return RegulatorySearchResponse(
                mode="sandbox_curated_fallback",
                query=request.query,
                results=[
                    RegulatorySearchResultItem(
                        title="Official UAE Portal Directory Curated Result",
                        url=f"https://www.{request.include_domains[0]}"
                        if request.include_domains
                        else "https://u.ae/",
                        content=f"Sandbox curated official verification entry for: {request.query}",
                        score=0.92,
                    )
                ],
            )

        body = {
            "api_key": api_key.get_secret_value(),
            "query": request.query,
            "include_domains": request.include_domains,
            "max_results": request.max_results,
            "search_depth": request.search_depth,
        }
        async with httpx.AsyncClient(
            timeout=self.config.timeout_seconds, transport=self._transport
        ) as client:
            resp = await client.post("https://api.tavily.com/search", json=body, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            items = [
                RegulatorySearchResultItem(
                    title=str(item.get("title", "")),
                    url=str(item.get("url", "")),
                    content=str(item.get("content", "")),
                    score=float(item.get("score", 0.0)),
                )
                for item in data.get("results", [])
            ]
            return RegulatorySearchResponse(mode="live_api", query=request.query, results=items)

    async def _probe_health(self) -> tuple[bool, str]:
        has_key = self._secrets.has_secret("TAVILY_API_KEY", environment=self.environment)
        if has_key:
            return True, "Tavily API key present and domain-restricted search policy active"
        return True, "Curated regulatory sandbox mode active (TAVILY_API_KEY not configured)"
