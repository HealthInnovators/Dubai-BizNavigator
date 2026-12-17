"""Mem0 semantic memory CRUD, governance, consent, and audit API endpoints."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import AppContainer, get_container, require_permission
from app.core.exceptions import AuthorizationError
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.memory.port import MemoryContextBundle, MemoryRecord, MemorySearchResult
from app.memory.privacy import MemoryCategory
from app.repositories.memory_repo import MemoryGovernanceRepository
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.memory import (
    MemoryAuditLogResponse,
    MemoryConsentRequest,
    MemoryConsentResponse,
    MemoryCreateRequest,
    MemoryUpdateRequest,
    OrganizationMemoryPolicyResponse,
    OrganizationMemoryPolicyUpdateRequest,
)


async def _authorize_memory_workspace(
    container: AppContainer,
    auth: AuthContext,
    workspace_id: uuid.UUID | None,
    *,
    write: bool = False,
) -> None:
    if workspace_id is None:
        return
    async with container.database.tenant_session(auth.tenant_id) as session:
        _, scope = await WorkspaceRepository(session, auth.tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=auth.user_id,
            role_name=auth.role,
            required_level="edit" if write else "view",
        )
        if scope == "shared_artifacts_only":
            raise AuthorizationError("Artifact-only sharing does not authorize workspace memory.")


router = APIRouter(prefix="/memory", tags=["Long-Term Memory (Mem0)"])


@router.get("/records", response_model=MemorySearchResult)
async def search_memory_records(
    query: str = Query(default="", max_length=500),
    category: MemoryCategory | None = None,
    workspace_id: uuid.UUID | None = None,
    limit: int = Query(default=10, ge=1, le=50),
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> MemorySearchResult:
    """Search non-expired tenant memories strictly isolated to verified principal."""
    await _authorize_memory_workspace(container, auth, workspace_id)
    return await container.memory_service.search_memories_with_status(
        tenant_id=str(auth.tenant_id),
        user_id=str(auth.user_id),
        query=query,
        workspace_id=str(workspace_id) if workspace_id else None,
        category=category,
        limit=limit,
    )


@router.post("/records", response_model=list[MemoryRecord], status_code=status.HTTP_201_CREATED)
async def create_memory_record(
    payload: MemoryCreateRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_WRITE)),
    container: AppContainer = Depends(get_container),
) -> list[MemoryRecord]:
    """Screen PII, verify consent & org policy, deduplicate, and save semantic memory."""
    await _authorize_memory_workspace(container, auth, payload.workspace_id, write=True)
    return await container.memory_service.add_memory(
        tenant_id=str(auth.tenant_id),
        user_id=str(auth.user_id),
        workspace_id=str(payload.workspace_id) if payload.workspace_id else None,
        messages=[{"role": "user", "content": payload.content}],
        category=payload.category,
        metadata=payload.metadata,
        provenance_source="user_api",
        retention_days=payload.retention_days,
    )


@router.patch("/records/{memory_id}", response_model=MemoryRecord)
async def update_memory_record(
    memory_id: uuid.UUID,
    payload: MemoryUpdateRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_WRITE)),
    container: AppContainer = Depends(get_container),
) -> MemoryRecord:
    """Update an existing tenant-owned memory record cleanly."""
    return await container.memory_service.update_memory(
        tenant_id=str(auth.tenant_id),
        user_id=str(auth.user_id),
        memory_id=str(memory_id),
        new_content=payload.content,
        metadata=payload.metadata,
    )


@router.delete("/records/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_memory_record(
    memory_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_WRITE)),
    container: AppContainer = Depends(get_container),
) -> None:
    """Delete a specific memory record inside the caller's organization."""
    await container.memory_service.delete_memory(
        tenant_id=str(auth.tenant_id),
        user_id=str(auth.user_id),
        memory_id=str(memory_id),
        reason="api_single_delete",
    )


