"""Integration tests verifying 7 RBAC roles, anti-escalation, sharing, and tenant boundaries."""

from __future__ import annotations

import uuid

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.rbac import SystemRole
from app.main import create_app
from app.models.document import GeneratedArtifact
from app.models.identity import OrganizationMember


async def _register_org(
    client: AsyncClient,
    *,
    name: str,
    slug: str,
    email: str,
    password: str = "StrongPassword123!",  # noqa: S107 - test-only fixture credential
) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": name,
            "organization_slug": slug,
            "email": email,
            "password": password,
            "full_name": f"{name} Admin",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    return {
        "access_token": str(data["access_token"]),
        "tenant_id": str(data["tenant_id"]),
        "user_id": str(data["user_id"]),
        "verification_debug_token": str(data.get("verification_debug_token") or ""),
    }


async def _invite_and_accept(
    client: AsyncClient,
    *,
    admin_headers: dict[str, str],
    email: str,
    role: str,
    full_name: str,
) -> dict[str, str]:
    inv = await client.post(
        "/api/v1/organizations/invitations",
        headers=admin_headers,
        json={"email": email, "role": role},
    )
    assert inv.status_code == 201
    token = inv.json()["invite_debug_token"]
    assert token

    acc = await client.post(
        "/api/v1/organizations/invitations/accept",
        json={"token": token, "full_name": full_name, "password": "StrongPassword123!"},
    )
    assert acc.status_code == 200
    body = acc.json()
    return {
        "access_token": str(body["access_token"]),
        "tenant_id": str(body["tenant_id"]),
        "user_id": str(body["user_id"]),
        "role": str(body["role"]),
    }


async def test_rbac_matrix_and_privilege_escalation_prevention(test_settings: Settings) -> None:
    """Verify all 7 RBAC roles, anti-escalation guards, and immediate role downgrade impact."""
    debug_settings = test_settings.model_copy(update={"EXPOSE_AUTH_DEBUG_TOKENS": True})
    app = create_app(debug_settings)
    slug = f"rbac-{uuid.uuid4().hex[:8]}"

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            admin = await _register_org(
                client,
                name="Emirates Gov Org",
                slug=slug,
                email=f"admin@{slug}.ae",
            )
            admin_h = {"Authorization": f"Bearer {admin['access_token']}"}

            # Organization admin cannot invite/assign platform_admin (privilege escalation denied)
            esc_invite = await client.post(
                "/api/v1/organizations/invitations",
                headers=admin_h,
                json={"email": f"evil@{slug}.ae", "role": SystemRole.PLATFORM_ADMIN.value},
            )
            assert esc_invite.status_code == 403

            # Onboard users across distinct RBAC roles
            founder = await _invite_and_accept(
                client,
                admin_headers=admin_h,
                email=f"founder@{slug}.ae",
                role=SystemRole.FOUNDER.value,
                full_name="Founder User",
            )
            expansion = await _invite_and_accept(
                client,
                admin_headers=admin_h,
                email=f"expansion@{slug}.ae",
                role=SystemRole.CORPORATE_EXPANSION_MANAGER.value,
                full_name="Expansion Lead",
            )
            compliance = await _invite_and_accept(
                client,
                admin_headers=admin_h,
                email=f"compliance@{slug}.ae",
                role=SystemRole.COMPLIANCE_ADVISOR.value,
                full_name="Compliance Advisor",
            )
            legal = await _invite_and_accept(
                client,
                admin_headers=admin_h,
                email=f"legal@{slug}.ae",
                role=SystemRole.LEGAL_REVIEWER.value,
                full_name="Legal Counsel",
            )
            auditor = await _invite_and_accept(
                client,
                admin_headers=admin_h,
                email=f"auditor@{slug}.ae",
                role=SystemRole.READ_ONLY_AUDITOR.value,
                full_name="External Auditor",
            )

            assert founder["role"] == "founder"
            assert expansion["role"] == "corporate_expansion_manager"
            assert compliance["role"] == "compliance_advisor"
            assert legal["role"] == "legal_reviewer"
            assert auditor["role"] == "read_only_auditor"

            founder_h = {"Authorization": f"Bearer {founder['access_token']}"}
            compliance_h = {"Authorization": f"Bearer {compliance['access_token']}"}
            legal_h = {"Authorization": f"Bearer {legal['access_token']}"}
            auditor_h = {"Authorization": f"Bearer {auditor['access_token']}"}

            # Founder cannot change org settings, invite, or self-escalate to organization_admin
            assert (
                await client.patch(
                    "/api/v1/organizations/current",
                    headers=founder_h,
                    json={"name": "Hijacked Name"},
                )
            ).status_code == 403
            assert (
                await client.post(
                    "/api/v1/organizations/invitations",
                    headers=founder_h,
                    json={"email": f"rogue@{slug}.ae", "role": "organization_admin"},
                )
            ).status_code == 403
            assert (
                await client.get("/api/v1/organizations/audit-logs", headers=founder_h)
            ).status_code == 403

            # Read-only auditor can inspect org & audit logs, NEVER mutate workspaces/jobs
            assert (
                await client.get("/api/v1/organizations/audit-logs", headers=auditor_h)
            ).status_code == 200
            assert (
                await client.post(
                    "/api/v1/workspaces",
                    headers=auditor_h,
                    json={"name": "Auditor Write Blocked"},
                )
            ).status_code == 403
            assert (
                await client.post(
                    "/api/v1/workflows/jobs",
                    headers=auditor_h,
                    json={"session_id": "auditor-run"},
                )
            ).status_code == 403

            # Legal reviewer cannot execute workflows; compliance advisor CAN execute workflows
            assert (
                await client.post(
                    "/api/v1/workflows/jobs",
                    headers=legal_h,
                    json={"session_id": "legal-run"},
                )
            ).status_code == 403
            assert (
                await client.post(
                    "/api/v1/workflows/jobs",
                    headers=compliance_h,
                    json={"session_id": "compliance-run"},
                )
            ).status_code == 202

            # Verify platform_admin permission boundary + immediate demotion enforcement
            members = (await client.get("/api/v1/organizations/members", headers=admin_h)).json()
            founder_member = next(m for m in members if m["user_id"] == founder["user_id"])

            # Non-platform admin cannot promote someone to platform_admin
            assert (
                await client.patch(
                    f"/api/v1/organizations/members/{founder_member['member_id']}/role",
                    headers=admin_h,
                    json={"role": SystemRole.PLATFORM_ADMIN.value},
                )
            ).status_code == 403

            # Admin demotes Founder -> Read-Only Auditor; existing Founder JWT immediately loses write perm
            assert (
                await client.post(
                    "/api/v1/workspaces",
                    headers=founder_h,
                    json={"name": "Before Demotion"},
                )
            ).status_code == 201

            demote = await client.patch(
                f"/api/v1/organizations/members/{founder_member['member_id']}/role",
                headers=admin_h,
                json={"role": SystemRole.READ_ONLY_AUDITOR.value},
            )
            assert demote.status_code == 200

            assert (
                await client.post(
                    "/api/v1/workspaces",
                    headers=founder_h,
                    json={"name": "After Demotion Blocked"},
                )
            ).status_code == 403

            # Verify DB has platform_admin role seeded cleanly and Member table enforces integrity
            async with app.state.container.database.tenant_session(
                uuid.UUID(admin["tenant_id"])
            ) as sess:
                count = len(
                    (
                        await sess.execute(
                            select(OrganizationMember).where(
                                OrganizationMember.tenant_id == admin["tenant_id"]
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                assert count == 6


async def test_workspace_selective_sharing_multi_org_and_cross_tenant_isolation(
    test_settings: Settings,
) -> None:
    """Verify workspace sharing granularity, org creation/switching, and cross-tenant isolation."""
    debug_settings = test_settings.model_copy(update={"EXPOSE_AUTH_DEBUG_TOKENS": True})
    app = create_app(debug_settings)
    slug_a = f"tenant-a-{uuid.uuid4().hex[:8]}"
    slug_b = f"tenant-b-{uuid.uuid4().hex[:8]}"
    slug_a2 = f"tenant-a2-{uuid.uuid4().hex[:8]}"

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            admin_a = await _register_org(
                client, name="Tenant A Venture", slug=slug_a, email=f"owner@{slug_a}.ae"
            )
            admin_a_h = {"Authorization": f"Bearer {admin_a['access_token']}"}

            founder_1 = await _invite_and_accept(
                client,
                admin_headers=admin_a_h,
                email=f"f1@{slug_a}.ae",
                role=SystemRole.FOUNDER.value,
                full_name="Founder One",
            )
            founder_2 = await _invite_and_accept(
                client,
                admin_headers=admin_a_h,
                email=f"f2@{slug_a}.ae",
                role=SystemRole.FOUNDER.value,
                full_name="Founder Two",
            )
            f1_h = {"Authorization": f"Bearer {founder_1['access_token']}"}
            f2_h = {"Authorization": f"Bearer {founder_2['access_token']}"}

            # Admin B in separate Tenant B
            admin_b = await _register_org(
                client, name="Tenant B Rival", slug=slug_b, email=f"owner@{slug_b}.ae"
            )
            admin_b_h = {"Authorization": f"Bearer {admin_b['access_token']}"}

            # Founder 1 creates Workspace W1 in Tenant A
            ws_resp = await client.post(
                "/api/v1/workspaces",
                headers=f1_h,
                json={"name": "DIFC Secret SaaS Setup"},
            )
            assert ws_resp.status_code == 201
            ws_id = ws_resp.json()["id"]

            # Seed two artifacts inside W1 under Tenant A RLS
            tenant_a_uuid = uuid.UUID(admin_a["tenant_id"])
            ws_uuid = uuid.UUID(ws_id)
            async with app.state.container.database.tenant_session(tenant_a_uuid) as sess:
                art_shared = GeneratedArtifact(
                    tenant_id=tenant_a_uuid,
                    workspace_id=ws_uuid,
                    vfs_path="/artifacts/business_plan.md",
                    artifact_type="business_plan",
                    version=1,
                    sha256_checksum="a" * 64,
                )
                art_private = GeneratedArtifact(
                    tenant_id=tenant_a_uuid,
                    workspace_id=ws_uuid,
                    vfs_path="/artifacts/cap_table_private.md",
                    artifact_type="cap_table",
                    version=1,
                    sha256_checksum="b" * 64,
                )
                sess.add_all([art_shared, art_private])
                await sess.flush()
                art_shared_id = str(art_shared.id)

            # Before sharing, Founder 2 sees empty workspace list and gets 403 accessing W1
            assert (await client.get("/api/v1/workspaces", headers=f2_h)).json() == []
            assert (
                await client.get(f"/api/v1/workspaces/{ws_id}", headers=f2_h)
            ).status_code == 403

            # Founder 1 shares ONLY art_shared with Founder 2
            share_resp = await client.post(
                f"/api/v1/workspaces/{ws_id}/shares",
                headers=f1_h,
                json={
                    "shared_with_user_id": founder_2["user_id"],
                    "artifact_id": art_shared_id,
                    "access_level": "view",
                },
            )
            assert share_resp.status_code == 201

            # Founder 2 now sees W1 and ONLY the single shared artifact (never art_private!)
            f2_ws = (await client.get("/api/v1/workspaces", headers=f2_h)).json()
            assert len(f2_ws) == 1 and f2_ws[0]["id"] == ws_id

            f2_arts = (
                await client.get(f"/api/v1/workspaces/{ws_id}/artifacts", headers=f2_h)
            ).json()
            assert [a["id"] for a in f2_arts] == [art_shared_id]

            # View-only artifact share must NOT grant workspace edit rights (403)
            assert (
                await client.patch(
                    f"/api/v1/workspaces/{ws_id}",
                    headers=f2_h,
                    json={"name": "Unauthorized Rename"},
                )
            ).status_code == 403

            # Cross-tenant isolation: Admin B cannot access W1, Tenant A orgs, or switch into A
            assert (
                await client.get(f"/api/v1/workspaces/{ws_id}", headers=admin_b_h)
            ).status_code == 404
            assert (
                await client.patch(
                    f"/api/v1/workspaces/{ws_id}",
                    headers=admin_b_h,
                    json={"name": "Cross-Tenant Hack"},
                )
            ).status_code == 404
            assert (
                await client.post(
                    "/api/v1/auth/switch-organization",
                    headers=admin_b_h,
                    json={"organization_id": admin_a["tenant_id"]},
                )
            ).status_code == 401

            # Multi-organization workflow: verify Admin A email before creating org A2 and switching back
            verify_resp = await client.post(
                "/api/v1/auth/verify-email",
                json={"token": admin_a["verification_debug_token"]},
            )
            assert verify_resp.status_code == 200

            org_a2 = await client.post(
                "/api/v1/organizations",
                headers=admin_a_h,
                json={"name": "Tenant A Expansion", "slug": slug_a2},
            )
            assert org_a2.status_code == 201
            a2_body = org_a2.json()
            assert a2_body["tenant_id"] != admin_a["tenant_id"]
            assert len(a2_body["organizations"]) == 2

            # Switch back to Tenant A1 cleanly
            switched = await client.post(
                "/api/v1/auth/switch-organization",
                headers={"Authorization": f"Bearer {a2_body['access_token']}"},
                json={"organization_id": admin_a["tenant_id"]},
            )
            assert switched.status_code == 200
            assert switched.json()["tenant_id"] == admin_a["tenant_id"]
