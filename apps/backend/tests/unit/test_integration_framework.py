"""Unit tests for Phase 14 External API & Integration Framework and SRD banking controls."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from pydantic import SecretStr

from app.core.config import Settings
from app.integrations.connectors.banking_partner import (
    BankingPartnerOAuth2MTLSConnector,
    BankingPartnerRequest,
    compute_hmac_sha256_signature,
    verify_hmac_sha256_signature,
)
from app.integrations.framework import (
    ClassifiedIntegrationError,
    ConnectorResilienceConfig,
    IntegrationErrorCategory,
    TokenBucketRateLimiter,
    validate_uuid4_idempotency_key,
)
from app.integrations.registry import IntegrationRegistry
from app.integrations.secrets import EnvSecretsManager


def _make_settings(**overrides: object) -> Settings:
    defaults: dict[str, object] = {
        "ENVIRONMENT": "testing",
        "INTEGRATION_ENVIRONMENT": "sandbox",
        "BANKING_SANDBOX_MODE": True,
    }
    defaults.update(overrides)
    return Settings(**defaults)  # type: ignore[arg-type]


def test_registry_registers_all_10_providers_with_honest_availability() -> None:
    """Verify all 10 providers declare complete availability metadata & zero fake public APIs."""
    registry = IntegrationRegistry(settings=_make_settings())
    items = registry.list_availability()
    keys = {item.provider_key for item in items}

    expected = {
        "dubai_det",
        "invest_in_dubai",
        "dmcc",
        "difc",
        "dubai_internet_city",
        "uae_fta",
        "regulatory_research",
        "corporate_banking",
        "email_notifications",
        "document_storage",
    }
    assert expected == keys

    for item in items:
        assert item.api_documentation_url.startswith("https://")
        assert len(item.supported_operations) >= 2
        assert len(item.known_limitations) >= 1

    # No government/free-zone authority claims an unauthorized live submission API
    for gov_key in (
        "dubai_det",
        "invest_in_dubai",
        "dmcc",
        "difc",
        "dubai_internet_city",
        "uae_fta",
    ):
        meta = next(i for i in items if i.provider_key == gov_key)
        assert meta.production_availability is False
        assert meta.api_availability == "no_public_api_manual_portal"
        guide = registry.get_manual_guide(gov_key)
        assert guide is not None
        assert guide.scraping_prohibited is True
        assert guide.portal_url.startswith("https://")


def test_secrets_manager_isolates_dev_sandbox_staging_production_environments() -> None:
    """Verify SecretsManager resolves `{ENV}_{KEY}` cleanly across deployment stages."""
    bundle = (
        '{"SANDBOX_BANKING_CLIENT_SECRET": "sbx-sec-123",'
        ' "STAGING_BANKING_CLIENT_SECRET": "stg-sec-456",'
        ' "PRODUCTION_BANKING_CLIENT_SECRET": "prd-sec-789"}'
    )
    settings = _make_settings(INTEGRATION_SECRETS_JSON=SecretStr(bundle))
    secrets = EnvSecretsManager(settings)

    sbx = secrets.get_secret("BANKING_CLIENT_SECRET", environment="sandbox")
    stg = secrets.get_secret("BANKING_CLIENT_SECRET", environment="staging")
    prd = secrets.get_secret("BANKING_CLIENT_SECRET", environment="production")
    assert sbx is not None and sbx.get_secret_value() == "sbx-sec-123"
    assert stg is not None and stg.get_secret_value() == "stg-sec-456"
    assert prd is not None and prd.get_secret_value() == "prd-sec-789"


def test_banking_hmac_sha256_and_uuidv4_idempotency() -> None:
    """Verify SRD HMAC-SHA256 signature validation & strict RFC 4122 UUIDv4 idempotency."""
    secret = "super-secret-banking-webhook-key"
    raw = b'{"event_id":"evt-001","status":"approved"}'
    ts = "1733700000"
    sig = compute_hmac_sha256_signature(secret, raw, timestamp=ts)

    assert verify_hmac_sha256_signature(
        secret=secret, raw_body=raw, signature_header=sig, timestamp_header=ts
    )
    assert not verify_hmac_sha256_signature(
        secret=secret,
        raw_body=b'{"event_id":"evt-001","status":"tampered"}',
        signature_header=sig,
        timestamp_header=ts,
    )
    assert not verify_hmac_sha256_signature(
        secret=secret, raw_body=raw, signature_header=None, timestamp_header=ts
    )

    valid_v4 = validate_uuid4_idempotency_key(None)
    assert uuid.UUID(valid_v4).version == 4
    with pytest.raises(ValueError):
        validate_uuid4_idempotency_key("not-a-valid-uuid4")


@pytest.mark.asyncio
async def test_banking_oauth2_five_retries_circuit_breaker_and_mtls(tmp_path: Path) -> None:
    """Verify OAuth2 token acquisition, mTLS cert loading, up to 5 transient retries & breaker."""
    # Generate temporary self-signed PEM cert+key to verify mTLS SSLContext setup cleanly
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "dbn-mtls-test")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=1))
        .sign(key, hashes.SHA256())
    )
    cert_path = tmp_path / "client.crt"
    key_path = tmp_path / "client.key"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )

    attempts = {"oauth": 0, "kyb": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/oauth2/token"):
            attempts["oauth"] += 1
            return httpx.Response(200, json={"access_token": "oauth2-tok-live", "expires_in": 600})
        attempts["kyb"] += 1
        # Fail first 5 attempts with transient 503; succeed on attempt 6 (max_retries=5 -> 6 total attempts)
        if attempts["kyb"] <= 5:
            return httpx.Response(503, json={"error": "upstream_busy"})
        return httpx.Response(
            200, json={"partner_reference_id": "WIO-LIVE-777", "status": "accepted"}
        )

    settings = _make_settings(
        BANKING_SANDBOX_MODE=False,
        BANKING_CLIENT_ID="dbn-client-id",
        BANKING_CLIENT_SECRET=SecretStr("dbn-client-secret"),
        BANKING_MTLS_CERT_PATH=str(cert_path),
        BANKING_MTLS_KEY_PATH=str(key_path),
    )
    secrets = EnvSecretsManager(settings)
    conn = BankingPartnerOAuth2MTLSConnector(
        settings=settings,
        secrets=secrets,
        transport=httpx.MockTransport(handler),
    )
    conn.config = ConnectorResilienceConfig(
        max_retries=5,
        backoff_base_seconds=0.0,
        backoff_max_seconds=0.0,
        circuit_failure_threshold=10,
    )
    assert conn.is_mtls_configured() is True
    assert conn.availability_metadata().authentication_type == "oauth2_mtls"

    idem_key = str(uuid.uuid4())
    resp = await conn.execute(
        BankingPartnerRequest(
            partner_code="wio_business",
            workspace_id="ws-1",
            company_name="Falcon SaaS FZ-LLC",
            hitl_approved=True,
        ),
        idempotency_key=idem_key,
    )
    assert attempts["oauth"] == 1
    assert attempts["kyb"] == 6
    assert resp.partner_reference_id == "WIO-LIVE-777"
    assert resp.mtls_enabled is True
    assert resp.idempotency_key == idem_key

    # Repeat call with identical UUIDv4 idempotency key returns cached response with zero extra HTTP calls
    cached = await conn.execute(
        BankingPartnerRequest(
            partner_code="wio_business",
            workspace_id="ws-1",
            company_name="Falcon SaaS FZ-LLC",
            hitl_approved=True,
        ),
        idempotency_key=idem_key,
    )
    assert attempts["kyb"] == 6
    assert cached.partner_reference_id == "WIO-LIVE-777"


@pytest.mark.asyncio
async def test_rate_limiter_enforces_token_budget() -> None:
    """Verify rate limiter rejects calls cleanly when token bucket is exhausted."""
    limiter = TokenBucketRateLimiter(requests_per_minute=60, burst=2)
    await limiter.acquire()
    await limiter.acquire()
    with pytest.raises(ClassifiedIntegrationError) as exc_info:
        await limiter.acquire()
    assert exc_info.value.category == IntegrationErrorCategory.RATE_LIMITED


@pytest.mark.asyncio
async def test_circuit_breaker_trips_and_blocks_repeated_failures() -> None:
    """Verify circuit breaker isolates repeatedly failing providers cleanly."""

    def failing_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/oauth2/token"):
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 600})
        return httpx.Response(503, json={"error": "down"})

    settings = _make_settings(
        BANKING_SANDBOX_MODE=False,
        BANKING_CLIENT_ID="cid",
        BANKING_CLIENT_SECRET=SecretStr("csec"),
    )
    conn = BankingPartnerOAuth2MTLSConnector(
        settings=settings,
        secrets=EnvSecretsManager(settings),
        transport=httpx.MockTransport(failing_handler),
    )
    conn.config = ConnectorResilienceConfig(
        max_retries=0,
        circuit_failure_threshold=2,
        circuit_reset_seconds=60.0,
    )
    conn._breaker = conn._breaker.__class__(
        name="corporate_banking_test",
        failure_threshold=2,
        reset_timeout_seconds=60.0,
    )

    payload = BankingPartnerRequest(
        partner_code="wio_business",
        workspace_id="ws-cb",
        company_name="CB Co",
        hitl_approved=True,
    )
    with pytest.raises(ClassifiedIntegrationError) as e1:
        await conn.execute(payload)
    assert e1.value.category == IntegrationErrorCategory.SERVER_ERROR

    with pytest.raises(ClassifiedIntegrationError) as e2:
        await conn.execute(payload)
    assert e2.value.category == IntegrationErrorCategory.SERVER_ERROR

    # 3rd attempt hits OPEN circuit breaker immediately
    with pytest.raises(ClassifiedIntegrationError) as e3:
        await conn.execute(payload)
    assert e3.value.category == IntegrationErrorCategory.CIRCUIT_OPEN
