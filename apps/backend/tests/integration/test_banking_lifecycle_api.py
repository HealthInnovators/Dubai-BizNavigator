"""Integration tests for Phase 11 financial assumptions editing, readiness, PDF & gated submit."""

from __future__ import annotations

import io
import uuid

import httpx
import pytest
from pypdf import PdfReader
from sqlalchemy import select

from app.core.config import Environment, Settings
from app.main import create_app
from app.models.banking import BankingIntegrationLog


def _integration_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        EXPOSE_AUTH_DEBUG_TOKENS=True,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        MIGRATION_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator_test",
        LANGFUSE_ENABLED=False,
    )


@pytest.mark.asyncio
async def test_banking_readiness_projections_pdf_and_gated_sandbox_submission() -> None:
    """Verify partner retrieval, assumption edits, 17-section PDF, HITL approval & sandbox dispatch."""
    settings = _integration_settings()
    app = create_app(settings)
    uid = uuid.uuid4().hex[:8]

    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"bank_p11_{uid}@example.com",
                    "password": "Str0ng!Password123",
                    "full_name": "Karim Founder",
                    "organization_name": f"Phase11 Bank Org {uid}",
                },
            )
            assert reg.status_code == 201
            tok = reg.json()["access_token"]
            tenant_id = uuid.UUID(reg.json()["tenant_id"])
            headers = {"Authorization": f"Bearer {tok}"}

            ws_res = await client.post(
                "/api/v1/workspaces",
                headers=headers,
                json={"name": "Corporate Banking Prep"},
            )
            assert ws_res.status_code == 201
            ws_id = ws_res.json()["id"]

            # 1. Retrieve partner adapters and 13-category requirements
            partners_res = await client.get("/api/v1/banking/partners", headers=headers)
            assert partners_res.status_code == 200
            partners = partners_res.json()
            assert len(partners) >= 4
            assert partners[0]["capabilities"]["is_sandbox"] is True
            assert len(partners[0]["requirements"]) >= 13

            # 2. Compute financial projections & edit user assumption
            proj_res = await client.post(
                f"/api/v1/banking/workspaces/{ws_id}/projections",
                headers=headers,
                json={"title": "Year-1 Bank Cashflow Model"},
            )
            assert proj_res.status_code == 200
            proj_id = proj_res.json()["projection_id"]
            assert proj_res.json()["model"]["mathematically_consistent"] is True

            edit_res = await client.patch(
                f"/api/v1/banking/projections/{proj_id}/assumptions",
                headers=headers,
                json={"overrides": {"month_1_revenue_aed": 55_000.0, "monthly_rent_aed": 4_500.0}},
            )
            assert edit_res.status_code == 200
            ed_model = edit_res.json()["model"]
            assert (
                ed_model["assumptions"]["assumption_sources"]["month_1_revenue_aed"]
                == "user_provided"
            )
            assert (
                ed_model["assumptions"]["assumption_sources"]["monthly_payroll_aed"] == "ai_assumed"
            )
            assert ed_model["mathematically_consistent"] is True

            # 3. Run KYB Readiness Assessment + 17-section Business Plan
            ready_res = await client.post(
                f"/api/v1/banking/workspaces/{ws_id}/readiness",
                headers=headers,
                json={
                    "readiness_profile": {
                        "partner_code": "wio_business",
                        "jurisdiction_pathway": "FreeZone",
                        "target_authority": "DIC",
                        "business_sector": "B2B SaaS",
                        "founder_kyc_verified": True,
                        "expected_counterparties": ["GCC Telecom Enterprises"],
                    }
                },
            )
            assert ready_res.status_code == 200, ready_res.text
            pkg = ready_res.json()
            pkg_id = pkg["package_id"]
            assert pkg["hitl_approved"] is False
            assert pkg["readiness_report"]["is_bank_approval_probability"] is False
            assert len(pkg["business_plan"]["sections"]) == 17

            # 4. Download 17-section Business Plan PDF
            pdf_res = await client.get(
                f"/api/v1/banking/workspaces/{ws_id}/business-plan/pdf",
                headers=headers,
            )
            assert pdf_res.status_code == 200
            assert "1. Executive Summary" in (
                PdfReader(io.BytesIO(pdf_res.content)).pages[0].extract_text() or ""
            )

            # 5. Submitting BEFORE HITL approval MUST fail cleanly (403)
            pre_sub = await client.post(
                f"/api/v1/banking/packages/{pkg_id}/submit",
                headers=headers,
                json={"initiate_transaction": False},
            )
            assert pre_sub.status_code == 403

            # 6. Approve HITL + partner integration & verify automated transactions remain blocked
            app_res = await client.post(
                f"/api/v1/banking/packages/{pkg_id}/approve",
                headers=headers,
                json={
                    "authorized_by_user": True,
                    "approved_partner_integration": True,
                    "notes": "Approved sandbox KYB submission.",
                },
            )
            assert app_res.status_code == 200
            assert app_res.json()["hitl_approved"] is True

            tx_attempt = await client.post(
                f"/api/v1/banking/packages/{pkg_id}/submit",
                headers=headers,
                json={"initiate_transaction": True},
            )
            assert tx_attempt.status_code == 403

            sub_res = await client.post(
                f"/api/v1/banking/packages/{pkg_id}/submit",
                headers=headers,
                json={"initiate_transaction": False, "notes": "Submit Wio sandbox KYB package"},
            )
            assert sub_res.status_code == 200
            sub = sub_res.json()
            assert sub["submission"]["is_sandbox"] is True
            assert sub["submission"]["production_api_used"] is False
            assert sub["submission"]["transaction_execution_blocked"] is True

            # Verify sandbox log persisted under tenant RLS
            async with app.state.container.database.tenant_session(tenant_id) as sess:
                log = (
                    await sess.execute(
                        select(BankingIntegrationLog).where(
                            BankingIntegrationLog.tenant_id == tenant_id,
                            BankingIntegrationLog.package_id == uuid.UUID(pkg_id),
                        )
                    )
                ).scalar_one_or_none()
                assert log is not None
                assert log.is_sandbox is True
