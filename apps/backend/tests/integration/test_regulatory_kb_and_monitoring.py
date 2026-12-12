"""Integration tests for Phase 8 pgvector KB versioning, 10-step research workflow & monitoring."""

from __future__ import annotations

import uuid
from datetime import date

import httpx
import pytest
from sqlalchemy import select

from app.agents.controls import CircuitBreaker
from app.core.config import Environment, Settings
from app.database.session import DatabaseManager
from app.main import create_app
from app.models.document import RegistrationPayload
from app.models.workspace import JurisdictionPreference, StartupProfile, Workspace
from app.regulatory.embeddings import generate_embedding
from app.regulatory.monitoring import RegulatoryMonitoringService
from app.regulatory.research_workflow import run_regulatory_research_workflow
from app.regulatory.source_registry import TrustedSourceEntry
from app.repositories.vector_store import RegulatoryVectorRepository


def _integration_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        EXPOSE_AUTH_DEBUG_TOKENS=True,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        MIGRATION_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator_test",
        LANGFUSE_ENABLED=False,
    )


async def _register_user(
    client: httpx.AsyncClient,
    *,
    email: str,
    org_name: str,
) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Str0ng!Password123",
            "full_name": "Compliance Researcher",
            "organization_name": org_name,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return {
        "access_token": str(data["access_token"]),
        "tenant_id": str(data["tenant_id"]),
        "user_id": str(data["user_id"]),
    }


@pytest.mark.asyncio
async def test_kb_historical_versioning_and_10_step_research_workflow() -> None:
    """Verify pgvector KB preserves historical versions cleanly & runs all 10 research steps."""
    settings = _integration_settings()
    db = DatabaseManager(settings)
    source_url = f"https://www.dubaidet.gov.ae/en/notices/test-{uuid.uuid4().hex[:8]}"

    try:
        async with db.system_session() as session:
            repo = RegulatoryVectorRepository(session)
            v1_text = (
                "Dubai DET Commercial Licence Activity Code 6201001 Computer Programming "
                "indicative schedule AED 15,000 effective 2025-01-01."
            )
            v1_emb = await generate_embedding(v1_text, settings=settings)
            doc1, ver1, changed1 = await repo.index_document_version(
                source_key="dubai_det_portal",
                authority="Dubai DET",
                title="DET Activity 6201 Fee Notice",
                source_url=source_url,
                jurisdiction="Dubai Mainland (DET)",
                document_type="licensing",
                extracted_text=v1_text,
                chunk_embeddings=[(v1_text, v1_emb)],
                effective_date=date(2025, 1, 1),
                applicable_activities=["saas", "software"],
            )
            assert changed1 is True
            assert ver1.version_number == "1.0"
            assert ver1.is_current is True

            # Update same official URL -> v1.1 becomes current while v1.0 stays intact historically
            v2_text = (
                "Updated Dubai DET Commercial Licence Activity Code 6201001 Computer Programming "
                "indicative schedule AED 16,500 effective 2026-01-01."
            )
            v2_emb = await generate_embedding(v2_text, settings=settings)
            doc2, ver2, changed2 = await repo.index_document_version(
                source_key="dubai_det_portal",
                authority="Dubai DET",
                title="DET Activity 6201 Fee Notice (Revised)",
                source_url=source_url,
                jurisdiction="Dubai Mainland (DET)",
                document_type="licensing",
                extracted_text=v2_text,
                chunk_embeddings=[(v2_text, v2_emb)],
                effective_date=date(2026, 1, 1),
                applicable_activities=["saas", "software"],
            )
            assert doc2.id == doc1.id
            assert changed2 is True
            assert ver2.version_number == "1.1"

            versions = await repo.list_document_versions(doc1.id)
            assert len(versions) == 2
            version_map = {v.version_number: v for v in versions}
            assert version_map["1.1"].is_current is True
            assert version_map["1.0"].is_current is False

            # Current-only search must return v1.1 for this document, not superseded v1.0
            q_emb = await generate_embedding(
                "Dubai DET computer programming 6201001 fee", settings=settings
            )
            current_hits = await repo.semantic_search(
                query_embedding=q_emb,
                source_authority="Dubai DET",
                activity="saas",
                current_only=True,
                limit=10,
            )
            hit_versions_for_url = [
                c.version for c, _ in current_hits if c.official_source_url == source_url
            ]
            assert hit_versions_for_url == ["1.1"]

            # Run 10-step research workflow including compliance auditor verification
            findings = await run_regulatory_research_workflow(
                question="What licensing authority and Corporate Tax rules govern a B2B SaaS startup in Dubai?",
                sector="B2B SaaS",
                jurisdictions=["Dubai Mainland (DET)", "Dubai Internet City (DDA)"],
                uae_local_trade=True,
                settings=settings,
                circuit_breaker=CircuitBreaker(name="int_workflow"),
                vector_repo=repo,
                additional_claims=[
                    {
                        "claim": "Unverified third-party claim that DET refunds 100% fees",
                        "source_url": "https://unverified-blog.example/refunds",
                        "supporting_excerpt": "Guaranteed refund",
                    }
                ],
            )
            assert len(findings.workflow_steps_executed) == 10
            assert findings.verified_citations
            assert all(c.verified and c.supporting_excerpt for c in findings.verified_citations)
            assert any(
                c["excluded_from_recommendations"] is True for c in findings.unverified_claims
            )
            assert findings.auditor_verdict is not None
            assert findings.auditor_verdict.verdict == "APPROVED"
    finally:
        await db.dispose()


