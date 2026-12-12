"""Phase 17 Complete End-to-End 19-Step Dubai BizNavigator Integration Test."""

from __future__ import annotations

import io
import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import Environment, Settings
from app.main import create_app


def _e2e_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        MIGRATION_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator_test",
        EXPOSE_AUTH_DEBUG_TOKENS=True,
        EMAIL_VERIFICATION_REQUIRED=False,
        LANGFUSE_ENABLED=False,
        GUARDRAILS_ENABLED=True,
        MEM0_ENABLED=True,
        BANKING_SANDBOX_MODE=True,
    )


@pytest.mark.asyncio
async def test_phase17_complete_19_step_dubai_hq_founder_journey() -> None:
    """Execute all 19 end-to-end steps cleanly across every integrated platform subsystem."""
    settings = _e2e_settings()
    app = create_app(settings)
    uid = uuid.uuid4().hex[:8]

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Founder registers an account
            reg_resp = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"founder_{uid}@nordiccloud.invalid",
                    "password": "StrongPassword!123",
                    "full_name": "Astrid Lindholm",
                    "organization_name": f"NordicCloud Group {uid}",
                },
            )
            assert reg_resp.status_code == 201
            h1 = {"Authorization": f"Bearer {reg_resp.json()['access_token']}"}

            # 2. Founder creates & switches into Dubai Regional HQ organization
            org_resp = await client.post(
                "/api/v1/organizations",
                headers=h1,
                json={"name": f"NordicCloud MENA HQ {uid}", "slug": f"nordic-mena-{uid}"},
            )
            assert org_resp.status_code == 201
            token = org_resp.json()["access_token"]
            tenant_id = org_resp.json()["tenant_id"]
            headers = {"Authorization": f"Bearer {token}"}

            # Verify Mem0 stays isolated if a separate organization exists
            other_reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"other_{uid}@rival.invalid",
                    "password": "StrongPassword!123",
                    "full_name": "Rival Founder",
                    "organization_name": f"Rival Org {uid}",
                },
            )
            assert other_reg.status_code == 201
            other_headers = {"Authorization": f"Bearer {other_reg.json()['access_token']}"}

            # 3. Create business workspace
            ws_resp = await client.post(
                "/api/v1/workspaces",
                headers=headers,
                json={"name": "NordicCloud Regional HQ Dubai"},
            )
            assert ws_resp.status_code == 201
            ws_id = ws_resp.json()["id"]

            # 4. Complete business intake (save & resume verified)
            intake_payload = {
                "proposed_company_name": "NordicCloud MENA Technologies",
                "industry_sector": "Enterprise B2B SaaS & Cloud Infrastructure",
                "business_description": "International SaaS startup establishing Dubai regional HQ serving GCC & EU enterprise clients.",
                "business_activity": "Computer Systems & Software Designing",
                "additional_activities": ["Cloud Hosting & SaaS Support"],
                "revenue_model": "B2B",
                "saas_or_marketplace_model": "saas",
                "target_customers": ["GCC Enterprises", "European Banks"],
                "uae_local_market_required": False,
                "international_trading_required": True,
                "expected_annual_revenue_aed": 1200000,
                "number_of_founders": 2,
                "shareholding_structure": [
                    {
                        "holder_name": "Astrid Lindholm",
                        "holder_type": "individual",
                        "ownership_percentage": 60.0,
                        "nationality": "Sweden",
                    },
                    {
                        "holder_name": "Omar Al Suwaidi",
                        "holder_type": "individual",
                        "ownership_percentage": 40.0,
                        "nationality": "UAE",
                    },
                ],
                "number_of_employees": 6,
                "visa_requirements": 4,
                "office_requirements": "coworking",
                "available_capital_aed": 250000,
                "preferred_setup_budget_aed": 45000,
                "last_saved_step": "review",
            }
            save_intake = await client.put(
                f"/api/v1/licensing/intake/{ws_id}",
                headers=headers,
                json=intake_payload,
            )
            assert save_intake.status_code == 200
            assert save_intake.json()["is_complete"] is True

            # 5. Upload corporate/KYC document & confirm human verification (zero KYC inference)
            up_resp = await client.post(
                f"/api/v1/registration/workspaces/{ws_id}/documents",
                headers=headers,
                files={
                    "file": (
                        "founder_passport_summary.txt",
                        io.BytesIO(
                            b"Full Name: Astrid Lindholm\nNationality: Sweden\nPassport: A12345678"
                        ),
                        "text/plain",
                    )
                },
            )
            assert up_resp.status_code == 201
            doc_id = up_resp.json()["document_id"]
            # Check raw passport never leaks in extraction summary
            assert "A12345678" not in str(up_resp.json())

            ver_resp = await client.post(
                f"/api/v1/registration/documents/{doc_id}/verify",
                headers=headers,
                json={
                    "confirmed_fields": {"full_name": "Astrid Lindholm", "nationality": "Sweden"},
                    "verified": True,
                    "notes": "Verified founder metadata",
                },
            )
            assert ver_resp.status_code == 200

            # 6 & 8. Request licensing recommendation & verify Mainland vs Free Zone matrix
            lic_resp = await client.post(
                f"/api/v1/licensing/workspaces/{ws_id}/analyze",
                headers=headers,
                json={},
            )
            assert lic_resp.status_code == 200
            rec_data = lic_resp.json()
            rec_id = rec_data["recommendation_id"]
            assert rec_data["pathway"] == "FreeZone"
            options = rec_data["report"]["option_evaluations"]
            assert any(o["jurisdiction_type"] == "Mainland_DET" for o in options)
            assert any(o["jurisdiction_type"] == "FreeZone" for o in options)

            # 7. Observe multi-agent orchestrator delegation, VFS artifacts & SSE events
            session_id = f"e2e-hq-{uid}"
            job_resp = await client.post(
                "/api/v1/workflows/jobs",
                headers=headers,
                json={
                    "session_id": session_id,
                    "workflow_type": "dubai_company_setup",
                    "input_payload": {
                        "company_name": "NordicCloud MENA Technologies",
                        "industry_sector": "B2B SaaS",
                        "revenue_model": "Enterprise SaaS",
                        "uae_local_trade": False,
                        "visa_quota_needed": 4,
                        "office_preference": "coworking",
                        "capital_aed": 250000,
                        "founders": [
                            {
                                "full_name": "Astrid Lindholm",
                                "nationality": "Sweden",
                                "is_uae_resident": False,
                                "ownership_percentage": 60.0,
                            },
                            {
                                "full_name": "Omar Al Suwaidi",
                                "nationality": "UAE",
                                "is_uae_resident": True,
                                "ownership_percentage": 40.0,
                            },
                        ],
                    },
                },
            )
            assert job_resp.status_code == 202
            job_id = job_resp.json()["job_id"]

            # Poll/stream workflow job events until Gate 1 HITL pause
            sse_resp = await client.get(
                f"/api/v1/workflows/jobs/{job_id}/events",
                headers=headers,
            )
            assert sse_resp.status_code == 200
            assert "hitl_interrupt" in sse_resp.text

            state1_resp = await client.get(
                f"/api/v1/workflows/sessions/{session_id}/state",
                headers=headers,
            )
            assert state1_resp.status_code == 200
            st1 = state1_resp.json()
            assert "/workspace/licensing_matrix.md" in st1["vfs_files"]

            # 9. Review official regulatory citations
            reg_res = await client.post(
                "/api/v1/regulatory/research",
                headers=headers,
                json={
                    "question": "What licensing and Corporate Tax obligations apply to a B2B SaaS FZ-LLC in Dubai Internet City?",
                    "sector": "B2B SaaS",
                    "jurisdictions": ["DIC", "DET"],
                    "uae_local_trade": False,
                },
            )
            assert reg_res.status_code == 200
            citations = reg_res.json()["verified_citations"]
            assert len(citations) >= 1
            assert all(str(c["url"]).startswith("https://") for c in citations)

            # 10 & 11. Select preferred jurisdiction & Approve Gate 1 (both licensing lock & LangGraph Gate 1)
            dec_resp = await client.post(
                f"/api/v1/licensing/recommendations/{rec_id}/decision",
                headers=headers,
                json={
                    "selected_jurisdiction": rec_data["recommended_authority"],
                    "selected_licence_type": rec_data["licence_type"],
                    "user_decision": "approved",
                    "decision_notes": "Confirmed Dubai Internet City HQ pathway",
                },
            )
            assert dec_resp.status_code == 200
            assert dec_resp.json()["can_proceed_to_registration"] is True

            g1_approve = await client.post(
                f"/api/v1/workflows/sessions/{session_id}/approve",
                headers=headers,
                json={
                    "gate_id": "gate_1_jurisdiction_lock",
                    "gate_type": "jurisdiction_lock",
                    "decision": "approve",
                    "authorized_by_user": True,
                    "selected_pathway": "FreeZone",
                    "selected_authority": "DIC",
                    "decision_notes": "Proceed with DIC HQ",
                },
            )
            assert g1_approve.status_code == 200

            # 12. Generate registration preparation documents & verify Gate 2 execution blocked prior to approval
            prep_resp = await client.post(
                f"/api/v1/registration/workspaces/{ws_id}/prepare",
                headers=headers,
                json={
                    "target_authority": "DIC",
                    "pathway": "FreeZone",
                    "licence_track": "Commercial / Tech",
                    "proposed_company_name": "NordicCloud MENA Technologies",
                    "supporting_document_ids": [doc_id],
                },
            )
            assert prep_resp.status_code == 200
            payload_id = prep_resp.json()["payload_id"]
            assert prep_resp.json()["hitl_approved"] is False

            # Premature execute strictly blocked (403/409) before Gate 2 approval!
            blocked_exec = await client.post(
                f"/api/v1/registration/payloads/{payload_id}/execute",
                headers=headers,
                json={"attempt_automated_payment": False, "confirmation_notes": "Too early"},
            )
            assert blocked_exec.status_code in {403, 409}

            # 13 & 14. Banking readiness assessment, 17-section business plan & 12-month financial adjustment
            bank_resp = await client.post(
                f"/api/v1/banking/workspaces/{ws_id}/readiness",
                headers=headers,
                json={
                    "readiness_profile": {
                        "partner_code": "wio_business",
                        "jurisdiction_pathway": "FreeZone",
                        "target_authority": "DIC",
                        "licence_category": "Technology",
                        "business_sector": "B2B SaaS",
                        "founder_kyc_verified": True,
                        "incorporation_docs_ready": True,
                        "moa_and_share_register_ready": True,
                        "ubo_declaration_verified": True,
                        "proof_of_address_available": True,
                        "source_of_funds_documented": True,
                        "financial_projections_complete": True,
                        "compliance_checklist_ready": True,
                        "capital_aed": 250000,
                    },
                    "source_of_funds_notes": "Audited Nordic SaaS parent company equity capitalization.",
                },
            )
            assert bank_resp.status_code == 200
            bank_pkg = bank_resp.json()
            assert bank_pkg["readiness_report"]["is_bank_approval_probability"] is False
            assert len(bank_pkg["business_plan"]["sections"]) == 17
            proj_id = bank_pkg["projection_id"]

            adj_resp = await client.patch(
                f"/api/v1/banking/projections/{proj_id}/assumptions",
                headers=headers,
                json={"overrides": {"month_1_revenue_aed": 45000}},
            )
            assert adj_resp.status_code == 200
            assert (
                adj_resp.json()["model"]["assumptions"]["assumption_sources"]["month_1_revenue_aed"]
                == "user_provided"
            )

            # 15. Run 6-domain Compliance Engine Assessment
            comp_resp = await client.post(
                f"/api/v1/compliance/workspaces/{ws_id}/assess",
                headers=headers,
                json={
                    "profile": {
                        "legal_structure": "FreeZone FZ-LLC",
                        "jurisdiction": "DIC",
                        "business_activities": ["B2B Software / SaaS"],
                        "expected_annual_revenue_aed": 1200000,
                        "estimated_taxable_income_aed": 450000,
                        "has_qualifying_freezone_substance": False,
                        "has_audited_financial_statements": False,
                    },
                    "regenerate_calendar": True,
                },
            )
            assert comp_resp.status_code == 200
            assert comp_resp.json()["report"]["vat"]["status"] == "MANDATORY_REGISTRATION"

            # 16. Verify workflow package, Mem0 isolation & VFS artifacts prior to Gate 2 approval
            state2_resp = await client.get(
                f"/api/v1/workflows/sessions/{session_id}/state",
                headers=headers,
            )
            assert state2_resp.status_code == 200
            st2 = state2_resp.json()
            assert len(st2.get("vfs_files") or {}) >= 6

            await client.put(
                "/api/v1/memory/consent",
                headers=headers,
                json={"category": "business", "granted": True, "retention_days": 180},
            )
            mem_add = await client.post(
                "/api/v1/memory/records",
                headers=headers,
                json={
                    "category": "business",
                    "workspace_id": ws_id,
                    "content": "NordicCloud MENA prefers coworking flexi-desk in Dubai Internet City.",
                },
            )
            assert mem_add.status_code == 201
            rival_mem = await client.get(
                "/api/v1/memory/records",
                headers=other_headers,
                params={"query": "NordicCloud MENA coworking", "category": "business"},
            )
            assert rival_mem.status_code == 200
            assert all("NordicCloud" not in str(m) for m in rival_mem.json().get("records", []))

            # 17. Approve second HITL gate (Registration Payload Gate 2 + Workflow Gate 2)
            ap2_resp = await client.post(
                f"/api/v1/registration/payloads/{payload_id}/approve",
                headers=headers,
                json={"authorized_by_user": True, "notes": "Gate 2 approved cleanly"},
            )
            assert ap2_resp.status_code == 200
            assert ap2_resp.json()["hitl_approved"] is True

            exec2_resp = await client.post(
                f"/api/v1/registration/payloads/{payload_id}/execute",
                headers=headers,
                json={
                    "attempt_automated_payment": False,
                    "confirmation_notes": "Export finalized pack",
                },
            )
            assert exec2_resp.status_code == 200
            assert exec2_resp.json()["payment_execution_blocked"] is True

            g2_approve = await client.post(
                f"/api/v1/workflows/sessions/{session_id}/approve",
                headers=headers,
                json={
                    "gate_id": "gate_2_submission_signoff",
                    "gate_type": "submission_signoff",
                    "decision": "approve",
                    "authorized_by_user": True,
                    "decision_notes": "Generate final artifacts",
                },
            )
            assert g2_approve.status_code == 200

            final_state = await client.get(
                f"/api/v1/workflows/sessions/{session_id}/state",
                headers=headers,
            )
            assert final_state.status_code == 200
            assert final_state.json().get("phase") == "COMPLETED"
            assert final_state.json().get("tenant_id") == tenant_id

            # 18. Download generated artifacts (DOCX, PDF, Markdown & 17-Section Business Plan PDF)
            for fmt in ("docx", "pdf", "markdown"):
                dl = await client.get(
                    f"/api/v1/registration/payloads/{payload_id}/download/{fmt}",
                    headers=headers,
                )
                assert dl.status_code == 200
                assert len(dl.content) > 100

            bp_pdf = await client.get(
                f"/api/v1/banking/workspaces/{ws_id}/business-plan/pdf",
                headers=headers,
            )
            assert bp_pdf.status_code == 200
            assert bp_pdf.content[:4] == b"%PDF"

            # 19. Activate & verify regulatory monitoring + alert lifecycle (baseline v1 -> update v2)
            sources_resp = await client.get("/api/v1/regulatory/sources", headers=headers)
            assert sources_resp.status_code == 200
            fta_key = next(
                (s["source_key"] for s in sources_resp.json() if "tax.gov.ae" in s["domain"]),
                "dubai_det_portal",
            )
            await client.post(
                "/api/v1/regulatory/monitor/run",
                headers=headers,
                json={
                    "source_keys": [fta_key],
                    "snapshot_override_title": f"FTA Corporate Tax & VAT Notice v1 {uid}",
                    "snapshot_override_text": (
                        f"Baseline UAE Corporate Tax & VAT registration deadline schedule ({uid})."
                    ),
                },
            )
            mon_resp = await client.post(
                "/api/v1/regulatory/monitor/run",
                headers=headers,
                json={
                    "source_keys": [fta_key],
                    "snapshot_override_title": f"FTA Corporate Tax & VAT Notice v2 {uid}",
                    "snapshot_override_text": (
                        f"Updated UAE Corporate Tax & VAT compliance fee and deadline rule ({uid})."
                    ),
                },
            )
            assert mon_resp.status_code == 200
            alerts_resp = await client.get(
                f"/api/v1/regulatory/alerts?workspace_id={ws_id}",
                headers=headers,
            )
            assert alerts_resp.status_code == 200
            alerts = alerts_resp.json()
            assert len(alerts) >= 1
            assert alerts[0]["preserves_approved_payloads"] is True
