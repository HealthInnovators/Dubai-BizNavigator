"""PDF, DOCX, and scanned-image OCR extraction, document classification, & PII masking."""

from __future__ import annotations

import io
import re
import zipfile
from typing import Literal

from docx import Document as DocxDocument
from PIL import Image
from pydantic import BaseModel, Field
from pypdf import PdfReader

from app.core.exceptions import ValidationError
from app.core.logging import get_logger

logger = get_logger("biznavigator.registration.document_processor")

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 50
MAX_DOCX_UNCOMPRESSED_BYTES = 25 * 1024 * 1024
ALLOWED_UPLOAD_CONTENT_TYPES: frozenset[str] = frozenset(
    {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "image/png",
        "image/jpeg",
        "image/webp",
        "image/tiff",
        "text/plain",
    }
)


def validate_upload_content_type(content_type: str | None) -> str:
    """Validate uploaded media type against the strict allowlist."""
    media_type = (content_type or "").split(";", 1)[0].strip().lower()
    if media_type not in ALLOWED_UPLOAD_CONTENT_TYPES:
        raise ValidationError(
            f"Unsupported upload content type: {media_type or 'unknown'}.",
            status_code=415,
        )
    return media_type


DocumentClass = Literal[
    "passport",
    "emirates_id",
    "uae_visa",
    "trade_name_certificate",
    "ejari_lease",
    "moa_draft",
    "utility_bill",
    "other",
]

_PASSPORT_NO_RE = re.compile(
    r"(?:passport\s*(?:no\.?|number|#)\s*[:\-]?\s*|passport\s*[:\-]\s*)(?=[A-Z0-9]*\d)([A-Z0-9]{6,12})\b",
    re.IGNORECASE,
)
_EID_RE = re.compile(r"\b(784-\d{4}-\d{7}-\d)\b")
_NAME_RE = re.compile(
    r"(?:full\s*name|name|holder|surname\s*&\s*given\s*names)\s*[:\-]\s*([A-Za-z][A-Za-z .'-]{2,80})",
    re.IGNORECASE,
)
_NATIONALITY_RE = re.compile(
    r"(?:nationality|citizenship|issuing\s*country)\s*[:\-]\s*([A-Za-z ]{2,50})", re.IGNORECASE
)
_EXPIRY_RE = re.compile(
    r"(?:date\s*of\s*expiry|expiry\s*date|valid\s*until)\s*[:\-]?\s*(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)")
_PHONE_RE = re.compile(
    r"(?:\+\d[\d\-\s]{7,15}\d|(?:tel|phone|mobile)\s*[:\-]\s*\+?\d[\d\-\s]{7,15}\d)",
    re.IGNORECASE,
)
_EJARI_RE = re.compile(
    r"(?:ejari\s*(?:contract)?\s*(?:no|number|#)?\s*[:\-]?\s*)([A-Z0-9\-/]{5,30})", re.IGNORECASE
)
_ACTIVITY_CODE_RE = re.compile(
    r"\b(?:ISIC4?\s*|Activity\s*(?:Code)?\s*[:#-]?\s*)(\d{4,7}(?:-\d{2})?)\b", re.IGNORECASE
)
_COMPANY_RE = re.compile(
    r"(?:company\s*name|trade\s*name|proposed\s*name)\s*[:\-]\s*([A-Za-z0-9 &.,'-]{3,100})",
    re.IGNORECASE,
)


def mask_sensitive_identifier(raw_value: str) -> str:
    """Mask raw passport/Emirates ID strings leaving only trailing 4 characters for verification."""
    cleaned = raw_value.strip()
    if len(cleaned) <= 4:
        return "****"
    return f"{'*' * max(4, len(cleaned) - 4)}{cleaned[-4:]}"


def mask_email(email: str) -> str:
    """Mask email local-part while preserving domain traceability."""
    if "@" not in email:
        return "[REDACTED_EMAIL]"
    local, dom = email.split("@", 1)
    prefix = local[:2] if len(local) >= 2 else "*"
    return f"{prefix}***@{dom}"


def mask_phone(phone: str) -> str:
    """Mask telephone number preserving country/area hint and last 3 digits."""
    digits = re.sub(r"\s+", "", phone)
    if len(digits) <= 4:
        return "***"
    return f"{digits[:3]}****{digits[-3:]}"


