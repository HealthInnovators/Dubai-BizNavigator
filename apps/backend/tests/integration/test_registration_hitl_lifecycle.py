"""Integration tests for Phase 10 KYC upload/extraction, verification & HITL execution gate."""

from __future__ import annotations

import io
import uuid

import httpx
import pytest
from docx import Document as DocxDocument
from pypdf import PdfReader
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


def _make_passport_docx(full_name: str, nationality: str | None) -> bytes:
    doc = DocxDocument()
    doc.add_paragraph("Passport Document Verification Copy")
    doc.add_paragraph(f"Full Name: {full_name}")
    if nationality:
        doc.add_paragraph(f"Nationality: {nationality}")
    doc.add_paragraph("Passport Number: X12349876")
    doc.add_paragraph("Date of Expiry: 2030-05-01")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.mark.asyncio
async def test_phase10_document_extraction_verification_hitl_approval_and_payment_block() -> None:
    """Verify upload -> zero-inference -> human verify -> prepare -> HITL approve -> export/download."""
    settings = _integration_settings()
    app = create_app(settings)
    uid = uuid.uuid4().hex[:8]

    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"reg_p10_{uid}@example.com",
                    "password": "Str0ng!Password123",
                    "full_name": "Layla Founder",
                    "organization_name": f"Phase10 Org {uid}",
                },
            )
            assert reg.status_code == 201
            tok = reg.json()["access_token"]
            tenant_id = uuid.UUID(reg.json()["tenant_id"])
            headers = {"Authorization": f"Bearer {tok}"}

            # Second tenant for RLS isolation checks
            reg2 = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"other_p10_{uid}@example.com",
                    "password": "Str0ng!Password123",
                    "full_name": "Other Tenant",
                    "organization_name": f"Other P10 Org {uid}",
                },
            )
            assert reg2.status_code == 201
            other_headers = {"Authorization": f"Bearer {reg2.json()['access_token']}"}

            ws_res = await client.post(
                "/api/v1/workspaces",
                headers=headers,
                json={"name": "DIC Tech Registration"},
            )
            assert ws_res.status_code == 201
            ws_id = ws_res.json()["id"]

            # 1. Upload incomplete DOCX passport (nationality omitted -> never inferred!)
            docx_bytes = _make_passport_docx("Layla Al-Rashid", nationality=None)
            up_res = await client.post(
                f"/api/v1/registration/workspaces/{ws_id}/documents",
                headers=headers,
                files={
                    "file": (
                        "layla_passport.docx",
                        docx_bytes,
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                },
            )
            assert up_res.status_code == 201, up_res.text
            up_json = up_res.json()
            doc_id = up_json["document_id"]
            assert up_json["is_sensitive_kyc"] is True
            assert up_json["human_verified"] is False
            assert up_json["extraction"]["classification"] == "passport"
            assert "nationality" in up_json["extraction"]["missing_fields"]
            assert "X12349876" not in str(up_json)

            # 2. Human verifies and supplies missing nationality explicitly
            ver_res = await client.post(
                f"/api/v1/registration/documents/{doc_id}/verify",
                headers=headers,
                json={
                    "confirmed_fields": {"nationality": "United Kingdom"},
                    "verified": True,
                    "notes": "Verified original passport biodata page.",
                },
            )
            assert ver_res.status_code == 200
            assert ver_res.json()["human_verified"] is True

            # 3. Prepare complete registration payload & forms
            prep_res = await client.post(
                f"/api/v1/registration/workspaces/{ws_id}/prepare",
                headers=headers,
                json={
                    "target_authority": "DIC",
                    "pathway": "FreeZone",
                    "licence_track": "Standard",
                    "proposed_company_name": "DesertCloud AI",
                    "trade_name_candidates": [
                        "DesertCloud AI",
                        "DesertCloud Technologies",
                        "DesertCloud MENA",
                    ],
                    "supporting_document_ids": [doc_id],
                },
            )
            assert prep_res.status_code == 200, prep_res.text
            prep = prep_res.json()
            payload_id = prep["payload_id"]
            assert prep["target_authority"] == "DIC"
            assert prep["hitl_approved"] is False
            assert prep["payment_execution_blocked"] is True
            assert prep["authority_capabilities"]["live_government_api_available"] is False
            assert prep["complete_payload"]["founders"][0]["nationality"] == "United Kingdom"
            assert (
                prep["generated_forms"]["trade_name_reservation_form"]["primary_name"]
                == "DesertCloud AI"
            )

            # 4. Executing BEFORE explicit HITL approval MUST fail cleanly (403 HITL_APPROVAL_REQUIRED)
            premature = await client.post(
                f"/api/v1/registration/payloads/{payload_id}/execute",
                headers=headers,
                json={"attempt_automated_payment": False},
            )
            assert premature.status_code == 403

            # 5. Grant explicit HITL Gate 2 approval
            app_res = await client.post(
                f"/api/v1/registration/payloads/{payload_id}/approve",
                headers=headers,
                json={
                    "authorized_by_user": True,
                    "notes": "Founder verified all DIC registration forms.",
                },
            )
            assert app_res.status_code == 200
            assert app_res.json()["hitl_approved"] is True

            # 6. Automated government fee payment MUST ALWAYS be blocked even after HITL approval
            pay_attempt = await client.post(
                f"/api/v1/registration/payloads/{payload_id}/execute",
                headers=headers,
                json={"attempt_automated_payment": True},
            )
            assert pay_attempt.status_code == 403

            # 7. Authorized export execution succeeds & downloads DOCX / PDF / MD cleanly
            exec_res = await client.post(
                f"/api/v1/registration/payloads/{payload_id}/execute",
                headers=headers,
                json={"attempt_automated_payment": False},
            )
            assert exec_res.status_code == 200
            ex = exec_res.json()
            assert ex["hitl_verified_at_execution"] is True
            assert ex["payment_execution_blocked"] is True
            assert ex["submission_mode"] == "preparation_export_only"

            dl_pdf = await client.get(
                f"/api/v1/registration/payloads/{payload_id}/download/pdf",
                headers=headers,
            )
            assert dl_pdf.status_code == 200
            assert "DesertCloud AI" in (
                PdfReader(io.BytesIO(dl_pdf.content)).pages[0].extract_text() or ""
            )

            dl_docx = await client.get(
                f"/api/v1/registration/payloads/{payload_id}/download/docx",
                headers=headers,
            )
            assert dl_docx.status_code == 200
            assert any(
                "DesertCloud AI" in p.text
                for p in DocxDocument(io.BytesIO(dl_docx.content)).paragraphs
            )

            # Cross-tenant user MUST NOT access tenant 1's registration payload
            cross_res = await client.get(
                f"/api/v1/registration/payloads/{payload_id}",
                headers=other_headers,
            )
            assert cross_res.status_code == 404

            # Immutable AuditLogs captured approval & export events
            async with app.state.container.database.tenant_session(tenant_id) as sess:
                logs = (
                    (
                        await sess.execute(
                            select(AuditLog).where(
                                AuditLog.tenant_id == tenant_id,
                                AuditLog.resource_id == payload_id,
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                actions = {log.action for log in logs}
                assert "registration_payload_hitl_approved" in actions
                assert "registration_preparation_exported" in actions
