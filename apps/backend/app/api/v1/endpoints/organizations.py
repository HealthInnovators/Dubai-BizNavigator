"""Organization management, RBAC membership, team invitation, and audit log endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request, status

from app.api.deps import AppContainer, get_auth_context, get_container, require_permission
from app.api.v1.endpoints.auth import (
    _extract_client_meta,
    _issue_session_and_tokens,
    _to_org_summaries,
)
from app.core.exceptions import AuthenticationError
from app.core.rbac import PermissionCode, SystemRole
from app.core.security import AuthContext, hash_one_time_token
from app.integrations.email import DispatchedEmail, dispatch_auth_email
from app.repositories.identity_repo import IdentityRepository, MembershipLookup
from app.schemas.auth import TokenResponse
from app.schemas.organization import (
    AuditLogResponse,
    InvitationAcceptRequest,
    InvitationCreateRequest,
    InvitationResponse,
    MemberRoleUpdateRequest,
    OrganizationCreateRequest,
    OrganizationMemberResponse,
    OrganizationResponse,
    OrganizationUpdateRequest,
)

router = APIRouter(prefix="/organizations", tags=["Organizations & RBAC"])


@router.post("", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    payload: OrganizationCreateRequest,
    request: Request,
    auth: AuthContext = Depends(get_auth_context),
    container: AppContainer = Depends(get_container),
) -> TokenResponse:
    """Create a new tenant organization for the current user and issue a switched session."""
    ua, ip = _extract_client_meta(request)

    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        current_user = await IdentityRepository(db_sess).get_user_by_id(
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
        )
        if current_user is None:
            raise AuthenticationError("Authenticated user no longer exists.")
        email = current_user.email
        full_name = current_user.full_name
        password_hash = current_user.password_hash
        email_verified = current_user.email_verified

    async with container.database.system_session() as db_sess:
        repo = IdentityRepository(db_sess)
        org, user, role = await repo.create_organization_with_admin(
            org_name=payload.name,
            org_slug=payload.slug,
            admin_email=email,
            admin_password_hash=password_hash,
            admin_full_name=full_name,
            role_name=SystemRole.ORGANIZATION_ADMIN.value,
            email_verified=email_verified,
        )
        org.data_region = payload.data_region
        await db_sess.flush()

        memberships = await repo.lookup_memberships_by_email(email)
        token_resp = await _issue_session_and_tokens(
            repo=repo,
            container=container,
            tenant_id=org.id,
            user_id=user.id,
            role_name=role.name,
            email_verified=user.email_verified,
            memberships=memberships
            or [
                MembershipLookup(
                    tenant_id=org.id,
                    user_id=user.id,
                    org_name=org.name,
                    org_slug=org.slug,
                    role_name=role.name,
                    is_active=True,
                )
            ],
            user_agent=ua,
            ip_address=ip,
        )
        await repo.record_audit_log(
            tenant_id=org.id,
            actor_user_id=user.id,
            action="organization_created",
            resource_type="organization",
            resource_id=str(org.id),
            ip_address=ip,
        )
    return token_resp


@router.get("/current", response_model=OrganizationResponse)
async def get_current_organization(
    auth: AuthContext = Depends(require_permission(PermissionCode.ORG_READ)),
    container: AppContainer = Depends(get_container),
) -> OrganizationResponse:
    """Return configuration and metadata for the caller's verified active organization."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        org = await IdentityRepository(db_sess).get_organization(tenant_id=auth.tenant_id)
        return OrganizationResponse(
            id=org.id,
            name=org.name,
            slug=org.slug,
            status=org.status,
            data_region=org.data_region,
            settings_json=dict(org.settings_json or {}),
            created_at=org.created_at,
        )