class DocumentExtractionResult(BaseModel):
    """Structured extraction output enforcing strict zero-inference on identity fields."""

    file_name: str
    content_type: str
    parser_used: str
    classification: DocumentClass
    extracted_text_length: int
    extracted_fields_redacted: dict[str, object] = Field(default_factory=dict)
    missing_fields: list[str] = Field(default_factory=list)
    confidence_score: float = Field(ge=0.0, le=1.0)
    requires_human_verification: bool = True
    ocr_status: str = "not_required"
    never_inferred: bool = True


def classify_document(*, file_name: str, text: str) -> DocumentClass:
    """Classify uploaded document cleanly across KYC, lease, and formation types."""
    combined = f"{file_name} {text}".lower()
    if any(k in combined for k in ("passport", "p<", "issuing country", "date of expiry")):
        return "passport"
    if any(k in combined for k in ("emirates id", "784-", "resident identity card")):
        return "emirates_id"
    if any(k in combined for k in ("ejari", "tenancy contract", "rera", "landlord")):
        return "ejari_lease"
    if any(k in combined for k in ("memorandum of association", "moa", "articles of association")):
        return "moa_draft"
    if any(k in combined for k in ("trade name", "initial approval", "name reservation")):
        return "trade_name_certificate"
    if any(k in combined for k in ("residence visa", "entry permit", "uid number")):
        return "uae_visa"
    if any(k in combined for k in ("dewa", "utility bill", "proof of address")):
        return "utility_bill"
    return "other"


def _extract_pdf_text(data: bytes) -> tuple[str, str]:
    reader = PdfReader(io.BytesIO(data))
    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValidationError(
            f"PDF exceeds maximum allowed page count of {MAX_PDF_PAGES} pages.",
            status_code=422,
        )
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    text = "\n".join(p for p in pages if p).strip()
    if text:
        return text, "pypdf_text"
    return "", "pypdf_empty_scanned_pdf"


def _verify_docx_uncompressed_limit(data: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            declared_total = 0
            actual_total = 0
            for info in zf.infolist():
                declared_total += max(0, info.file_size)
                if declared_total > MAX_DOCX_UNCOMPRESSED_BYTES:
                    raise ValidationError(
                        f"DOCX uncompressed size exceeds maximum of {MAX_DOCX_UNCOMPRESSED_BYTES} bytes.",
                        status_code=422,
                    )
                with zf.open(info, "r") as member:
                    while chunk := member.read(65536):
                        actual_total += len(chunk)
                        if actual_total > MAX_DOCX_UNCOMPRESSED_BYTES:
                            raise ValidationError(
                                f"DOCX uncompressed size exceeds maximum of {MAX_DOCX_UNCOMPRESSED_BYTES} bytes.",
                                status_code=422,
                            )
    except zipfile.BadZipFile:
        # Let python-docx handling / outer parser error handling classify malformed DOCX
        return


def _extract_docx_text(data: bytes) -> tuple[str, str]:
    _verify_docx_uncompressed_limit(data)
    doc = DocxDocument(io.BytesIO(data))
    parts: list[str] = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for tbl in doc.tables:
        for row in tbl.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts).strip(), "python_docx"


def _extract_image_ocr(data: bytes) -> tuple[str, str, str]:
    img = Image.open(io.BytesIO(data))
    img.verify()
    # Re-open after verify for dimensions / OCR attempt
    img = Image.open(io.BytesIO(data))
    size_note = f"{img.width}x{img.height} {img.format or 'IMAGE'}"
    try:
        import pytesseract  # type: ignore[import-not-found]

        ocr_text = str(pytesseract.image_to_string(img)).strip()
        if ocr_text:
            return ocr_text, "pytesseract_ocr", "ocr_extracted"
    except Exception as exc:
        logger.info("ocr_binary_unavailable_manual_review_required", reason=type(exc).__name__)
    return "", f"image_manual_ocr_required ({size_note})", "ocr_unavailable_manual_review_required"