@pytest.mark.asyncio
async def test_monitoring_creates_review_gated_alerts_without_modifying_approved_payloads() -> None:
    """Monitoring detects changes, honors RLS, and NEVER modifies approved legal/reg payloads."""
    settings = _integration_settings()
    app = create_app(settings)
    uid = uuid.uuid4().hex[:8]
    unique_source_key = f"dmcc_test_monitor_{uid}"
    unique_url = f"https://www.dmcc.ae/notices/test-{uid}"

    async with app.router.lifespan_context(app):
        container = app.state.container
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            t1 = await _register_user(
                client, email=f"founder_a_{uid}@example.com", org_name=f"Org A {uid}"
            )
            t2 = await _register_user(
                client, email=f"founder_b_{uid}@example.com", org_name=f"Org B {uid}"
            )
            tid1 = uuid.UUID(t1["tenant_id"])
            uid1 = uuid.UUID(t1["user_id"])

            # Create workspace + approved registration payload inside tenant RLS boundary
            async with container.database.tenant_session(tid1) as sess:
                ws = Workspace(
                    tenant_id=tid1,
                    owner_user_id=uid1,
                    name="DMCC SaaS Workspace",
                )
                sess.add(ws)
                await sess.flush()
                sess.add(
                    StartupProfile(
                        tenant_id=tid1,
                        workspace_id=ws.id,
                        company_name="Alpha DMCC SaaS FZCO",
                        industry_sector="saas",
                        revenue_model="B2B Subscription",
                        uae_local_trade=False,
                        visa_quota_needed=2,
                        office_preference="flexi_desk",
                        founders_summary_redacted="Founder summary",
                    )
                )
                sess.add(
                    JurisdictionPreference(
                        tenant_id=tid1,
                        workspace_id=ws.id,
                        preferred_pathway="FreeZone",
                        preferred_authority="DMCC",
                        requires_mainland_direct_trade=False,
                        requires_gov_tender_eligibility=False,
                        notes="DMCC flexi desk baseline",
                    )
                )
                approved_payload = RegistrationPayload(
                    tenant_id=tid1,
                    workspace_id=ws.id,
                    target_authority="DMCC",
                    licence_category="Service",
                    licence_track="FreeZone",
                    trade_name_candidates=["Alpha DMCC SaaS FZCO"],
                    activity_codes=["6201001"],
                    shareholding_structure=[{"name": "Founder", "pct": 100.0}],
                    moa_inputs={"share_capital_aed": 50000},
                    hitl_approved=True,
                )
                sess.add(approved_payload)
                await sess.flush()
                ws_id = ws.id
                payload_id = approved_payload.id

            # Establish baseline v1.0 then detect fee change v1.1
            monitor = RegulatoryMonitoringService(
                settings=container.settings,
                database=container.database,
            )
            src_entry = TrustedSourceEntry(
                source_key=unique_source_key,
                authority="DMCC",
                jurisdiction="DMCC Free Zone",
                base_url=unique_url,
                domain="dmcc.ae",
                category_tags=["licensing", "fees"],
                applicable_sectors=["saas"],
                scope_note="DMCC fee schedule",
            )
            baseline = await monitor.check_and_ingest_source(
                source_entry=src_entry,
                tenant_ids=[tid1],
                snapshot_text="DMCC Flexi-Desk registration fee is AED 32,000 effective 2025-01-01.",
                snapshot_title="DMCC Fee Schedule v1",
                snapshot_url=unique_url,
            )
            assert baseline.new_version == "1.0"
            assert baseline.alerts_created == 0  # baseline ingestion does not raise spurious alerts

            changed = await monitor.check_and_ingest_source(
                source_entry=src_entry,
                tenant_ids=[tid1],
                snapshot_text="DMCC Flexi-Desk registration fee revised to AED 36,500 effective 2026-02-01.",
                snapshot_title="DMCC Fee Schedule v2",
                snapshot_url=unique_url,
            )
            assert changed.changed is True
            assert changed.change_category == "fee_change"
            assert changed.new_version == "1.1"
            assert changed.alerts_created >= 1
            assert str(ws_id) in changed.impacted_workspace_ids
            assert changed.preserves_approved_payloads is True

            # Verify approved RegistrationPayload was NEVER modified by regulatory monitoring
            async with container.database.tenant_session(tid1) as sess:
                stored_payload = (
                    await sess.execute(
                        select(RegistrationPayload).where(RegistrationPayload.id == payload_id)
                    )
                ).scalar_one()
                assert stored_payload.hitl_approved is True
                assert stored_payload.activity_codes == ["6201001"]
                assert stored_payload.moa_inputs == {"share_capital_aed": 50000}

            # Tenant 1 lists and reviews the pending alert via REST API
            alerts_res = await client.get(
                f"/api/v1/regulatory/alerts?workspace_id={ws_id}",
                headers={"Authorization": f"Bearer {t1['access_token']}"},
            )
            assert alerts_res.status_code == 200
            alerts = alerts_res.json()
            assert len(alerts) == 1
            assert alerts[0]["review_required"] is True
            assert alerts[0]["review_status"] == "pending_review"
            assert alerts[0]["preserves_approved_payloads"] is True

            alert_id = alerts[0]["id"]
            review_res = await client.post(
                f"/api/v1/regulatory/alerts/{alert_id}/review",
                headers={"Authorization": f"Bearer {t1['access_token']}"},
                json={
                    "decision": "reviewed",
                    "notes": "Reviewed fee revision; keeping approved registration payload intact.",
                },
            )
            assert review_res.status_code == 200
            assert review_res.json()["review_status"] == "reviewed"

            # Tenant 2 MUST NOT see Tenant 1's regulatory alert (RLS isolation)
            t2_alerts = await client.get(
                "/api/v1/regulatory/alerts",
                headers={"Authorization": f"Bearer {t2['access_token']}"},
            )
            assert t2_alerts.status_code == 200
            assert all(a["id"] != alert_id for a in t2_alerts.json())
