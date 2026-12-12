"""Corporate Banking Partner Connector enforcing SRD OAuth2, mTLS, HMAC-SHA256 & 5 retries."""

from __future__ import annotations

import hashlib
import hmac
import ssl
import time
from pathlib import Path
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


class BankingPartnerRequest(BaseModel):
    """Structured KYB readiness / application handoff envelope to partner banking API."""

    partner_code: str = Field(..., min_length=2, max_length=64)
    operation: str = Field(default="submit_kyb_package")
    workspace_id: str = Field(..., min_length=1)
    company_name: str = Field(..., min_length=1)
    hitl_approved: bool = Field(default=False)
    initiate_transaction: bool = Field(default=False)
    payload: dict[str, Any] = Field(default_factory=dict)


class BankingPartnerResponse(BaseModel):
    """Normalized partner banking API or sandbox response."""

    provider_key: str = "corporate_banking"
    partner_code: str
    mode: str
    partner_reference_id: str
    status: str
    idempotency_key: str
    mtls_enabled: bool
    oauth2_authenticated: bool
    transaction_execution_blocked: bool = True


def compute_hmac_sha256_signature(
    secret: str, raw_body: bytes, *, timestamp: str | None = None
) -> str:
    """Compute canonical `sha256=<hex>` webhook signature matching SRD banking requirements."""
    signed_payload = f"{timestamp}.".encode() + raw_body if timestamp is not None else raw_body
    digest = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_hmac_sha256_signature(
    *,
    secret: str,
    raw_body: bytes,
    signature_header: str | None,
    timestamp_header: str | None = None,
) -> bool:
    """Constant-time verification of incoming partner HMAC-SHA256 webhook signatures."""
    if not secret or not signature_header:
        return False
    provided = signature_header.strip()
    if provided.startswith("sha256="):
        provided_hex = provided
    else:
        provided_hex = f"sha256={provided}"

    expected = compute_hmac_sha256_signature(secret, raw_body, timestamp=timestamp_header)
    if hmac.compare_digest(expected, provided_hex):
        return True
    if timestamp_header is not None:
        # Also verify bare-body variant if partner signs body directly while sending X-Timestamp
        expected_bare = compute_hmac_sha256_signature(secret, raw_body, timestamp=None)
        return hmac.compare_digest(expected_bare, provided_hex)
    return False