def extract_document_text_and_fields(
    *,
    file_name: str,
    content_type: str,
    data: bytes,
) -> DocumentExtractionResult:
    """Parse PDF/DOCX/Image bytes, classify doc, extract fields, and NEVER infer missing KYC fields."""
    ext_low = file_name.lower()
    ct_low = validate_upload_content_type(content_type)
    raw_text = ""
    parser_used = "plain_text"
    ocr_status = "not_required"

    if ext_low.endswith(".pdf") or "pdf" in ct_low:
        try:
            raw_text, parser_used = _extract_pdf_text(data)
            if not raw_text:
                ocr_status = "scanned_pdf_manual_verification_required"
        except ValidationError:
            raise
        except Exception as exc:
            logger.warning("pdf_extraction_failed", file_name=file_name, error=type(exc).__name__)
            parser_used = "pdf_parse_error"
    elif ext_low.endswith(".docx") or "wordprocessingml" in ct_low:
        try:
            raw_text, parser_used = _extract_docx_text(data)
        except ValidationError:
            raise
        except Exception as exc:
            logger.warning("docx_extraction_failed", file_name=file_name, error=type(exc).__name__)
            parser_used = "docx_parse_error"
    elif any(
        ext_low.endswith(s) for s in (".png", ".jpg", ".jpeg", ".webp", ".tiff")
    ) or ct_low.startswith("image/"):
        try:
            raw_text, parser_used, ocr_status = _extract_image_ocr(data)
        except Exception as exc:
            logger.warning("image_ocr_failed", file_name=file_name, error=type(exc).__name__)
            parser_used = "image_parse_error"
            ocr_status = "image_decode_failed"
    else:
        raw_text = data.decode("utf-8", errors="ignore").strip()
        parser_used = "utf8_text"

    classification = classify_document(file_name=file_name, text=raw_text)
    extracted: dict[str, object] = {}
    missing: list[str] = []

    if name_m := _NAME_RE.search(raw_text):
        extracted["full_name"] = name_m.group(1).strip()
    if nat_m := _NATIONALITY_RE.search(raw_text):
        extracted["nationality"] = nat_m.group(1).strip()
    if exp_m := _EXPIRY_RE.search(raw_text):
        extracted["expiry_date"] = exp_m.group(1).strip()
    if pass_m := _PASSPORT_NO_RE.search(raw_text):
        extracted["masked_passport_number"] = mask_sensitive_identifier(pass_m.group(1))
    if eid_m := _EID_RE.search(raw_text):
        extracted["masked_emirates_id"] = mask_sensitive_identifier(eid_m.group(1))
    if email_m := _EMAIL_RE.search(raw_text):
        extracted["contact_email_masked"] = mask_email(email_m.group(1))
    if phone_m := _PHONE_RE.search(raw_text):
        extracted["contact_phone_masked"] = mask_phone(phone_m.group(0))
    if ejari_m := _EJARI_RE.search(raw_text):
        extracted["ejari_contract_number"] = ejari_m.group(1).strip()
    if comp_m := _COMPANY_RE.search(raw_text):
        extracted["proposed_company_name"] = comp_m.group(1).strip()
    codes = _ACTIVITY_CODE_RE.findall(raw_text)
    if codes:
        extracted["activity_codes"] = list(dict.fromkeys(codes))

    # Strict non-inference: explicitly record every expected field not present in document text
    if classification == "passport":
        for req in ("full_name", "nationality", "expiry_date", "masked_passport_number"):
            if req not in extracted:
                missing.append(req)
        expected_count = 4
    elif classification == "emirates_id":
        for req in ("full_name", "nationality", "masked_emirates_id"):
            if req not in extracted:
                missing.append(req)
        expected_count = 3
    elif classification == "ejari_lease":
        for req in ("ejari_contract_number",):
            if req not in extracted:
                missing.append(req)
        expected_count = 1
    else:
        expected_count = max(1, len(extracted))

    found_relevant = expected_count - len(missing) if missing or extracted else 0
    if not raw_text:
        confidence = 0.0
    elif classification in {"passport", "emirates_id", "ejari_lease"}:
        confidence = round(max(0.15, min(0.98, found_relevant / max(1, expected_count))), 2)
    else:
        confidence = round(0.5 + min(0.45, len(extracted) * 0.12), 2)

    return DocumentExtractionResult(
        file_name=file_name,
        content_type=content_type,
        parser_used=parser_used,
        classification=classification,
        extracted_text_length=len(raw_text),
        extracted_fields_redacted=extracted,
        missing_fields=missing,
        confidence_score=confidence,
        requires_human_verification=True,
        ocr_status=ocr_status,
        never_inferred=True,
    )
