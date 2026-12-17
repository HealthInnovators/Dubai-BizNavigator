"""Tenant-scoped business workspace CRUD and selective workspace/artifact sharing routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status

from app.api.deps import AppContainer, get_container, require_permission
from app.core.exceptions import AuthorizationError
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.repositories.identity_repo import IdentityRepository
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.organization import (
    ArtifactSummaryResponse,
    WorkspaceCreateRequest,
    WorkspaceResponse,
    WorkspaceShareCreateRequest,
    WorkspaceShareResponse,
    WorkspaceUpdateRequest,
)

router = APIRouter(prefix="/workspaces", tags=["Workspaces & Sharing"])


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreateRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_CREATE)),
    container: AppContainer = Depends(get_container),
) -> WorkspaceResponse:
    """Create a business setup workspace owned by the authenticated member."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        ws_repo = WorkspaceRepository(db_sess, auth.tenant_id)
        ws = await ws_repo.create_workspace(
            owner_user_id=auth.user_id,
            name=payload.name,
            retention_days=container.settings.DEFAULT_DATA_RETENTION_DAYS,
        )
        if payload.company_name and payload.industry_sector:
            await ws_repo.upsert_startup_profile(
                workspace_id=ws.id,
                company_name=payload.company_name,
                industry_sector=payload.industry_sector,
                revenue_model="B2B_SaaS",
                uae_local_trade=False,
                visa_quota_needed=1,
                office_preference="flexi_desk",
                founders_summary="",
            )
        await IdentityRepository(db_sess).record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            workspace_id=ws.id,
            action="workspace_created",
            resource_type="workspace",
            resource_id=str(ws.id),
        )
        return WorkspaceResponse(
            id=ws.id,
            tenant_id=ws.tenant_id,
            owner_user_id=ws.owner_user_id,
            name=ws.name,
            status=ws.status,
            current_gate_state=ws.current_gate_state,
            created_at=ws.created_at,
            updated_at=ws.updated_at,
        )


@router.get("", response_model=list[WorkspaceResponse])
async def list_workspaces(
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[WorkspaceResponse]:
    """List workspaces owned by, shared with, or org-wide visible to the caller."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        rows = await WorkspaceRepository(db_sess, auth.tenant_id).list_accessible_workspaces(
            user_id=auth.user_id,
            role_name=auth.role,
        )
        gate_states = {}
        for ws in rows:
            _, scope = await WorkspaceRepository(db_sess, auth.tenant_id).check_workspace_access(
                workspace_id=ws.id, user_id=auth.user_id, role_name=auth.role, required_level="view"
            )
            gate_states[ws.id] = {} if scope == "shared_artifacts_only" else ws.current_gate_state
        return [
            WorkspaceResponse(
                id=ws.id,
                tenant_id=ws.tenant_id,
                owner_user_id=ws.owner_user_id,
                name=ws.name,
                status=ws.status,
                current_gate_state=gate_states[ws.id],
                created_at=ws.created_at,
                updated_at=ws.updated_at,
            )
            for ws in rows
        ]


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(
    workspace_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> WorkspaceResponse:
    """Inspect a workspace after verifying ownership or explicit share access."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        ws, scope = await WorkspaceRepository(db_sess, auth.tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=auth.user_id,
            role_name=auth.role,
            required_level="view",
        )
        if scope == "shared_artifacts_only":
            raise AuthorizationError("Artifact-only sharing does not authorize workspace state.")
        return WorkspaceResponse(
            id=ws.id,
            tenant_id=ws.tenant_id,
            owner_user_id=ws.owner_user_id,
            name=ws.name,
            status=ws.status,
            current_gate_state=ws.current_gate_state,
            created_at=ws.created_at,
            updated_at=ws.updated_at,
        )


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
async def update_workspace(
    workspace_id: uuid.UUID,
    payload: WorkspaceUpdateRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_WRITE)),
    container: AppContainer = Depends(get_container),
) -> WorkspaceResponse:
    """Update workspace details after verifying edit ownership or explicit edit grant."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        ws_repo = WorkspaceRepository(db_sess, auth.tenant_id)
        await ws_repo.check_workspace_access(
            workspace_id=workspace_id,
            user_id=auth.user_id,
            role_name=auth.role,
            required_level="edit",
        )
        ws = await ws_repo.update_workspace(
            workspace_id=workspace_id,
            name=payload.name,
            status=payload.status,
        )
        await IdentityRepository(db_sess).record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            workspace_id=ws.id,
            action="workspace_updated",
            resource_type="workspace",
            resource_id=str(ws.id),
        )
        return WorkspaceResponse(
            id=ws.id,
            tenant_id=ws.tenant_id,
            owner_user_id=ws.owner_user_id,
            name=ws.name,
            status=ws.status,
            current_gate_state=ws.current_gate_state,
            created_at=ws.created_at,
            updated_at=ws.updated_at,
        )


@router.get("/{workspace_id}/artifacts", response_model=list[ArtifactSummaryResponse])
async def list_workspace_artifacts(
    workspace_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[ArtifactSummaryResponse]:
    """List generated artifacts filtered strictly by workspace ownership or selective share."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        artifacts = await WorkspaceRepository(db_sess, auth.tenant_id).list_accessible_artifacts(
            workspace_id=workspace_id,
            user_id=auth.user_id,
            role_name=auth.role,
        )
        return [
            ArtifactSummaryResponse(
                id=a.id,
                workspace_id=a.workspace_id,
                artifact_type=a.artifact_type,
                vfs_path=a.vfs_path,
                sha256_checksum=a.sha256_checksum,
                version=a.version,
                created_at=a.created_at,
            )
            for a in artifacts
        ]


