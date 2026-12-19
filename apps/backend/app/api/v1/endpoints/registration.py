"""Phase 10 Document Processing, Registration Form Automation & HITL Approval endpoints."""

from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Depends, File, Response, UploadFile, status

from app.api.deps import AppContainer, get_container, require_permission
from app.core.exceptions import ValidationError
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.registration.document_processor import MAX_UPLOAD_BYTES, validate_upload_content_type
from app.schemas.registration import (
    ApproveRegistrationPayloadRequest,
    DocumentUploadResponse,
    ExecuteRegistrationRequest,
    ExecuteRegistrationResponse,
    HITLRegistrationPreviewResponse,
    PrepareRegistrationRequest,
    VerifyDocumentRequest,
)
from app.services.registration_service import RegistrationAutomationService

router = APIRouter(prefix="/registration", tags=["Registration Form Automation"])


_UPLOAD_CHUNK_BYTES = 64 * 1024


@router.post(
    "/workspaces/{workspace_id}/documents",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_and_extract_document(
    workspace_id: uuid.UUID,
    file: UploadFile = File(...),
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_WRITE)),
    container: AppContainer = Depends(get_container),
) -> DocumentUploadResponse:
    """Upload PDF/DOCX/Image document to AES-256 S3 & extract fields without inferring KYC."""
    content_type = validate_upload_content_type(file.content_type)
    chunks: list[bytes] = []
    total_bytes = 0
    while chunk := await file.read(_UPLOAD_CHUNK_BYTES):
        total_bytes += len(chunk)
        if total_bytes > MAX_UPLOAD_BYTES:
            raise ValidationError(
                f"Uploaded file exceeds maximum allowed size of {MAX_UPLOAD_BYTES} bytes.",
                status_code=413,
            )
        chunks.append(chunk)
    data = b"".join(chunks)

    svc = RegistrationAutomationService(
        settings=container.settings,
        storage=container.storage,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.upload_and_extract_document(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
            file_name=file.filename or "document.bin",
            content_type=content_type,
            data=data,
        )


@router.post("/documents/{document_id}/verify")
async def verify_extracted_document_fields(
    document_id: uuid.UUID,
    payload: VerifyDocumentRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_WRITE)),
    container: AppContainer = Depends(get_container),
) -> dict[str, object]:
    """Confirm human verification of extracted KYC/document metadata."""
    svc = RegistrationAutomationService(
        settings=container.settings,
        storage=container.storage,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.verify_document(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            document_id=document_id,
            payload=payload,
        )


@router.post(
    "/workspaces/{workspace_id}/prepare",
    response_model=HITLRegistrationPreviewResponse,
)
async def prepare_registration_dossier(
    workspace_id: uuid.UUID,
    payload: PrepareRegistrationRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKFLOW_EXECUTE)),
    container: AppContainer = Depends(get_container),
) -> HITLRegistrationPreviewResponse:
    """Generate complete authority registration payload, forms & HITL pre-submission preview."""
    svc = RegistrationAutomationService(
        settings=container.settings,
        storage=container.storage,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.prepare_registration_package(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
            request=payload,
        )


@router.get(
    "/payloads/{payload_id}",
    response_model=HITLRegistrationPreviewResponse,
)
async def get_registration_payload_preview(
    payload_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> HITLRegistrationPreviewResponse:
    """Inspect persisted registration payload preview, missing fields & supporting docs."""
    svc = RegistrationAutomationService(
        settings=container.settings,
        storage=container.storage,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.get_registration_preview(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            payload_id=payload_id,
        )


@router.post(
    "/payloads/{payload_id}/approve",
    response_model=HITLRegistrationPreviewResponse,
)
async def approve_registration_payload_endpoint(
    payload_id: uuid.UUID,
    payload: ApproveRegistrationPayloadRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.HITL_APPROVE)),
    container: AppContainer = Depends(get_container),
) -> HITLRegistrationPreviewResponse:
    """Record explicit HITL Gate 2 human approval prior to any portal export/submission."""
    svc = RegistrationAutomationService(
        settings=container.settings,
        storage=container.storage,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.approve_registration_payload(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            payload_id=payload_id,
            request=payload,
        )


@router.post(
    "/payloads/{payload_id}/execute",
    response_model=ExecuteRegistrationResponse,
)
async def execute_registration_handoff_endpoint(
    payload_id: uuid.UUID,
    payload: ExecuteRegistrationRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.HITL_APPROVE)),
    container: AppContainer = Depends(get_container),
) -> ExecuteRegistrationResponse:
    """Re-verify HITL authorization at execution time; export bundle & block auto fee payments."""
    svc = RegistrationAutomationService(
        settings=container.settings,
        storage=container.storage,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.execute_registration_export(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            payload_id=payload_id,
            request=payload,
        )


@router.get("/payloads/{payload_id}/download/{file_format}")
async def download_registration_dossier(
    payload_id: uuid.UUID,
    file_format: Literal["docx", "pdf", "markdown"],
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> Response:
    """Download DOCX, PDF, or Markdown registration forms & checklist."""
    svc = RegistrationAutomationService(
        settings=container.settings,
        storage=container.storage,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        content, media_type, fname = await svc.render_downloadable_artifact(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            payload_id=payload_id,
            file_format=file_format,
        )
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )
