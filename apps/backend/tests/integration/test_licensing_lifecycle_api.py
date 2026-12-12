"""Integration tests for Phase 9 intake draft save/resume, analysis & explicit approval gate."""

from __future__ import annotations

import uuid

import httpx
import pytest
from sqlalchemy import select

from app.core.config import Environment, Settings
from app.main import create_app
from app.models.identity import AuditLog


def _integration_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        EXPOSE_AUTH_DEBUG_TOKENS=True,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        MIGRATION_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator_test",
        LANGFUSE_ENABLED=False,
    )


@pytest.mark.asyncio
async def test_incomplete_intake_save_resume_weighted_analysis_and_approval_gate() -> None:
    """Verify saving & resuming incomplete profile, scoring breakdown, and mandatory decision gate."""
    settings = _integration_settings()
    app = create_app(settings)
    uid = uuid.uuid4().hex[:8]

    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"founder_p9_{uid}@example.com",
                    "password": "Str0ng!Password123",
                    "full_name": "Nadia Founder",
                    "organization_name": f"Phase9 Org {uid}",
                },
            )
            assert reg.status_code == 201
            tok = reg.json()["access_token"]
            tenant_id = uuid.UUID(reg.json()["tenant_id"])
            headers = {"Authorization": f"Bearer {tok}"}

            ws_res = await client.post(
                "/api/v1/workspaces",
                headers=headers,
                json={"name": "AI SaaS Expansion"},
            )
            assert ws_res.status_code == 201
            ws_id = ws_res.json()["id"]

            # 1. Save an INCOMPLETE intake draft across sessions
            draft_res = await client.put(
                f"/api/v1/licensing/intake/{ws_id}",
                headers=headers,
                json={
                    "proposed_company_name": "DesertPulse SaaS",
                    "industry_sector": "B2B AI SaaS",
                    "uae_local_market_required": False,
                    "visa_requirements": 2,
                    "last_saved_step": "market_scope",
                },
            )
            assert draft_res.status_code == 200
            draft_json = draft_res.json()
            assert draft_json["is_complete"] is False
            assert draft_json["completion_percentage"] < 100
            assert "business_activity" in draft_json["missing_fields"]
            assert draft_json["last_saved_step"] == "market_scope"

            # 2. Resume incomplete draft and complete all 18 dimensions
            resumed = await client.get(f"/api/v1/licensing/intake/{ws_id}", headers=headers)
            assert resumed.status_code == 200
            assert resumed.json()["profile"]["proposed_company_name"] == "DesertPulse SaaS"

            complete_res = await client.put(
                f"/api/v1/licensing/intake/{ws_id}",
                headers=headers,
                json={
                    "proposed_company_name": "DesertPulse SaaS",
                    "industry_sector": "B2B AI SaaS",
                    "business_description": "Enterprise workflow AI SaaS for GCC & European teams.",
                    "business_activity": "Computer Programming & SaaS Cloud Hosting",
                    "revenue_model": "B2B",
                    "saas_or_marketplace_model": "saas",
                    "target_customers": ["Global B2B Enterprise", "EU Financial Ops"],
                    "uae_local_market_required": False,
                    "international_trading_required": True,
                    "expected_annual_revenue_aed": 1_200_000.0,
                    "number_of_founders": 2,
                    "shareholding_structure": [
                        {"holder_name": "Nadia Founder", "ownership_percentage": 70.0},
                        {"holder_name": "Co-Founder", "ownership_percentage": 30.0},
                    ],
                    "number_of_employees": 3,
                    "visa_requirements": 3,
                    "office_requirements": "coworking",
                    "available_capital_aed": 120_000.0,
                    "preferred_setup_budget_aed": 50_000.0,
                    "banking_requirements": {"preferred_bank_tier": "tier1_uae"},
                    "last_saved_step": "completed",
                },
            )
            assert complete_res.status_code == 200
            assert complete_res.json()["is_complete"] is True
            assert complete_res.json()["completion_percentage"] == 100

            # 3. Run Business Model Analyzer & Licensing Strategist
            analysis = await client.post(
                f"/api/v1/licensing/workspaces/{ws_id}/analyze",
                headers=headers,
                json={},
            )
            assert analysis.status_code == 200
            rec = analysis.json()
            rec_id = rec["recommendation_id"]
            assert rec["recommendation_version"] == 1
            assert rec["can_proceed_to_registration"] is False
            assert rec["recommended_authority"] == "DIC"
            assert rec["report"]["trade_offs_accepted"]
            assert rec["report"]["supporting_citations"]

            # 4. Registration proceed check MUST fail until explicit founder decision recorded
            blocked = await client.post(
                f"/api/v1/licensing/workspaces/{ws_id}/proceed-check",
                headers=headers,
            )
            assert blocked.status_code == 422

            # 5. Record explicit founder selection & approval -> unblocks registration & writes audit
            decided = await client.post(
                f"/api/v1/licensing/recommendations/{rec_id}/decision",
                headers=headers,
                json={
                    "selected_jurisdiction": "DIC",
                    "selected_licence_type": "DIC / DDA Software & Technology FZ-LLC Licence",
                    "user_decision": "approved",
                    "decision_notes": "Approved DIC FZ-LLC for international B2B SaaS.",
                },
            )
            assert decided.status_code == 200
            dec_json = decided.json()
            assert dec_json["can_proceed_to_registration"] is True
            assert dec_json["selected_jurisdiction"] == "DIC"
            assert dec_json["user_decision"] == "approved"
            assert dec_json["decision_timestamp"] is not None
            assert dec_json["recommendation_version"] == 1

            proceed = await client.post(
                f"/api/v1/licensing/workspaces/{ws_id}/proceed-check",
                headers=headers,
            )
            assert proceed.status_code == 200
            assert proceed.json()["can_proceed"] is True

            # Verify AuditLog captured the recommendation decision cleanly under RLS
            async with app.state.container.database.tenant_session(tenant_id) as db_sess:
                aud_stmt = select(AuditLog).where(
                    AuditLog.tenant_id == tenant_id,
                    AuditLog.action == "licensing_recommendation_decided",
                    AuditLog.resource_id == rec_id,
                )
                aud = (await db_sess.execute(aud_stmt)).scalar_one_or_none()
                assert aud is not None
                assert aud.details_redacted["selected_jurisdiction"] == "DIC"