class BankingPartnerOAuth2MTLSConnector(
    BaseExternalConnector[BankingPartnerRequest, BankingPartnerResponse]
):
    """Corporate banking connector implementing OAuth2, mTLS, HMAC-SHA256, UUIDv4, 5 retries & CB."""

    provider_key = "corporate_banking"
    provider_name = "Corporate Banking Partners (OAuth2 / mTLS)"
    request_model = BankingPartnerRequest
    response_model = BankingPartnerResponse

    def __init__(
        self,
        *,
        settings: Settings,
        secrets: SecretsManagerPort,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        # SRD requires maximum five retries with exponential backoff and circuit breaker
        super().__init__(
            secrets=secrets,
            environment=settings.INTEGRATION_ENVIRONMENT,
            config=ConnectorResilienceConfig(
                timeout_seconds=settings.INTEGRATION_TIMEOUT_SECONDS,
                max_retries=5,
                backoff_base_seconds=0.05,
                backoff_max_seconds=2.0,
                requests_per_minute=settings.INTEGRATION_RATE_LIMIT_PER_MIN,
                circuit_failure_threshold=5,
                circuit_reset_seconds=30.0,
            ),
        )
        self._settings = settings
        self._transport = transport
        self._cached_access_token: str | None = None
        self._token_expires_at: float = 0.0

    def availability_metadata(self) -> ProviderAvailabilityRecord:
        has_oauth = bool(self._settings.BANKING_CLIENT_ID) and self._secrets.has_secret(
            "BANKING_CLIENT_SECRET", environment=self.environment
        )
        mtls_ready = self.is_mtls_configured()
        sandbox_mode = self._settings.BANKING_SANDBOX_MODE
        return ProviderAvailabilityRecord(
            provider_key=self.provider_key,
            provider_name=self.provider_name,
            category="corporate_banking",
            environment=self.environment,
            integration_status=(
                "connected_sandbox"
                if sandbox_mode
                else ("configured" if has_oauth else "manual_workflow_only")
            ),
            api_availability="sandbox_api_only" if sandbox_mode else "partner_program_required",
            api_documentation_url="https://docs.wio.io/business-api-overview",
            authentication_type="oauth2_mtls" if mtls_ready else "oauth2_client_credentials",
            sandbox_availability=True,
            production_availability=bool(has_oauth and not sandbox_mode),
            supported_operations=[
                "retrieve_partner_kyb_requirements",
                "submit_approved_kyb_package",
                "check_application_status",
                "process_hmac_webhook_callback",
            ],
            last_successful_test=self.last_successful_test,
            known_limitations=[
                "Production bank onboarding requires bilateral partner credentials and mTLS client certificates.",
                "Financial transactions and account debits are permanently blocked at application layer.",
            ],
            circuit_state=self._breaker.state,
            last_error_classification=self.last_error_classification,
        )

    def is_mtls_configured(self) -> bool:
        """Return True cleanly when valid mTLS client certificate & key paths are provided."""
        cert = self._settings.BANKING_MTLS_CERT_PATH.strip()
        key = self._settings.BANKING_MTLS_KEY_PATH.strip()
        if not cert or not key:
            return False
        return Path(cert).is_file() and Path(key).is_file()

    def build_ssl_context(self) -> ssl.SSLContext | bool:
        """Build mTLS SSLContext loading client cert/key & optional partner CA bundle."""
        if not self.is_mtls_configured():
            return True
        ctx = ssl.create_default_context(cafile=self._settings.BANKING_MTLS_CA_PATH or None)
        ctx.load_cert_chain(
            certfile=self._settings.BANKING_MTLS_CERT_PATH,
            keyfile=self._settings.BANKING_MTLS_KEY_PATH,
        )
        return ctx

    async def acquire_oauth2_token(self) -> str:
        """Obtain cached or fresh OAuth2 client-credentials bearer token from partner."""
        now = time.monotonic()
        if self._cached_access_token and now < (self._token_expires_at - 15.0):
            return self._cached_access_token

        client_id = self._settings.BANKING_CLIENT_ID.strip()
        client_secret_sec = self._secrets.get_secret(
            "BANKING_CLIENT_SECRET", environment=self.environment
        )
        if not client_id or not client_secret_sec:
            if self._settings.BANKING_SANDBOX_MODE:
                self._cached_access_token = f"sandbox-oauth2-token-{self.environment}"
                self._token_expires_at = now + 300.0
                return self._cached_access_token
            raise ClassifiedIntegrationError(
                "Banking OAuth2 credentials are missing",
                category=IntegrationErrorCategory.AUTHENTICATION,
                provider_key=self.provider_key,
                status_code=401,
            )

        ssl_verify = self.build_ssl_context()
        async with httpx.AsyncClient(
            timeout=self.config.timeout_seconds,
            verify=ssl_verify,
            transport=self._transport,
        ) as client:
            resp = await client.post(
                self._settings.BANKING_OAUTH_TOKEN_URL,
                data={
                    "grant_type": "client_credentials",
                    "client_id": client_id,
                    "client_secret": client_secret_sec.get_secret_value(),
                },
            )
            resp.raise_for_status()
            token_data = resp.json()
            access_token = str(token_data.get("access_token", ""))
            if not access_token:
                raise ClassifiedIntegrationError(
                    "Partner OAuth2 endpoint returned empty access_token",
                    category=IntegrationErrorCategory.AUTHENTICATION,
                    provider_key=self.provider_key,
                    status_code=401,
                )
            expires_in = float(token_data.get("expires_in", 300))
            self._cached_access_token = access_token
            self._token_expires_at = now + expires_in
            return access_token

    async def build_auth_headers(self) -> dict[str, str]:
        token = await self.acquire_oauth2_token()
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    async def _dispatch(
        self,
        request: BankingPartnerRequest,
        *,
        headers: dict[str, str],
        idempotency_key: str,
    ) -> dict[str, Any] | BankingPartnerResponse:
        if request.initiate_transaction:
            raise ClassifiedIntegrationError(
                "Automated banking transactions are strictly forbidden",
                category=IntegrationErrorCategory.AUTHORIZATION,
                provider_key=self.provider_key,
                status_code=403,
            )
        if request.operation == "submit_kyb_package" and not request.hitl_approved:
            raise ClassifiedIntegrationError(
                "Explicit human HITL approval is required before banking KYB submission",
                category=IntegrationErrorCategory.AUTHORIZATION,
                provider_key=self.provider_key,
                status_code=403,
            )

        if self._settings.BANKING_SANDBOX_MODE and self._transport is None:
            return BankingPartnerResponse(
                partner_code=request.partner_code,
                mode="sandbox_mock_api",
                partner_reference_id=f"SBX-{request.partner_code.upper()}-{idempotency_key[:8]}",
                status="submitted_to_sandbox",
                idempotency_key=idempotency_key,
                mtls_enabled=self.is_mtls_configured(),
                oauth2_authenticated=True,
                transaction_execution_blocked=True,
            )

        ssl_verify = self.build_ssl_context()
        url = (
            f"{self._settings.BANKING_API_BASE_URL.rstrip('/')}/partners/{request.partner_code}/kyb"
        )
        async with httpx.AsyncClient(
            timeout=self.config.timeout_seconds,
            verify=ssl_verify,
            transport=self._transport,
        ) as client:
            resp = await client.post(
                url,
                headers=headers,
                json=request.model_dump(mode="json"),
            )
            resp.raise_for_status()
            data = resp.json()
            return BankingPartnerResponse(
                partner_code=request.partner_code,
                mode="partner_api",
                partner_reference_id=str(
                    data.get("partner_reference_id", f"BNK-{idempotency_key[:8]}")
                ),
                status=str(data.get("status", "accepted")),
                idempotency_key=idempotency_key,
                mtls_enabled=self.is_mtls_configured(),
                oauth2_authenticated=True,
                transaction_execution_blocked=True,
            )

    async def _probe_health(self) -> tuple[bool, str]:
        token = await self.acquire_oauth2_token()
        mtls_note = "mTLS active" if self.is_mtls_configured() else "TLS standard (sandbox)"
        return (
            bool(token),
            f"OAuth2 token verified; {mtls_note}; 5-retry exponential backoff & breaker armed",
        )
