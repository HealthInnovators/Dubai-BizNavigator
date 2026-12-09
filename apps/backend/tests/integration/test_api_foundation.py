"""Integration tests for health probes, verified JWT tenant auth, and SSE workflow API."""

from __future__ import annotations

import uuid

from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.main import create_app


async def test_health_and_readiness_with_postgres(test_settings: Settings) -> None:
    """Verify `/health`, `/api/v1/health`, and `/api/v1/ready` against live PostgreSQL."""
    app = create_app(test_settings)
    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            r1 = await client.get("/health")
            assert r1.status_code == 200
            assert r1.json()["status"] == "ok"

            r2 = await client.get("/api/v1/health")
            assert r2.status_code == 200
            assert r2.json()["environment"] == "testing"

            r3 = await client.get("/api/v1/ready")
            assert r3.status_code == 200
            assert r3.json()["checks"]["database"] is True


async def test_verified_jwt_auth_and_tenant_isolation(test_settings: Settings) -> None:
    """Verify unauthenticated rejection, registration/login, session revocation, and isolation."""
    app = create_app(test_settings)
    slug_a = f"org-a-{uuid.uuid4().hex[:8]}"
    slug_b = f"org-b-{uuid.uuid4().hex[:8]}"

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Spoofed X-Tenant-ID without verified JWT must be rejected
            unauth = await client.post(
                "/api/v1/workflows/jobs",
                headers={"X-Tenant-ID": str(uuid.uuid4())},
                json={"session_id": "sess-unauth"},
            )
            assert unauth.status_code == 401
            assert unauth.json()["error"]["code"] == "AUTHENTICATION_ERROR"

            reg_a = await client.post(
                "/api/v1/auth/register",
                json={
                    "organization_name": "Alpha Tech Dubai",
                    "organization_slug": slug_a,
                    "email": f"founder@{slug_a}.ae",
                    "password": "StrongPassword123!",
                    "full_name": "Alice Founder",
                },
            )
            assert reg_a.status_code == 201
            auth_a = reg_a.json()
            headers_a = {"Authorization": f"Bearer {auth_a['access_token']}"}

            reg_b = await client.post(
                "/api/v1/auth/register",
                json={
                    "organization_name": "Beta Holdings Dubai",
                    "organization_slug": slug_b,
                    "email": f"founder@{slug_b}.ae",
                    "password": "StrongPassword123!",
                    "full_name": "Bob Founder",
                },
            )
            assert reg_b.status_code == 201
            auth_b = reg_b.json()
            headers_b = {"Authorization": f"Bearer {auth_b['access_token']}"}

            # Verify principal matches JWT tenant
            me_a = await client.get("/api/v1/auth/me", headers=headers_a)
            assert me_a.status_code == 200
            assert me_a.json()["tenant_id"] == auth_a["tenant_id"]

            # Even if X-Tenant-ID tries to spoof Tenant B, job must bind to JWT Tenant A
            create_resp = await client.post(
                "/api/v1/workflows/jobs",
                headers={**headers_a, "X-Tenant-ID": auth_b["tenant_id"]},
                json={"session_id": "sess-123", "workflow_type": "foundation_diagnostic"},
            )
            assert create_resp.status_code == 202
            job = create_resp.json()
            job_id = job["job_id"]
            assert job["tenant_id"] == auth_a["tenant_id"]

            # Tenant A can stream SSE events
            sse_resp = await client.get(
                f"/api/v1/workflows/jobs/{job_id}/events",
                headers=headers_a,
            )
            assert sse_resp.status_code == 200
            assert "text/event-stream" in sse_resp.headers["content-type"]
            assert "event: execution_status" in sse_resp.text
            assert "event: stream_complete" in sse_resp.text

            # Tenant B cannot inspect Tenant A's workflow job
            cross_resp = await client.get(
                f"/api/v1/workflows/jobs/{job_id}",
                headers=headers_b,
            )
            assert cross_resp.status_code == 404
            assert cross_resp.json()["error"]["code"] == "RESOURCE_NOT_FOUND"

            # Logout revokes session JTI so reused token fails immediately
            logout_resp = await client.post("/api/v1/auth/logout", headers=headers_a)
            assert logout_resp.status_code == 204

            post_logout = await client.get("/api/v1/auth/me", headers=headers_a)
            assert post_logout.status_code == 401
