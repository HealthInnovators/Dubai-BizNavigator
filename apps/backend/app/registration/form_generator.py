"""Generate structured UAE registration forms and downloadable DOCX/PDF/Markdown packages."""

from __future__ import annotations

import io
from typing import Any

from docx import Document as DocxDocument
from pydantic import BaseModel, Field

from app.registration.adapters import get_authority_adapter
from app.registration.schemas import RegistrationPayload


class GeneratedFormPackage(BaseModel):
    """Complete Phase 10 Section 5 registration form & checklist outputs."""

    target_authority: str
    trade_name_reservation_form: dict[str, Any] = Field(default_factory=dict)
    initial_approval_application: dict[str, Any] = Field(default_factory=dict)
    shareholding_and_ubo_declaration: dict[str, Any] = Field(default_factory=dict)
    moa_preparation_data: dict[str, Any] = Field(default_factory=dict)
    registration_checklist: list[str] = Field(default_factory=list)
    downloadable_files: dict[str, str] = Field(default_factory=dict)
    submission_notice: str = (
        "Preparation/export dossier only. Explicit HITL authorization required prior to portal upload; "
        "government fee payments MUST NEVER execute automatically."
    )


def build_registration_form_package(payload: RegistrationPayload) -> GeneratedFormPackage:
    """Assemble trade name, initial approval, shareholding/UBO, MOA, and checklist outputs."""
    adapter = get_authority_adapter(payload.target_authority)
    validation = adapter.validate_payload(payload)
    docs_needed = adapter.document_requirements(payload)

    trade_form = {
        "form_type": "UAE Trade Name Reservation Request",
        "authority": adapter.authority_name,
        "portal_url": adapter.portal_url,
        "primary_name": payload.trade_name.proposed_company_name,
        "ranked_candidates": payload.trade_name.candidates,
        "legal_form_suffix": payload.trade_name.legal_form_suffix,
        "arabic_transliteration_required": payload.trade_name.arabic_transliteration_required,
        "restricted_words_checked": payload.trade_name.restricted_words_checked,
    }

    init_form = {
        "form_type": "Initial Approval Application Dossier",
        "authority_code": adapter.authority_code,
        "pathway": payload.pathway,
        "licence_category": payload.licence_category,
        "licence_track": payload.licence_track,
        "activities": [a.model_dump(mode="json") for a in payload.activities],
        "registered_office": payload.initial_approval.registered_office_requirement,
        "ejari_or_facility_ref": payload.initial_approval.ejari_or_facility_ref,
        "automated_fee_payment_blocked": True,
    }

    share_ubo_form = {
        "form_type": "Shareholding & UBO Declaration (Cabinet Resolution 109/2023)",
        "entity_name": payload.trade_name.proposed_company_name,
        "total_equity_percentage": round(
            sum(s.ownership_percentage for s in payload.shareholders), 2
        ),
        "shareholders": [s.model_dump(mode="json") for s in payload.shareholders],
        "ubo_declarations": [u.model_dump(mode="json") for u in payload.ubo_declarations],
    }

    moa_form = {
        "form_type": "Memorandum of Association / Articles Preparation Sheet",
        "authority": adapter.authority_name,
        **payload.moa_parameters.model_dump(mode="json"),
        "founders": [f.model_dump(mode="json") for f in payload.founders],
    }

    checklist = [
        f"[{'x' if not validation.errors else ' '}] Equity allocation & UBO declaration verified (100% total)",
        f"[{'x' if not payload.missing_fields else ' '}] Identity & KYC metadata verified (no inferred fields)",
        *[f"[ ] Upload & attach: {doc}" for doc in docs_needed],
        f"[ ] Founder review & explicit HITL Gate 2 authorization prior to submission on {adapter.portal_url}",
        "[ ] Direct founder checkout of official government fees on authority portal (never automated)",
    ]

    checklist_md = (
        f"# {adapter.authority_name} — Registration Dossier & Checklist\n\n"
        f"**Company:** {payload.trade_name.proposed_company_name} | "
        f"**Legal Form:** {payload.entity_legal_form} | **Track:** {payload.licence_track}\n\n"
        "## Checklist\n"
        + "\n".join(f"- {line}" for line in checklist)
        + "\n\n> Notice: Government fee payments must never be executed automatically.\n"
    )

    return GeneratedFormPackage(
        target_authority=adapter.authority_code,
        trade_name_reservation_form=trade_form,
        initial_approval_application=init_form,
        shareholding_and_ubo_declaration=share_ubo_form,
        moa_preparation_data=moa_form,
        registration_checklist=checklist,
        downloadable_files={
            "registration_checklist.md": checklist_md,
            "registration_dossier.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "registration_summary.pdf": "application/pdf",
        },
    )