@router.delete("/user")
async def erase_user_memories(
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Right-to-erasure deletion of all memories for caller inside current organization."""
    count = await container.memory_service.delete_user_memories(
        tenant_id=str(auth.tenant_id),
        user_id=str(auth.user_id),
        reason="user_self_erasure",
    )
    return {"status": "erased", "deleted_count": count}


@router.get("/context", response_model=MemoryContextBundle)
async def get_workspace_memory_context(
    workspace_id: uuid.UUID | None = None,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> MemoryContextBundle:
    """Fetch categorized cross-session memories and confirmation prompts."""
    await _authorize_memory_workspace(container, auth, workspace_id)
    return await container.memory_service.retrieve_workspace_context(
        tenant_id=str(auth.tenant_id),
        user_id=str(auth.user_id),
        workspace_id=str(workspace_id) if workspace_id else None,
    )


@router.get("/consent", response_model=list[MemoryConsentResponse])
async def list_memory_consents(
    auth: AuthContext = Depends(require_permission(PermissionCode.ORG_READ)),
    container: AppContainer = Depends(get_container),
) -> list[MemoryConsentResponse]:
    """List explicit user memory consent records inside active tenant."""
    async with container.database.tenant_session(auth.tenant_id) as sess:
        rows = await MemoryGovernanceRepository(sess, auth.tenant_id).list_user_consents(
            user_id=auth.user_id
        )
        return [
            MemoryConsentResponse(
                id=r.id,
                category=r.category,
                granted=r.granted,
                retention_days=r.retention_days,
                consent_version=r.consent_version,
                granted_at=r.granted_at,
                revoked_at=r.revoked_at,
            )
            for r in rows
        ]


@router.put("/consent", response_model=MemoryConsentResponse)
async def set_memory_consent(
    payload: MemoryConsentRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.ORG_READ)),
    container: AppContainer = Depends(get_container),
) -> MemoryConsentResponse:
    """Grant or revoke consent for a specific Mem0 category and retention window."""
    async with container.database.tenant_session(auth.tenant_id) as sess:
        rec = await MemoryGovernanceRepository(sess, auth.tenant_id).set_user_consent(
            user_id=auth.user_id,
            category=payload.category.value,
            granted=payload.granted,
            retention_days=payload.retention_days,
        )
        return MemoryConsentResponse(
            id=rec.id,
            category=rec.category,
            granted=rec.granted,
            retention_days=rec.retention_days,
            consent_version=rec.consent_version,
            granted_at=rec.granted_at,
            revoked_at=rec.revoked_at,
        )


@router.get("/policy", response_model=OrganizationMemoryPolicyResponse)
async def get_organization_memory_policy(
    auth: AuthContext = Depends(require_permission(PermissionCode.ORG_READ)),
    container: AppContainer = Depends(get_container),
) -> OrganizationMemoryPolicyResponse:
    """Inspect organization-level Mem0 retention & governance controls."""
    async with container.database.tenant_session(auth.tenant_id) as sess:
        pol = await MemoryGovernanceRepository(sess, auth.tenant_id).get_or_create_org_policy()
        return OrganizationMemoryPolicyResponse(
            id=pol.id,
            tenant_id=pol.tenant_id,
            memory_enabled=pol.memory_enabled,
            allow_user_memory=pol.allow_user_memory,
            allow_business_memory=pol.allow_business_memory,
            allow_licensing_memory=pol.allow_licensing_memory,
            allow_compliance_memory=pol.allow_compliance_memory,
            allow_banking_memory=pol.allow_banking_memory,
            default_retention_days=pol.default_retention_days,
            require_explicit_consent=pol.require_explicit_consent,
            auto_redact_sensitive=pol.auto_redact_sensitive,
        )


@router.patch("/policy", response_model=OrganizationMemoryPolicyResponse)
async def update_organization_memory_policy(
    payload: OrganizationMemoryPolicyUpdateRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.ORG_UPDATE)),
    container: AppContainer = Depends(get_container),
) -> OrganizationMemoryPolicyResponse:
    """Update organization-wide Mem0 governance settings (organization_admin+ only)."""
    async with container.database.tenant_session(auth.tenant_id) as sess:
        pol = await MemoryGovernanceRepository(sess, auth.tenant_id).update_org_policy(
            actor_user_id=auth.user_id,
            updates=payload.model_dump(exclude_none=True),
        )
        return OrganizationMemoryPolicyResponse(
            id=pol.id,
            tenant_id=pol.tenant_id,
            memory_enabled=pol.memory_enabled,
            allow_user_memory=pol.allow_user_memory,
            allow_business_memory=pol.allow_business_memory,
            allow_licensing_memory=pol.allow_licensing_memory,
            allow_compliance_memory=pol.allow_compliance_memory,
            allow_banking_memory=pol.allow_banking_memory,
            default_retention_days=pol.default_retention_days,
            require_explicit_consent=pol.require_explicit_consent,
            auto_redact_sensitive=pol.auto_redact_sensitive,
        )


@router.get("/audit-logs", response_model=list[MemoryAuditLogResponse])
async def list_memory_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    auth: AuthContext = Depends(require_permission(PermissionCode.AUDIT_READ)),
    container: AppContainer = Depends(get_container),
) -> list[MemoryAuditLogResponse]:
    """List immutable Mem0 read/write/deletion audit events inside active organization."""
    async with container.database.tenant_session(auth.tenant_id) as sess:
        rows = await MemoryGovernanceRepository(sess, auth.tenant_id).list_audit_logs(limit=limit)
        return [
            MemoryAuditLogResponse(
                id=r.id,
                actor_user_id=r.actor_user_id,
                memory_record_id=r.memory_record_id,
                action=r.action,
                reason=r.reason,
                trace_id=r.trace_id,
                created_at=r.created_at,
            )
            for r in rows
        ]
