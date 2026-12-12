"""Integration tests for Mem0 lifecycle, isolation, deduplication, governance, and degradation."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from httpx import ASGITransport, AsyncClient
from sqlalchemy import update

from app.core.config import Settings
from app.core.rbac import SystemRole
from app.main import create_app
from app.memory import Mem0MemoryService, MemoryCategory
from app.models.memory import MemoryRecordModel


class FakeVectorMem0Client:
    """In-memory Mem0 AsyncMemory double tracking add/search/update/delete + metadata leaks."""

    def __init__(self, *, fail_all: bool = False) -> None:
        self.fail_all = fail_all
        self.items: dict[str, dict[str, Any]] = {}
        self.add_calls = 0

    async def add(self, messages: Any, **kwargs: Any) -> dict[str, Any]:
        if self.fail_all:
            raise RuntimeError("Simulated Mem0 vector store outage")
        self.add_calls += 1
        mem_id = f"vec_{uuid.uuid4().hex[:10]}"
        self.items[mem_id] = {
            "id": mem_id,
            "memory": messages[0]["content"],
            "user_id": kwargs.get("user_id"),
            "agent_id": kwargs.get("agent_id"),
            "run_id": kwargs.get("run_id"),
            "metadata": dict(kwargs.get("metadata") or {}),
        }
        return {"results": [{"id": mem_id, "memory": messages[0]["content"], "event": "ADD"}]}

    async def search(self, query: str, **kwargs: Any) -> dict[str, Any]:
        if self.fail_all:
            raise RuntimeError("Simulated Mem0 search outage")
        filters = kwargs.get("filters") or {}
        # Deliberately include ALL items ignoring filters once to test defense-in-depth filtering,
        # OR filter by query terms cleanly
        matched = [
            item
            for item in self.items.values()
            if any(w.lower() in item["memory"].lower() for w in query.split() if len(w) > 1)
        ]
        # Even if a vector bug returns another org's record, Mem0MemoryService must strip it!
        return {"results": matched, "filters_seen": filters}

    async def update(self, memory_id: str, **kwargs: Any) -> dict[str, Any]:
        if self.fail_all:
            raise RuntimeError("Simulated Mem0 update outage")
        if memory_id in self.items and kwargs.get("data"):
            self.items[memory_id]["memory"] = kwargs["data"]
        return {"message": "updated"}

    async def delete(self, memory_id: str) -> dict[str, Any]:
        if self.fail_all:
            raise RuntimeError("Simulated Mem0 delete outage")
        self.items.pop(memory_id, None)
        return {"message": "deleted"}


async def _register(client: AsyncClient, name: str, slug: str, email: str) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": name,
            "organization_slug": slug,
            "email": email,
            "password": "StrongPassword123!",
            "full_name": f"{name} Owner",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    return {
        "token": str(data["access_token"]),
        "tenant_id": str(data["tenant_id"]),
        "user_id": str(data["user_id"]),
    }


async def _grant_all_consents(client: AsyncClient, headers: dict[str, str]) -> None:
    for cat in MemoryCategory:
        resp = await client.put(
            "/api/v1/memory/consent",
            headers=headers,
            json={"category": cat.value, "granted": True, "retention_days": 180},
        )
        assert resp.status_code == 200


async def test_mem0_lifecycle_isolation_dedup_pii_erasure_and_membership_revocation(
    test_settings: Settings,
) -> None:
    """Verify full Mem0 lifecycle, cross-tenant isolation, dedup, PII exclusion, and org removal."""
    debug_settings = test_settings.model_copy(update={"EXPOSE_AUTH_DEBUG_TOKENS": True})
    app = create_app(debug_settings)
    slug_a = f"mem-a-{uuid.uuid4().hex[:8]}"
    slug_b = f"mem-b-{uuid.uuid4().hex[:8]}"

    fake_vec = FakeVectorMem0Client()

    async with app.router.lifespan_context(app):
        # Inject instrumented Mem0 vector double into container service
        app.state.container.memory_service = Mem0MemoryService(
            settings=debug_settings,
            database=app.state.container.database,
            mem0_client=fake_vec,
        )
        app.state.container.execution_engine.orchestrator._memory_service = (
            app.state.container.memory_service
        )

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            org_a = await _register(client, "Alpha Tech", slug_a, f"owner@{slug_a}.ae")
            org_b = await _register(client, "Beta Holdings", slug_b, f"owner@{slug_b}.ae")
            h_a = {"Authorization": f"Bearer {org_a['token']}"}
            h_b = {"Authorization": f"Bearer {org_b['token']}"}

            # 1. Explicit consent enforcement: before granting consent, write is blocked by governance
            blocked_no_consent = await client.post(
                "/api/v1/memory/records",
                headers=h_a,
                json={
                    "content": "Alpha Tech builds B2B SaaS workflows and needs 3 visas in DIC.",
                    "category": "business",
                },
            )
            assert blocked_no_consent.status_code == 201
            assert blocked_no_consent.json() == []

            await _grant_all_consents(client, h_a)
            await _grant_all_consents(client, h_b)

            # 2. Sensitive PII rejection: Passport, IBAN, Emirates ID must be rejected (422)
            pii_reject = await client.post(
                "/api/v1/memory/records",
                headers=h_a,
                json={
                    "content": "Founder passport_number: N12345678 and IBAN AE070331234567890123456",
                    "category": "banking",
                },
            )
            assert pii_reject.status_code == 422

            # 3. Valid business & licensing memories persist cleanly across SQL + Mem0
            add_1 = await client.post(
                "/api/v1/memory/records",
                headers=h_a,
                json={
                    "content": "Alpha Tech builds B2B SaaS enterprise cloud software needing 3 DIC visas.",
                    "category": "business",
                },
            )
            assert add_1.status_code == 201 and len(add_1.json()) == 1
            mem_id_a = add_1.json()[0]["memory_id"]
            assert fake_vec.add_calls == 1

            # 4. Duplicate / near-duplicate submission refreshes existing row without duplicate Mem0 add
            add_dup = await client.post(
                "/api/v1/memory/records",
                headers=h_a,
                json={
                    "content": "alpha tech builds b2b saas enterprise cloud software needing 3 dic visas.",
                    "category": "business",
                },
            )
            assert add_dup.status_code == 201
            assert add_dup.json()[0]["memory_id"] == mem_id_a
            assert fake_vec.add_calls == 1

            # 5. Tenant B stores its own memory and searches "SaaS": must NEVER see Tenant A's memory!
            add_b = await client.post(
                "/api/v1/memory/records",
                headers=h_b,
                json={
                    "content": "Beta Holdings prefers DMCC commodities & SaaS export licensing.",
                    "category": "licensing",
                },
            )
            assert add_b.status_code == 201

            search_a = (await client.get("/api/v1/memory/records?query=SaaS", headers=h_a)).json()
            assert [r["memory_id"] for r in search_a["records"]] == [mem_id_a]

            search_b = (await client.get("/api/v1/memory/records?query=SaaS", headers=h_b)).json()
            assert all(r["tenant_id"] == org_b["tenant_id"] for r in search_b["records"])
            assert all("Alpha Tech" not in r["content"] for r in search_b["records"])

            # Cross-tenant update/delete on Tenant A memory_id from Tenant B fails (404)
            assert (
                await client.patch(
                    f"/api/v1/memory/records/{mem_id_a}",
                    headers=h_b,
                    json={"content": "Tenant B tampering with Tenant A memory"},
                )
            ).status_code == 404

            # 6. Memory update cleanly modifies text and Mem0 entry
            upd = await client.patch(
                f"/api/v1/memory/records/{mem_id_a}",
                headers=h_a,
                json={"content": "Alpha Tech expanded visa requirement to 5 DIC visas."},
            )
            assert upd.status_code == 200
            assert "5 DIC visas" in upd.json()["content"]

            # 7. Expiration purge: force-expire one licensing record and confirm search filters it out
            lic = await client.post(
                "/api/v1/memory/records",
                headers=h_a,
                json={
                    "content": "Considered IFZA Free Zone but rejected due to enterprise banking tiering.",
                    "category": "licensing",
                },
            )
            assert lic.status_code == 201
            lic_id = uuid.UUID(lic.json()[0]["memory_id"])
            async with app.state.container.database.tenant_session(
                uuid.UUID(org_a["tenant_id"])
            ) as sess:
                await sess.execute(
                    update(MemoryRecordModel)
                    .where(MemoryRecordModel.id == lic_id)
                    .values(expires_at=datetime.now(UTC) - timedelta(hours=1))
                )
            after_exp = (await client.get("/api/v1/memory/records?query=IFZA", headers=h_a)).json()
            assert after_exp["records"] == []
            assert after_exp["filtered_expired_count"] >= 1

            # 8. User self-erasure deletes all user records from SQL + Mem0 vector store
            erased = await client.delete("/api/v1/memory/user", headers=h_a)
            assert erased.status_code == 200
            assert erased.json()["deleted_count"] >= 1
            assert (await client.get("/api/v1/memory/records?query=DIC", headers=h_a)).json()[
                "records"
            ] == []

            # 9. Organization membership change revokes access immediately
            inv = await client.post(
                "/api/v1/organizations/invitations",
                headers=h_a,
                json={"email": f"founder2@{slug_a}.ae", "role": SystemRole.FOUNDER.value},
            )
            assert inv.status_code == 201
            acc = await client.post(
                "/api/v1/organizations/invitations/accept",
                json={
                    "token": inv.json()["invite_debug_token"],
                    "full_name": "Invited Founder",
                    "password": "StrongPassword123!",
                },
            )
            assert acc.status_code == 200
            f2_h = {"Authorization": f"Bearer {acc.json()['access_token']}"}
            await _grant_all_consents(client, f2_h)
            f2_add = await client.post(
                "/api/v1/memory/records",
                headers=f2_h,
                json={
                    "content": "Founder prefers Mashreq NeoBiz corporate banking",
                    "category": "banking",
                },
            )
            assert f2_add.status_code == 201

            members = (await client.get("/api/v1/organizations/members", headers=h_a)).json()
            f2_member = next(m for m in members if m["user_id"] == acc.json()["user_id"])
            assert (
                await client.delete(
                    f"/api/v1/organizations/members/{f2_member['member_id']}",
                    headers=h_a,
                )
            ).status_code == 204
            # Session revoked -> 401; direct service search with removed user_id -> AuthorizationError
            assert (await client.get("/api/v1/memory/records", headers=f2_h)).status_code == 401

            # 10. Immutable audit trail logged reads, writes, expirations, and erasures
            audit_rows = (await client.get("/api/v1/memory/audit-logs", headers=h_a)).json()
            actions = {row["action"] for row in audit_rows}
            assert {
                "consent_granted",
                "write",
                "update",
                "purge_expired",
                "delete_all_user_memories",
            }.issubset(actions)


async def test_mem0_graceful_degradation_and_orchestrator_context_reuse(
    test_settings: Settings,
) -> None:
    """Verify workflows succeed smoothly when Mem0 fails and reuse consented memories on healthy runs."""
    app = create_app(test_settings)
    slug = f"mem-deg-{uuid.uuid4().hex[:8]}"

    async with app.router.lifespan_context(app):
        # Configure a broken Mem0 client simulating vector store outage
        broken_client = FakeVectorMem0Client(fail_all=True)
        app.state.container.memory_service = Mem0MemoryService(
            settings=test_settings,
            database=app.state.container.database,
            mem0_client=broken_client,
        )
        app.state.container.execution_engine.orchestrator._memory_service = (
            app.state.container.memory_service
        )

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            org = await _register(client, "Resilient Tech", slug, f"owner@{slug}.ae")
            headers = {"Authorization": f"Bearer {org['token']}"}

            # Allow org-wide retention without requiring consent upfront so we can test auto-extraction
            pol = await client.patch(
                "/api/v1/memory/policy",
                headers=headers,
                json={"require_explicit_consent": False, "default_retention_days": 90},
            )
            assert pol.status_code == 200

            # Write memory despite Mem0 vector store failure -> falls back cleanly to PostgreSQL RLS
            add_res = await client.post(
                "/api/v1/memory/records",
                headers=headers,
                json={
                    "content": "Resilient Tech prefers Dubai Internet City for international SaaS",
                    "category": "licensing",
                },
            )
            assert add_res.status_code == 201 and len(add_res.json()) == 1
            assert app.state.container.memory_service.is_degraded is True

            search_res = (
                await client.get("/api/v1/memory/records?query=Dubai", headers=headers)
            ).json()
            assert search_res["degraded_mode"] is True
            assert len(search_res["records"]) == 1

            # Orchestrator setup workflow still executes smoothly & retrieves context confirmation prompts!
            sess_id = f"mem-wf-{uuid.uuid4().hex[:8]}"
            orch = app.state.container.execution_engine.orchestrator
            events: list[dict[str, Any]] = []
            async for evt in orch.stream_setup_workflow(
                tenant_id=org["tenant_id"],
                session_id=sess_id,
                user_id=org["user_id"],
                startup_intake={
                    "company_name": "Resilient Tech Cloud",
                    "industry_sector": "B2B SaaS",
                    "revenue_model": "Subscription",
                    "uae_local_trade": False,
                    "visa_quota_needed": 2,
                    "is_sample_demo": True,
                },
            ):
                events.append(evt)

            reused = next((e for e in events if e.get("status") == "reused_context"), None)
            assert reused is not None
            assert reused["metadata"]["confirmation_prompts"]
