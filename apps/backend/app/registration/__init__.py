"""Phase 10 Registration Form Automation, Document Extraction & Authority Adapters."""

from app.registration.adapters import (
    AUTHORITY_ADAPTER_REGISTRY,
    AdapterValidationResult,
    AuthorityRegistrationAdapter,
    DETAdapter,
    DIFCAdapter,
    DMCCAdapter,
    DubaiInternetCityAdapter,
    get_authority_adapter,
)
from app.registration.document_processor import (
    DocumentExtractionResult,
    classify_document,
    extract_document_text_and_fields,
)
from app.registration.form_generator import (
    GeneratedFormPackage,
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

__all__ = [
    "AUTHORITY_ADAPTER_REGISTRY",
    "AdapterValidationResult",
    "AuthorityRegistrationAdapter",
    "BusinessActivity",
    "DETAdapter",
    "DIFCAdapter",
    "DMCCAdapter",
    "DocumentExtractionResult",
    "DubaiInternetCityAdapter",
    "FounderProfile",
    "GeneratedFormPackage",
    "InitialApprovalRequest",
    "MOAParameters",
    "PassportMetadata",
    "RegistrationPayload",
    "Shareholder",
    "TradeNameRequest",
    "UBODeclaration",
    "build_registration_form_package",
    "classify_document",
    "extract_document_text_and_fields",
    "get_authority_adapter",
    "render_registration_docx_bytes",
    "render_summary_pdf_bytes",
]
