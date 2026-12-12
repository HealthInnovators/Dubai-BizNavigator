"""Unit tests for Phase 10 PDF/DOCX/OCR extraction, zero-inference KYC, adapters & form generation."""

from __future__ import annotations

import io

from docx import Document as DocxDocument
from PIL import Image
from pypdf import PdfReader

from app.registration.adapters import (
    DETAdapter,
    DIFCAdapter,
    DMCCAdapter,
    DubaiInternetCityAdapter,
    get_authority_adapter,
)
from app.registration.document_processor import extract_document_text_and_fields
from app.registration.form_generator import (
    build_registration_form_package,
    render_registration_docx_bytes,
    render_summary_pdf_bytes,
)
from app.registration.schemas import (
    BusinessActivity,
    FounderProfile,
    InitialApprovalRequest,
    MOAParameters,
    PassportMetadata,
    RegistrationPayload,
    Shareholder,
    TradeNameRequest,
    UBODeclaration,
)


def _sample_text_pdf_bytes(text_lines: list[str]) -> bytes:
    """Create a real text-bearing PDF 1.4 binary for deterministic pypdf extraction tests."""
    escaped = [
        ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for ln in text_lines
    ]
    ops = ["BT", "/F1 11 Tf", "50 750 Td", "16 TL"]
    for i, ln in enumerate(escaped):
        ops.append(f"({ln}) Tj" if i == 0 else f"T* ({ln}) Tj")
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        f"5 0 obj << /Length {len(stream)} >> stream\n".encode("ascii")
        + stream
        + b"\nendstream endobj\n",
    ]
    buf = bytearray(b"%PDF-1.4\n")
    offs = [0]
    for obj in objs:
        offs.append(len(buf))
        buf.extend(obj)
    xref = len(buf)
    buf.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for o in offs[1:]:
        buf.extend(f"{o:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(buf)


def test_pdf_docx_and_ocr_extraction_never_infers_missing_identity() -> None:
    """PDF & DOCX extract explicit fields masked cleanly; missing KYC fields are never fabricated."""
    # 1. Partial DOCX passport document (missing nationality -> MUST be reported, NEVER guessed)
    doc = DocxDocument()
    doc.add_paragraph("Passport Copy")
    doc.add_paragraph("Full Name: Tariq Al Mansoor")
    doc.add_paragraph("Passport Number: P98765432")
    doc.add_paragraph("Email: tariq.mansoor@example.ae")
    docx_buf = io.BytesIO()
    doc.save(docx_buf)

    res_docx = extract_document_text_and_fields(
        file_name="passport_tariq.docx",
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        data=docx_buf.getvalue(),
    )
    assert res_docx.parser_used == "python_docx"
    assert res_docx.classification == "passport"
    assert res_docx.extracted_fields_redacted["full_name"] == "Tariq Al Mansoor"
    assert res_docx.extracted_fields_redacted["masked_passport_number"] == "*****5432"
    assert "P98765432" not in str(res_docx.extracted_fields_redacted)
    assert "nationality" in res_docx.missing_fields
    assert "expiry_date" in res_docx.missing_fields
    assert res_docx.never_inferred is True
    assert res_docx.requires_human_verification is True
    assert 0.0 < res_docx.confidence_score < 1.0

    # 2. Complete PDF passport text extraction via pypdf
    pdf_bytes = _sample_text_pdf_bytes(
        [
            "Passport Document",
            "Full Name: Elena Rostova",
            "Nationality: Estonia",
            "Passport Number: AB1234567",
            "Date of Expiry: 2029-10-15",
        ]
    )
    res_pdf = extract_document_text_and_fields(
        file_name="elena_passport.pdf",
        content_type="application/pdf",
        data=pdf_bytes,
    )
    assert res_pdf.parser_used == "pypdf_text"
    assert res_pdf.classification == "passport"
    assert res_pdf.missing_fields == []
    assert res_pdf.extracted_fields_redacted["nationality"] == "Estonia"
    assert res_pdf.extracted_fields_redacted["masked_passport_number"] == "*****4567"
    assert res_pdf.confidence_score >= 0.9

    # 3. Scanned PNG image fallback: flags manual verification cleanly when Tesseract unavailable
    img = Image.new("RGB", (200, 100), color="white")
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")
    res_img = extract_document_text_and_fields(
        file_name="scanned_ejari.png",
        content_type="image/png",
        data=img_buf.getvalue(),
    )
    assert res_img.classification == "ejari_lease"
    assert res_img.requires_human_verification is True
    assert "ejari_contract_number" in res_img.missing_fields


def test_authority_adapters_validation_and_honest_api_capabilities() -> None:
    """DET, DMCC, DIFC, and DIC adapters validate authority rules without fake government APIs."""
    for code, cls in (
        ("DET", DETAdapter),
        ("DMCC", DMCCAdapter),
        ("DIFC", DIFCAdapter),
        ("DIC", DubaiInternetCityAdapter),
    ):
        adapter = get_authority_adapter(code)
        assert isinstance(adapter, cls)
        caps = adapter.submission_capabilities()
        assert caps["live_government_api_available"] is False
        assert caps["submission_mode"] == "preparation_export_only"
        assert caps["automated_fee_payment_allowed"] is False

    # Build a valid DIC payload and confirm DMCC min share capital validation rule catches AED 10k
    founder = FounderProfile(
        full_name="Elena Rostova",
        nationality="Estonia",
        ownership_percentage=100.0,
        passport_metadata=PassportMetadata(
            nationality="Estonia",
            expiry_date="2029-10-15",
            masked_passport_number="*****4567",
            s3_document_id="doc-1",
            human_verified=True,
        ),
    )
    shareholder = Shareholder(
        holder_name="Elena Rostova",
        nationality_or_jurisdiction="Estonia",
        ownership_percentage=100.0,
        share_count=100,
        supporting_document_id="doc-1",
        is_ubo=True,
    )
    ubo = UBODeclaration(
        ubo_name="Elena Rostova",
        nationality="Estonia",
        ownership_percentage=100.0,
        human_verified=True,
    )
    act = BusinessActivity(code="6201-01", authority="DMCC", title="Software Systems")
    bad_dmcc = RegistrationPayload(
        target_authority="DMCC",
        pathway="FreeZone",
        entity_legal_form="DMCC FZCO",
        licence_category="Technology",
        licence_track="Standard",
        trade_name=TradeNameRequest(
            proposed_company_name="CloudOps MENA",
            candidates=["CloudOps MENA", "CloudOps Tech", "CloudOps Solutions"],
            legal_form_suffix="FZCO",
        ),
        initial_approval=InitialApprovalRequest(
            target_authority="DMCC",
            licence_category="Technology",
            licence_track="Standard",
            proposed_company_name="CloudOps MENA",
            activities=[act],
            founders=[founder],
            shareholders=[shareholder],
            registered_office_requirement="JLT Flexi-Desk",
        ),
        moa_parameters=MOAParameters(
            entity_legal_form="DMCC FZCO",
            share_capital_aed=10_000.0,
        ),
        founders=[founder],
        shareholders=[shareholder],
        ubo_declarations=[ubo],
        activities=[act],
        supporting_document_ids=["doc-1"],
    )
    dmcc_res = DMCCAdapter().validate_payload(bad_dmcc)
    assert dmcc_res.valid is False
    assert any("50,000" in err for err in dmcc_res.errors)

    # Generate downloadable DOCX & PDF artifacts and verify binary parsers read them cleanly
    dic_payload = bad_dmcc.model_copy(update={"target_authority": "DIC"})
    forms = build_registration_form_package(dic_payload)
    assert forms.trade_name_reservation_form["primary_name"] == "CloudOps MENA"
    assert forms.initial_approval_application["automated_fee_payment_blocked"] is True
    assert forms.shareholding_and_ubo_declaration["total_equity_percentage"] == 100.0

    docx_out = render_registration_docx_bytes(dic_payload, forms)
    parsed_docx = DocxDocument(io.BytesIO(docx_out))
    assert any("CloudOps MENA" in p.text for p in parsed_docx.paragraphs)

    pdf_out = render_summary_pdf_bytes(dic_payload, forms)
    parsed_pdf = PdfReader(io.BytesIO(pdf_out))
    assert len(parsed_pdf.pages) == 1
    assert "CloudOps MENA" in (parsed_pdf.pages[0].extract_text() or "")