@router.post(
    "/{workspace_id}/shares",
    response_model=WorkspaceShareResponse,
    status_code=status.HTTP_201_CREATED,
)
async def share_workspace_or_artifact(
    workspace_id: uuid.UUID,
    payload: WorkspaceShareCreateRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_SHARE)),
    container: AppContainer = Depends(get_container),
) -> WorkspaceShareResponse:
    """Share an entire workspace or single generated artifact with an organization teammate."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        ws_repo = WorkspaceRepository(db_sess, auth.tenant_id)
        await ws_repo.check_workspace_access(
            workspace_id=workspace_id,
            user_id=auth.user_id,
            role_name=auth.role,
            required_level="share",
        )
        share = await ws_repo.upsert_share(
            workspace_id=workspace_id,
            shared_with_user_id=payload.shared_with_user_id,
            granted_by_user_id=auth.user_id,
            artifact_id=payload.artifact_id,
            access_level=payload.access_level,
            expires_at=payload.expires_at,
        )
        id_repo = IdentityRepository(db_sess)
        recipient = await id_repo.get_user_by_id(
            tenant_id=auth.tenant_id,
            user_id=share.shared_with_user_id,
        )
        await id_repo.record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            workspace_id=workspace_id,
            action="workspace_shared",
            resource_type="workspace_share",
            resource_id=str(share.id),
            details={
                "artifact_id": str(share.artifact_id) if share.artifact_id else None,
                "access_level": share.access_level,
                "recipient_user_id": str(share.shared_with_user_id),
            },
        )
        return WorkspaceShareResponse(
            id=share.id,
            workspace_id=share.workspace_id,
            artifact_id=share.artifact_id,
            shared_with_user_id=share.shared_with_user_id,
            recipient_email=recipient.email if recipient else "",
            recipient_name=recipient.full_name if recipient else "",
            granted_by_user_id=share.granted_by_user_id,
            access_level=share.access_level,
            expires_at=share.expires_at,
            created_at=share.created_at,
        )


@router.get("/{workspace_id}/shares", response_model=list[WorkspaceShareResponse])
async def list_workspace_shares(
    workspace_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[WorkspaceShareResponse]:
    """List sharing grants for a workspace owner, admin, or auditor."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        ws_repo = WorkspaceRepository(db_sess, auth.tenant_id)
        await ws_repo.check_workspace_access(
            workspace_id=workspace_id,
            user_id=auth.user_id,
            role_name=auth.role,
            required_level="share",
        )
        rows = await ws_repo.list_shares(workspace_id=workspace_id)
        return [
            WorkspaceShareResponse(
                id=share.id,
                workspace_id=share.workspace_id,
                artifact_id=share.artifact_id,
                shared_with_user_id=share.shared_with_user_id,
                recipient_email=email,
                recipient_name=full_name,
                granted_by_user_id=share.granted_by_user_id,
                access_level=share.access_level,
                expires_at=share.expires_at,
                created_at=share.created_at,
            )
            for share, email, full_name in rows
        ]


@router.delete("/{workspace_id}/shares/{share_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_workspace_share(
    workspace_id: uuid.UUID,
    share_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_SHARE)),
    container: AppContainer = Depends(get_container),
) -> None:
    """Revoke a workspace or artifact sharing grant."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        ws_repo = WorkspaceRepository(db_sess, auth.tenant_id)
        await ws_repo.check_workspace_access(
            workspace_id=workspace_id,
            user_id=auth.user_id,
            role_name=auth.role,
            required_level="share",
        )
        await ws_repo.revoke_share(workspace_id=workspace_id, share_id=share_id)
        await IdentityRepository(db_sess).record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            workspace_id=workspace_id,
            action="workspace_share_revoked",
            resource_type="workspace_share",
            resource_id=str(share_id),
        )