def render_registration_docx_bytes(
    payload: RegistrationPayload, package: GeneratedFormPackage
) -> bytes:
    """Render a downloadable DOCX dossier covering Trade Name, Initial Approval, UBO, MOA & Checklist."""
    doc = DocxDocument()
    doc.add_heading(
        f"UAE Corporate Registration Dossier — {payload.trade_name.proposed_company_name}", level=0
    )
    doc.add_paragraph(
        f"Target Authority: {payload.target_authority} ({payload.pathway}) | Legal Form: {payload.entity_legal_form}"
    )
    doc.add_paragraph(package.submission_notice)

    doc.add_heading("1. Trade Name Reservation Candidates", level=1)
    for idx, name in enumerate(payload.trade_name.candidates, 1):
        doc.add_paragraph(f"{idx}. {name} ({payload.trade_name.legal_form_suffix})")

    doc.add_heading("2. Business Activities", level=1)
    for act in payload.activities:
        doc.add_paragraph(f"{act.code} — {act.title} ({act.authority})")

    doc.add_heading("3. Shareholders & UBO Declaration (Res. 109/2023)", level=1)
    for sh in payload.shareholders:
        doc.add_paragraph(
            f"{sh.holder_name} ({sh.holder_type}, {sh.nationality_or_jurisdiction or 'Pending'}): "
            f"{sh.ownership_percentage:.2f}% | UBO={sh.is_ubo}"
        )

    doc.add_heading("4. MOA Parameters", level=1)
    moa = payload.moa_parameters
    doc.add_paragraph(
        f"Capital: AED {moa.share_capital_aed:,.0f} ({moa.total_shares} shares @ AED {moa.share_par_value_aed:,.0f}); "
        f"Management: {moa.management_structure}; Notarization: {moa.notarization_method}"
    )

    doc.add_heading("5. Registration Checklist", level=1)
    for item in package.registration_checklist:
        doc.add_paragraph(item)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def render_summary_pdf_bytes(payload: RegistrationPayload, package: GeneratedFormPackage) -> bytes:
    """Render a clean standards-compliant single-page PDF summary using pure PDF 1.4 primitives."""
    lines = [
        f"Dubai BizNavigator Registration Dossier - {payload.trade_name.proposed_company_name}",
        f"Authority: {payload.target_authority} ({payload.pathway}) | Track: {payload.licence_track}",
        f"Legal Form: {payload.entity_legal_form} | HITL Approved: {payload.hitl_approved}",
        f"Trade Names: {', '.join(payload.trade_name.candidates[:3])}",
        f"Activities: {', '.join(a.code for a in payload.activities)}",
        f"Shareholders: {len(payload.shareholders)} | UBOs: {len(payload.ubo_declarations)}",
        "Payment Guard: Automated government fee payment strictly blocked.",
        f"Checklist Items: {len(package.registration_checklist)}",
    ]
    escaped = [line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in lines]
    text_ops = ["BT", "/F1 11 Tf", "50 750 Td", "16 TL"]
    for idx, line in enumerate(escaped):
        if idx == 0:
            text_ops.append(f"({line}) Tj")
        else:
            text_ops.append(f"T* ({line}) Tj")
    text_ops.append("ET")
    stream_data = "\n".join(text_ops).encode("latin-1", errors="replace")

    objects: list[bytes] = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        (
            f"5 0 obj << /Length {len(stream_data)} >> stream\n".encode("ascii")
            + stream_data
            + b"\nendstream endobj\n"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(pdf)
