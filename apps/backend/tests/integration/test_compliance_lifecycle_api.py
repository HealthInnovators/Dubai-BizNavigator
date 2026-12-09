"""Integration tests for Phase 12 Compliance Engine, Calendar Reminders & Preserved Assessments."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

import httpx
import pytest
from sqlalchemy import select

from app.core.config import Environment, Settings
from app.main import create_app
from app.models.compliance import ComplianceAssessment, RegulatoryAlert


def _integration_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        EXPOSE_AUTH_DEBUG_TOKENS=True,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        MIGRATION_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator_test",
        LANGFUSE_ENABLED=False,
    )


@pytest.mark.asyncio
async def test_phase12_compliance_assessment_history_calendar_notifications_and_change_alerts() -> (
    None
):
    """Verify official-verified 6-domain assessment, reminders & change alerts preserving history."""
    settings = _integration_settings()
    app = create_app(settings)
    uid = uuid.uuid4().hex[:8]

    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"comp_p12_{uid}@example.com",
                    "password": "Str0ng!Password123",
                    "full_name": "Zayed Compliance Lead",
                    "organization_name": f"Phase12 Comp Org {uid}",
                },
            )
            assert reg.status_code == 201
            tok = reg.json()["access_token"]
            tenant_id = uuid.UUID(reg.json()["tenant_id"])
            headers = {"Authorization": f"Bearer {tok}"}

            ws_res = await client.post(
                "/api/v1/workspaces",
                headers=headers,
                json={"name": "Tax & UBO Compliance Workspace"},
            )
            assert ws_res.status_code == 201
            ws_id = ws_res.json()["id"]

            # 1. Version 1 Assessment: Free Zone without substance -> 9% CT + Voluntary VAT
            inc_date = (date.today() - timedelta(days=50)).isoformat()
            a1 = await client.post(
                f"/api/v1/compliance/workspaces/{ws_id}/assess",
                headers=headers,
                json={
                    "profile": {
                        "legal_structure": "FreeZone FZ-LLC",
                        "jurisdiction": "DIC",
                        "business_activities": ["B2B Cloud SaaS"],
                        "expected_annual_revenue_aed": 250_000.0,
                        "estimated_taxable_income_aed": 120_000.0,
                        "has_qualifying_freezone_substance": False,
                        "incorporation_date": inc_date,
                    }
                },
            )
            assert a1.status_code == 200, a1.text
            a1_json = a1.json()
            assert a1_json["assessment_version"] == 1
            assert a1_json["report"]["vat"]["status"] == "VOLUNTARY_ELIGIBLE"
            assert a1_json["report"]["corporate_tax"]["qfzp_eligible"] is False
            assert len(a1_json["persisted_assessments"]) == 6
            assert len(a1_json["calendar_entries"]) >= 5

            # 2. Version 2 Assessment: Revenue grows > 375k & QFZP substance + audit met
            a2 = await client.post(
                f"/api/v1/compliance/workspaces/{ws_id}/assess",
                headers=headers,
                json={
                    "profile": {
                        "legal_structure": "FreeZone FZ-LLC",
                        "jurisdiction": "DIC",
                        "business_activities": ["B2B Cloud SaaS"],
                        "expected_annual_revenue_aed": 750_000.0,
                        "estimated_taxable_income_aed": 450_000.0,
                        "physical_uae_premises": True,
                        "has_qualifying_freezone_substance": True,
                        "has_audited_financial_statements": True,
                        "employee_count": 3,
                        "incorporation_date": inc_date,
                    },
                    "regenerate_calendar": False,
                },
            )
            assert a2.status_code == 200
            assert a2.json()["assessment_version"] == 2
            assert a2.json()["report"]["vat"]["status"] == "MANDATORY_REGISTRATION"
            assert a2.json()["report"]["corporate_tax"]["qfzp_eligible"] is True
            assert a2.json()["report"]["corporate_tax"]["applicable_tax_rate"] == 0.0

            # Both historical v1 (6 rows) AND current v2 (6 rows) MUST remain intact
            hist_res = await client.get(
                f"/api/v1/compliance/workspaces/{ws_id}/assessments",
                headers=headers,
            )
            assert hist_res.status_code == 200
            assert len(hist_res.json()) == 12

            # 3. Inspect Calendar & Trigger Email + In-App Notifications
            cal_res = await client.get(
                f"/api/v1/compliance/workspaces/{ws_id}/calendar",
                headers=headers,
            )
            assert cal_res.status_code == 200
            assert len(cal_res.json()) >= 5

            notify_res = await client.post(
                f"/api/v1/compliance/workspaces/{ws_id}/calendar/notify",
                headers=headers,
                json={"reference_date": date.today().isoformat()},
            )
            assert notify_res.status_code == 200
            n_json = notify_res.json()
            assert n_json["emails_sent"] >= 1
            assert n_json["in_app_alerts_created"] >= 1
            assert any(
                m.kind == "compliance_reminder"
                for m in app.state.container.email_delivery.sent_messages
            )

            # 4. Evaluate New Regulatory Change -> Emits Consequences & Review Alert, Preserving Assessments
            chg_res = await client.post(
                "/api/v1/compliance/changes/evaluate",
                headers=headers,
                json={
                    "authority": "UAE Federal Tax Authority",
                    "title": "FTA VAT Registration Deadline Enforcement Circular",
                    "change_summary": "Updated mandatory VAT registration administrative penalty rules above AED 375,000.",
                    "source_url": "https://tax.gov.ae/en/taxes/vat",
                    "effective_date": date.today().isoformat(),
                },
            )
            assert chg_res.status_code == 200, chg_res.text
            c_json = chg_res.json()
            assert "vat" in c_json["evaluation"]["affected_regulations"]
            assert c_json["evaluation"]["preserves_prior_assessments"] is True
            assert c_json["prior_assessments_preserved_count"] == 12
            assert len(c_json["alerts_created"]) >= 1

            # Verify DB RegulatoryAlert & untouched ComplianceAssessments under RLS
            async with app.state.container.database.tenant_session(tenant_id) as sess:
                stored_assess = (
                    (
                        await sess.execute(
                            select(ComplianceAssessment).where(
                                ComplianceAssessment.tenant_id == tenant_id,
                                ComplianceAssessment.workspace_id == uuid.UUID(ws_id),
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                assert len(stored_assess) == 12

                change_alert = (
                    await sess.execute(
                        select(RegulatoryAlert).where(
                            RegulatoryAlert.tenant_id == tenant_id,
                            RegulatoryAlert.id == uuid.UUID(c_json["alerts_created"][0]),
                        )
                    )
                ).scalar_one()
                assert change_alert.review_required is True
                assert change_alert.preserves_prior_assessments is True
                assert "vat" in change_alert.affected_regulations
                assert change_alert.potential_consequences