@router.patch("/current", response_model=OrganizationResponse)
async def update_current_organization(
    payload: OrganizationUpdateRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.ORG_UPDATE)),
    container: AppContainer = Depends(get_container),
) -> OrganizationResponse:
    """Update settings or metadata for the caller's active organization."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        org = await repo.update_organization(
            tenant_id=auth.tenant_id,
            name=payload.name,
            data_region=payload.data_region,
            settings_json=payload.settings_json,
        )
        await repo.record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            action="organization_updated",
            resource_type="organization",
            resource_id=str(org.id),
            details={"fields": [k for k, v in payload.model_dump().items() if v is not None]},
        )
        return OrganizationResponse(
            id=org.id,
            name=org.name,
            slug=org.slug,
            status=org.status,
            data_region=org.data_region,
            settings_json=dict(org.settings_json or {}),
            created_at=org.created_at,
        )


@router.get("/members", response_model=list[OrganizationMemberResponse])
async def list_members(
    auth: AuthContext = Depends(require_permission(PermissionCode.ORG_READ)),
    container: AppContainer = Depends(get_container),
) -> list[OrganizationMemberResponse]:
    """List all members and RBAC roles within the verified organization."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        members = await IdentityRepository(db_sess).list_organization_members(
            tenant_id=auth.tenant_id
        )
        return [
            OrganizationMemberResponse(
                member_id=m.member_id,
                user_id=m.user_id,
                email=m.email,
                full_name=m.full_name,
                role=m.role_name,
                is_active=m.is_active,
                email_verified=m.email_verified,
                joined_at=m.joined_at,
            )
            for m in members
        ]


@router.patch("/members/{member_id}/role", response_model=OrganizationMemberResponse)
async def assign_member_role(
    member_id: uuid.UUID,
    payload: MemberRoleUpdateRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.MEMBER_ROLE_ASSIGN)),
    container: AppContainer = Depends(get_container),
) -> OrganizationMemberResponse:
    """Assign an RBAC role to an organization member with anti-escalation checks."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        updated = await repo.update_member_role(
            tenant_id=auth.tenant_id,
            actor_role=auth.role,
            member_id=member_id,
            target_role_name=payload.role.value,
        )
        await repo.record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            action="member_role_assigned",
            resource_type="organization_member",
            resource_id=str(member_id),
            details={"new_role": updated.role_name, "target_user_id": str(updated.user_id)},
        )
        return OrganizationMemberResponse(
            member_id=updated.member_id,
            user_id=updated.user_id,
            email=updated.email,
            full_name=updated.full_name,
            role=updated.role_name,
            is_active=updated.is_active,
            email_verified=updated.email_verified,
            joined_at=updated.joined_at,
        )


@router.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    member_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.MEMBER_ROLE_ASSIGN)),
    container: AppContainer = Depends(get_container),
) -> None:
    """Remove a team member and revoke all of their organization sessions."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        removed_user_id = await repo.remove_member(
            tenant_id=auth.tenant_id,
            actor_role=auth.role,
            actor_user_id=auth.user_id,
            member_id=member_id,
        )
        await repo.record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            action="member_removed",
            resource_type="organization_member",
            resource_id=str(member_id),
            details={"removed_user_id": str(removed_user_id)},
        )


@router.post(
    "/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def invite_member(
    payload: InvitationCreateRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.MEMBER_INVITE)),
    container: AppContainer = Depends(get_container),
) -> InvitationResponse:
    """Invite a new team member into the active organization with a validated RBAC role."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        inv, role_name, raw_token = await repo.create_invitation(
            tenant_id=auth.tenant_id,
            actor_role=auth.role,
            invited_by_user_id=auth.user_id,
            email=payload.email,
            target_role_name=payload.role.value,
            expire_days=container.settings.INVITATION_EXPIRE_DAYS,
        )
        await repo.record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            action="member_invited",
            resource_type="organization_invitation",
            resource_id=str(inv.id),
            details={"role": role_name},
        )

    await dispatch_auth_email(
        container.email_delivery,
        DispatchedEmail(
            recipient=inv.email,
            kind="organization_invitation",
            subject="You have been invited to Dubai BizNavigator",
            token=raw_token,
            tenant_id=str(auth.tenant_id),
        ),
    )
    debug_tok = (
        raw_token
        if container.settings.EXPOSE_AUTH_DEBUG_TOKENS and not container.settings.is_production
        else None
    )
    return InvitationResponse(
        id=inv.id,
        email=inv.email,
        role=role_name,
        status=inv.status,
        expires_at=inv.expires_at,
        created_at=inv.created_at,
        invite_debug_token=debug_tok,
    )


@router.get("/invitations", response_model=list[InvitationResponse])
async def list_invitations(
    auth: AuthContext = Depends(require_permission(PermissionCode.MEMBER_INVITE)),
    container: AppContainer = Depends(get_container),
) -> list[InvitationResponse]:
    """List pending and historical invitations for the active organization."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        rows = await IdentityRepository(db_sess).list_invitations(tenant_id=auth.tenant_id)
        return [
            InvitationResponse(
                id=inv.id,
                email=inv.email,
                role=role_name,
                status=inv.status,
                expires_at=inv.expires_at,
                created_at=inv.created_at,
            )
            for inv, role_name in rows
        ]


