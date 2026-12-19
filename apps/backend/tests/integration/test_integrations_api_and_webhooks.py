"""Integration tests for External API Registry, Health Monitoring, Execution & Webhooks."""

from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy import select

from app.core.config import Environment, Settings
from app.integrations.connectors.banking_partner import compute_hmac_sha256_signature
from app.main import create_app
from app.models.integrations import IntegrationWebhookEvent


def _integration_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        MIGRATION_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator_test",
        EXPOSE_AUTH_DEBUG_TOKENS=True,
        EMAIL_VERIFICATION_REQUIRED=False,
        LANGFUSE_ENABLED=False,
        GUARDRAILS_ENABLED=True,
        BANKING_SANDBOX_MODE=True,
        BANKING_WEBHOOK_SECRET=SecretStr("integration-test-webhook-secret"),
    )


async def _register_founder(client: AsyncClient) -> dict[str, str]:
    email = f"integrations-{uuid.uuid4().hex[:8]}@example.com"
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": "Integration Admin",
            "organization_name": f"Integration Org {uuid.uuid4().hex[:6]}",
        },
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_integrations_registry_health_sweep_execution_and_webhook_hmac() -> None:
    """Verify full DB-backed registry health checks, execution, and HMAC webhook verification."""
    settings = _integration_settings()
    app = create_app(settings)

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            headers = await _register_founder(client)

            # 1. List all 10 external integrations
            list_resp = await client.get("/api/v1/integrations", headers=headers)
            assert list_resp.status_code == 200
            providers = list_resp.json()
            assert len(providers) == 10

            # 2. Manual portal connector details (honest zero-scraping guidance)
            det_resp = await client.get("/api/v1/integrations/dubai_det", headers=headers)
            assert det_resp.status_code == 200
            det_data = det_resp.json()
            assert det_data["availability"]["production_availability"] is False
            assert det_data["manual_workflow_guide"]["scraping_prohibited"] is True

            # 3. Full platform health sweep persists DB records & timestamps
            sweep_resp = await client.post("/api/v1/integrations/health-check-all", headers=headers)
            assert sweep_resp.status_code == 200
            sweep = sweep_resp.json()
            assert sweep["total_providers"] == 10
            assert sweep["healthy_count"] == 10

            # 4. Execute corporate banking sandbox connector: blocks without HITL, succeeds with HITL
            blocked_exec = await client.post(
                "/api/v1/integrations/corporate_banking/execute",
                headers=headers,
                json={
                    "payload": {
                        "partner_code": "wio_business",
                        "workspace_id": "ws-int-1",
                        "company_name": "Desert Tech FZ-LLC",
                        "hitl_approved": False,
                    }
                },
            )
            assert blocked_exec.status_code == 403

            idem_key = str(uuid.uuid4())
            ok_exec = await client.post(
                "/api/v1/integrations/corporate_banking/execute",
                headers=headers,
                json={
                    "idempotency_key": idem_key,
                    "payload": {
                        "partner_code": "wio_business",
                        "workspace_id": "ws-int-1",
                        "company_name": "Desert Tech FZ-LLC",
                        "hitl_approved": True,
                    },
                },
            )
            assert ok_exec.status_code == 200
            exec_data = ok_exec.json()
            assert exec_data["idempotency_key"] == idem_key
            assert exec_data["result"]["transaction_execution_blocked"] is True
            assert exec_data["result"]["mode"] == "sandbox_mock_api"

            # 5. Webhook verification: invalid signature rejected BEFORE processing (401)
            raw_body = (
                b'{"event_id":"evt-'
                + uuid.uuid4().hex[:8].encode()
                + b'","event_type":"kyb.approved","iban":"AE070331234567890123456"}'
            )
            bad_wh = await client.post(
                "/api/v1/integrations/webhooks/corporate_banking",
                content=raw_body,
                headers={"X-Webhook-Signature": "sha256=deadbeef"},
            )
            assert bad_wh.status_code == 401

            # 6. Valid HMAC-SHA256 signature processed & redacted, duplicate rejected cleanly as idempotent
            ts = "1733700111"
            sig = compute_hmac_sha256_signature(
                "integration-test-webhook-secret", raw_body, timestamp=ts
            )
            wh_headers = {
                "X-Webhook-Signature": sig,
                "X-Webhook-Timestamp": ts,
                "Idempotency-Key": str(uuid.uuid4()),
            }
            good_wh = await client.post(
                "/api/v1/integrations/webhooks/corporate_banking",
                content=raw_body,
                headers=wh_headers,
            )
            assert good_wh.status_code == 200
            wh_body = good_wh.json()
            assert wh_body["signature_valid"] is True
            assert wh_body["processing_status"] == "processed"
            assert wh_body["duplicate_delivery"] is False

            dup_wh = await client.post(
                "/api/v1/integrations/webhooks/corporate_banking",
                content=raw_body,
                headers=wh_headers,
            )
            assert dup_wh.status_code == 200
            assert dup_wh.json()["duplicate_delivery"] is True

            # Tenant organization_admin cannot inspect global webhook log across tenants (403)
            denied_events = await client.get(
                "/api/v1/integrations/webhooks/events?provider_key=corporate_banking",
                headers=headers,
            )
            assert denied_events.status_code == 403

            # Verify IBAN redacted cleanly inside persisted webhook log (and accessible to platform_admin)
            async with app.state.container.database.system_session() as sys_sess:
                row = (
                    await sys_sess.execute(
                        select(IntegrationWebhookEvent).where(
                            IntegrationWebhookEvent.external_event_id
                            == wh_body["external_event_id"]
                        )
                    )
                ).scalar_one()
                assert row.payload_sanitized_json["iban"] == "[REDACTED]"