@router.delete("/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_invitation(
    invitation_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.MEMBER_INVITE)),
    container: AppContainer = Depends(get_container),
) -> None:
    """Revoke an outstanding organization invitation."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        await repo.revoke_invitation(tenant_id=auth.tenant_id, invitation_id=invitation_id)
        await repo.record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            action="invitation_revoked",
            resource_type="organization_invitation",
            resource_id=str(invitation_id),
        )


@router.post("/invitations/accept", response_model=TokenResponse)
async def accept_invitation(
    payload: InvitationAcceptRequest,
    request: Request,
    container: AppContainer = Depends(get_container),
) -> TokenResponse:
    """Accept an organization invitation and issue a verified JWT session."""
    ua, ip = _extract_client_meta(request)
    token_hash = hash_one_time_token(payload.token.strip())

    async with container.database.system_session() as lookup_sess:
        lookup = await IdentityRepository(lookup_sess).lookup_invitation_token(token_hash)

    if lookup is None:
        raise AuthenticationError("Invalid or expired organization invitation.")

    async with container.database.tenant_session(lookup.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        org, user, role_name = await repo.accept_invitation(
            tenant_id=lookup.tenant_id,
            invitation_id=lookup.invitation_id,
            full_name=payload.full_name,
            password=payload.password,
        )
        token_resp = await _issue_session_and_tokens(
            repo=repo,
            container=container,
            tenant_id=org.id,
            user_id=user.id,
            role_name=role_name,
            email_verified=user.email_verified,
            memberships=[
                MembershipLookup(
                    tenant_id=org.id,
                    user_id=user.id,
                    org_name=org.name,
                    org_slug=org.slug,
                    role_name=role_name,
                    is_active=True,
                )
            ],
            user_agent=ua,
            ip_address=ip,
        )
        await repo.record_audit_log(
            tenant_id=org.id,
            actor_user_id=user.id,
            action="invitation_accepted",
            resource_type="organization_invitation",
            resource_id=str(lookup.invitation_id),
            ip_address=ip,
        )

    async with container.database.system_session() as lookup_sess:
        memberships = await IdentityRepository(lookup_sess).lookup_memberships_by_email(user.email)
    if memberships:
        token_resp.organizations = _to_org_summaries(memberships)
    return token_resp


@router.get("/audit-logs", response_model=list[AuditLogResponse])
async def get_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    auth: AuthContext = Depends(require_permission(PermissionCode.AUDIT_READ)),
    container: AppContainer = Depends(get_container),
) -> list[AuditLogResponse]:
    """Return redacted security and access audit trail entries for the organization."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        rows = await IdentityRepository(db_sess).list_audit_logs(
            tenant_id=auth.tenant_id,
            limit=limit,
        )
        return [
            AuditLogResponse(
                id=row.id,
                actor_user_id=row.actor_user_id,
                workspace_id=row.workspace_id,
                action=row.action,
                resource_type=row.resource_type,
                resource_id=row.resource_id,
                details_redacted=dict(row.details_redacted or {}),
                ip_address=row.ip_address,
                created_at=row.created_at,
            )
            for row in rows
        ]
