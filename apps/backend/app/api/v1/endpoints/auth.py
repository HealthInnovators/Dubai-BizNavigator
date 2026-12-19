"""Authentication endpoints: JWT sessions, refresh rotation, verification, reset, and OIDC."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request, status

from app.api.deps import AppContainer, get_auth_context, get_container
from app.core.exceptions import AuthenticationError, NotFoundError
from app.core.rbac import SystemRole, get_permissions_for_role
from app.core.security import (
    AuthContext,
    create_access_token,
    generate_tenant_refresh_token,
    hash_one_time_token,
    hash_password,
    parse_tenant_refresh_token,
)
from app.integrations.email import DispatchedEmail
from app.repositories.identity_repo import IdentityRepository, MembershipLookup
from app.schemas.auth import (
    AuthenticatedPrincipalResponse,
    AuthMessageResponse,
    LoginRequest,
    OIDCCallbackRequest,
    OIDCProviderResponse,
    OrganizationMembershipSummary,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    ProfileUpdateRequest,
    RefreshTokenRequest,
    RegisterOrganizationRequest,
    ResendVerificationRequest,
    SwitchOrganizationRequest,
    TokenResponse,
    UserSessionResponse,
    VerifyEmailRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _extract_client_meta(request: Request) -> tuple[str | None, str | None]:
    ua = request.headers.get("user-agent")
    ip = request.client.host if request.client else None
    return ua, ip


def _to_org_summaries(
    memberships: list[MembershipLookup],
) -> list[OrganizationMembershipSummary]:
    return [
        OrganizationMembershipSummary(
            organization_id=m.tenant_id,
            organization_name=m.org_name,
            organization_slug=m.org_slug,
            role=m.role_name,
            user_id=m.user_id,
        )
        for m in memberships
        if m.is_active
    ]


async def _issue_session_and_tokens(
    *,
    repo: IdentityRepository,
    container: AppContainer,
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    role_name: str,
    email_verified: bool,
    memberships: list[MembershipLookup],
    user_agent: str | None,
    ip_address: str | None,
    verification_debug_token: str | None = None,
) -> TokenResponse:
    """Create a fresh DB session, rotatable refresh token, and signed JWT access token."""
    jti = uuid.uuid4().hex
    refresh_token, refresh_hash = generate_tenant_refresh_token(tenant_id)
    await repo.create_user_session(
        tenant_id=tenant_id,
        user_id=user_id,
        jti=jti,
        expires_minutes=container.settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        refresh_token_hash=refresh_hash,
        refresh_expires_days=container.settings.REFRESH_TOKEN_EXPIRE_DAYS,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    access_token = create_access_token(
        subject=str(user_id),
        tenant_id=str(tenant_id),
        role=role_name,
        jti=jti,
        settings=container.settings,
    )
    debug_token = (
        verification_debug_token
        if container.settings.EXPOSE_AUTH_DEBUG_TOKENS and not container.settings.is_production
        else None
    )
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=container.settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        tenant_id=tenant_id,
        user_id=user_id,
        role=role_name,
        email_verified=email_verified,
        organizations=_to_org_summaries(memberships),
        verification_debug_token=debug_token,
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_organization(
    payload: RegisterOrganizationRequest,
    request: Request,
    container: AppContainer = Depends(get_container),
) -> TokenResponse:
    """Register a user and initial tenant organization, emitting an email verification token."""
    ua, ip = _extract_client_meta(request)
    org_name = payload.organization_name or f"{payload.full_name.strip()} Workspace"
    org_slug = payload.organization_slug or f"org-{uuid.uuid4().hex[:10]}"

    async with container.database.system_session() as db_sess:
        repo = IdentityRepository(db_sess)
        org, user, role = await repo.create_organization_with_admin(
            org_name=org_name,
            org_slug=org_slug,
            admin_email=payload.email,
            admin_password=payload.password,
            admin_full_name=payload.full_name,
            role_name=SystemRole.ORGANIZATION_ADMIN.value,
            email_verified=False,
        )
        raw_verify_token = await repo.create_email_verification_token(
            tenant_id=org.id,
            user_id=user.id,
            email=user.email,
            expire_hours=container.settings.EMAIL_VERIFICATION_EXPIRE_HOURS,
        )
        token_resp = await _issue_session_and_tokens(
            repo=repo,
            container=container,
            tenant_id=org.id,
            user_id=user.id,
            role_name=role.name,
            email_verified=user.email_verified,
            memberships=[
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
            verification_debug_token=raw_verify_token,
        )
        await repo.record_audit_log(
            tenant_id=org.id,
            actor_user_id=user.id,
            action="organization_registered",
            resource_type="organization",
            resource_id=str(org.id),
            ip_address=ip,
        )

    container.email_delivery.send_auth_email(
        DispatchedEmail(
            recipient=user.email,
            kind="email_verification",
            subject="Verify your Dubai BizNavigator email address",
            token=raw_verify_token,
            tenant_id=str(org.id),
        )
    )
    return token_resp


@router.post("/verify-email", response_model=AuthMessageResponse)
async def verify_email(
    payload: VerifyEmailRequest,
    container: AppContainer = Depends(get_container),
) -> AuthMessageResponse:
    """Redeem single-use verification token and mark email verified across memberships."""
    token_hash = hash_one_time_token(payload.token.strip())
    async with container.database.system_session() as lookup_sess:
        lookup = await IdentityRepository(lookup_sess).lookup_email_token(token_hash)

    if lookup is None:
        raise AuthenticationError("Invalid or expired email verification token.")

    async with container.database.tenant_session(lookup.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        user = await repo.consume_email_verification_token(
            tenant_id=lookup.tenant_id,
            token_hash=token_hash,
        )
        await repo.record_audit_log(
            tenant_id=lookup.tenant_id,
            actor_user_id=user.id,
            action="email_verified",
            resource_type="user",
            resource_id=str(user.id),
        )
        email = user.email

    async with container.database.system_session() as lookup_sess:
        memberships = await IdentityRepository(lookup_sess).lookup_memberships_by_email(email)

    for m in memberships:
        if m.tenant_id != lookup.tenant_id:
            async with container.database.tenant_session(m.tenant_id) as sync_sess:
                await IdentityRepository(sync_sess).mark_email_verified_for_tenant(
                    tenant_id=m.tenant_id,
                    email=email,
                )

    return AuthMessageResponse(message="Email address verified successfully.")


@router.post("/resend-verification", response_model=AuthMessageResponse)
async def resend_verification(
    payload: ResendVerificationRequest,
    container: AppContainer = Depends(get_container),
) -> AuthMessageResponse:
    """Issue a new single-use email verification token without leaking account existence."""
    async with container.database.system_session() as lookup_sess:
        memberships = await IdentityRepository(lookup_sess).lookup_memberships_by_email(
            payload.email
        )

    active = [m for m in memberships if m.is_active]
    target = (
        next((m for m in active if m.tenant_id == payload.organization_id), None)
        if payload.organization_id
        else (active[0] if active else None)
    )
    if target is None:
        return AuthMessageResponse(
            message="If an active account matches that email, a verification link has been sent."
        )

    debug_tok: str | None = None
    async with container.database.tenant_session(target.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        raw_tok = await repo.create_email_verification_token(
            tenant_id=target.tenant_id,
            user_id=target.user_id,
            email=payload.email,
            expire_hours=container.settings.EMAIL_VERIFICATION_EXPIRE_HOURS,
        )
        if container.settings.EXPOSE_AUTH_DEBUG_TOKENS and not container.settings.is_production:
            debug_tok = raw_tok

    container.email_delivery.send_auth_email(
        DispatchedEmail(
            recipient=payload.email.lower().strip(),
            kind="email_verification",
            subject="Verify your Dubai BizNavigator email address",
            token=raw_tok,
            tenant_id=str(target.tenant_id),
        )
    )
    return AuthMessageResponse(
        message="If an active account matches that email, a verification link has been sent.",
        debug_token=debug_tok,
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    container: AppContainer = Depends(get_container),
) -> TokenResponse:
    """Authenticate an organization member and issue tenant-bound access + refresh tokens."""
    ua, ip = _extract_client_meta(request)

    async with container.database.system_session() as lookup_sess:
        memberships = await IdentityRepository(lookup_sess).lookup_memberships_by_email(
            payload.email
        )

    active_memberships = [m for m in memberships if m.is_active]
    target_tenant_id = payload.organization_id
    if target_tenant_id is None:
        if not active_memberships:
            raise AuthenticationError("Invalid email, password, or tenant scope.")
        target_tenant_id = active_memberships[0].tenant_id

    async with container.database.tenant_session(target_tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        user, role_name = await repo.authenticate_user(
            tenant_id=target_tenant_id,
            email=payload.email,
            plain_password=payload.password,
            require_email_verified=container.settings.EMAIL_VERIFICATION_REQUIRED,
        )
        token_resp = await _issue_session_and_tokens(
            repo=repo,
            container=container,
            tenant_id=target_tenant_id,
            user_id=user.id,
            role_name=role_name,
            email_verified=user.email_verified,
            memberships=(
                active_memberships
                if user.email_verified
                else [m for m in active_memberships if m.tenant_id == target_tenant_id]
            ),
            user_agent=ua,
            ip_address=ip,
        )
        await repo.record_audit_log(
            tenant_id=target_tenant_id,
            actor_user_id=user.id,
            action="user_logged_in",
            resource_type="user_session",
            resource_id=str(user.id),
            ip_address=ip,
        )
    return token_resp


@router.post("/refresh", response_model=TokenResponse)
async def refresh_session(
    payload: RefreshTokenRequest,
    request: Request,
    container: AppContainer = Depends(get_container),
) -> TokenResponse:
    """Rotate refresh token and renew access JWT; revokes all user sessions on replay."""
    ua, ip = _extract_client_meta(request)
    tenant_id, refresh_hash = parse_tenant_refresh_token(payload.refresh_token)
    reuse_detected = False

    async with container.database.tenant_session(tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        existing = await repo.get_session_by_refresh_hash(
            tenant_id=tenant_id,
            refresh_token_hash=refresh_hash,
        )
        if existing is None:
            raise AuthenticationError("Invalid refresh token.")

        now = datetime.now(UTC)
        if existing.revoked_at is not None:
            # Refresh token replay/reuse attack: revoke all active sessions for safety and commit
            await repo.revoke_all_user_sessions(tenant_id=tenant_id, user_id=existing.user_id)
            await repo.record_audit_log(
                tenant_id=tenant_id,
                actor_user_id=existing.user_id,
                action="refresh_token_reuse_detected",
                resource_type="user_session",
                resource_id=existing.jti,
                ip_address=ip,
            )
            reuse_detected = True
        else:
            if existing.refresh_expires_at is None or existing.refresh_expires_at <= now:
                raise AuthenticationError("Refresh token has expired.")

            user_role = await repo.get_user_with_role(
                tenant_id=tenant_id,
                user_id=existing.user_id,
            )
            if user_role is None:
                raise AuthenticationError("User lacks active membership in organization.")
            user, role_name = user_role

            existing.revoked_at = now
            token_resp = await _issue_session_and_tokens(
                repo=repo,
                container=container,
                tenant_id=tenant_id,
                user_id=user.id,
                role_name=role_name,
                email_verified=user.email_verified,
                memberships=[],
                user_agent=ua,
                ip_address=ip,
            )
            await repo.record_audit_log(
                tenant_id=tenant_id,
                actor_user_id=user.id,
                action="token_refreshed",
                resource_type="user_session",
                resource_id=existing.jti,
                ip_address=ip,
            )

    if reuse_detected:
        raise AuthenticationError(
            "Refresh token reuse detected. All sessions for this user have been revoked."
        )

    async with container.database.system_session() as lookup_sess:
        memberships = await IdentityRepository(lookup_sess).lookup_memberships_by_email(user.email)
    token_resp.organizations = _to_org_summaries(memberships)
    return token_resp


@router.post("/switch-organization", response_model=TokenResponse)
async def switch_organization(
    payload: SwitchOrganizationRequest,
    request: Request,
    auth: AuthContext = Depends(get_auth_context),
    container: AppContainer = Depends(get_container),
) -> TokenResponse:
    """Issue a new JWT session bound to another organization where caller holds active membership."""
    ua, ip = _extract_client_meta(request)

    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        current_user = await IdentityRepository(db_sess).get_user_by_id(
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
        )
        if current_user is None:
            raise AuthenticationError("Authenticated user no longer exists.")
        if not current_user.email_verified:
            raise AuthenticationError(
                "Email address must be verified before switching organizations."
            )
        email = current_user.email

    async with container.database.system_session() as lookup_sess:
        memberships = await IdentityRepository(lookup_sess).lookup_memberships_by_email(email)

    target = next(
        (m for m in memberships if m.is_active and m.tenant_id == payload.organization_id),
        None,
    )
    if target is None:
        raise AuthenticationError("User lacks active membership in target organization.")

    async with container.database.tenant_session(target.tenant_id) as target_sess:
        repo = IdentityRepository(target_sess)
        user_role = await repo.get_user_with_role(
            tenant_id=target.tenant_id,
            user_id=target.user_id,
        )
        if user_role is None:
            raise AuthenticationError("Membership in target organization is inactive.")
        target_user, role_name = user_role
        if not target_user.email_verified:
            raise AuthenticationError(
                "Target organization account email must be verified before switching."
            )
        token_resp = await _issue_session_and_tokens(
            repo=repo,
            container=container,
            tenant_id=target.tenant_id,
            user_id=target_user.id,
            role_name=role_name,
            email_verified=target_user.email_verified,
            memberships=memberships,
            user_agent=ua,
            ip_address=ip,
        )
        await repo.record_audit_log(
            tenant_id=target.tenant_id,
            actor_user_id=target_user.id,
            action="organization_switched",
            resource_type="organization",
            resource_id=str(target.tenant_id),
            ip_address=ip,
        )
    return token_resp


@router.post("/password-reset/request", response_model=AuthMessageResponse)
async def request_password_reset(
    payload: PasswordResetRequest,
    container: AppContainer = Depends(get_container),
) -> AuthMessageResponse:
    """Create a single-use expiring password reset token without revealing account existence."""
    async with container.database.system_session() as lookup_sess:
        memberships = await IdentityRepository(lookup_sess).lookup_memberships_by_email(
            payload.email
        )

    active = [m for m in memberships if m.is_active]
    target = (
        next((m for m in active if m.tenant_id == payload.organization_id), None)
        if payload.organization_id
        else (active[0] if active else None)
    )
    if target is None:
        return AuthMessageResponse(
            message="If an account exists for that email, a password reset link has been sent."
        )

    debug_tok: str | None = None
    async with container.database.tenant_session(target.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        raw_tok = await repo.create_password_reset_token(
            tenant_id=target.tenant_id,
            user_id=target.user_id,
            email=payload.email,
            expire_minutes=container.settings.PASSWORD_RESET_EXPIRE_MINUTES,
        )
        await repo.record_audit_log(
            tenant_id=target.tenant_id,
            actor_user_id=target.user_id,
            action="password_reset_requested",
            resource_type="user",
            resource_id=str(target.user_id),
        )
        if container.settings.EXPOSE_AUTH_DEBUG_TOKENS and not container.settings.is_production:
            debug_tok = raw_tok

    container.email_delivery.send_auth_email(
        DispatchedEmail(
            recipient=payload.email.lower().strip(),
            kind="password_reset",
            subject="Reset your Dubai BizNavigator password",
            token=raw_tok,
            tenant_id=str(target.tenant_id),
        )
    )
    return AuthMessageResponse(
        message="If an account exists for that email, a password reset link has been sent.",
        debug_token=debug_tok,
    )


@router.post("/password-reset/confirm", response_model=AuthMessageResponse)
async def confirm_password_reset(
    payload: PasswordResetConfirmRequest,
    container: AppContainer = Depends(get_container),
) -> AuthMessageResponse:
    """Redeem password reset token, update credentials, and revoke all existing sessions."""
    token_hash = hash_one_time_token(payload.token.strip())
    async with container.database.system_session() as lookup_sess:
        lookup = await IdentityRepository(lookup_sess).lookup_reset_token(token_hash)

    if lookup is None:
        raise AuthenticationError("Invalid or expired password reset token.")

    new_pw_hash = hash_password(payload.new_password)
    async with container.database.tenant_session(lookup.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        user, revoked_count = await repo.consume_password_reset_token(
            tenant_id=lookup.tenant_id,
            token_hash=token_hash,
            new_password_hash=new_pw_hash,
        )
        await repo.record_audit_log(
            tenant_id=lookup.tenant_id,
            actor_user_id=user.id,
            action="password_reset_completed",
            resource_type="user",
            resource_id=str(user.id),
            details={"sessions_revoked": revoked_count},
        )
        email = user.email

    async with container.database.system_session() as lookup_sess:
        memberships = await IdentityRepository(lookup_sess).lookup_memberships_by_email(email)

    for m in memberships:
        if m.tenant_id != lookup.tenant_id:
            async with container.database.tenant_session(m.tenant_id) as sync_sess:
                await IdentityRepository(sync_sess).sync_password_and_revoke_for_tenant(
                    tenant_id=m.tenant_id,
                    email=email,
                    new_password_hash=new_pw_hash,
                )

    return AuthMessageResponse(
        message="Password updated successfully. Existing sessions have been revoked."
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    auth: AuthContext = Depends(get_auth_context),
    container: AppContainer = Depends(get_container),
) -> None:
    """Revoke the active JWT session (`jti`) inside tenant database scope."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        await repo.revoke_session(tenant_id=auth.tenant_id, jti=auth.jti)
        await repo.record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            action="user_logged_out",
            resource_type="user_session",
            resource_id=auth.jti,
        )


@router.get("/sessions", response_model=list[UserSessionResponse])
async def list_sessions(
    auth: AuthContext = Depends(get_auth_context),
    container: AppContainer = Depends(get_container),
) -> list[UserSessionResponse]:
    """List sessions for the authenticated user inside the active organization."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        rows = await IdentityRepository(db_sess).list_user_sessions(
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
        )
        return [
            UserSessionResponse(
                id=row.id,
                jti=row.jti,
                created_at=row.created_at,
                expires_at=row.expires_at,
                revoked_at=row.revoked_at,
                user_agent=row.user_agent,
                ip_address=row.ip_address,
                is_current=row.jti == auth.jti,
            )
            for row in rows
        ]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_specific_session(
    session_id: uuid.UUID,
    auth: AuthContext = Depends(get_auth_context),
    container: AppContainer = Depends(get_container),
) -> None:
    """Revoke a specific session belonging to the authenticated user."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        await repo.revoke_session_by_id(
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            session_id=session_id,
        )
        await repo.record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            action="session_revoked",
            resource_type="user_session",
            resource_id=str(session_id),
        )


@router.post("/sessions/revoke-all", response_model=AuthMessageResponse)
async def revoke_all_sessions(
    auth: AuthContext = Depends(get_auth_context),
    container: AppContainer = Depends(get_container),
) -> AuthMessageResponse:
    """Revoke all active sessions for the caller in the current tenant."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        revoked = await repo.revoke_all_user_sessions(
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
        )
        await repo.record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            action="all_sessions_revoked",
            resource_type="user",
            resource_id=str(auth.user_id),
            details={"sessions_revoked": revoked},
        )
    return AuthMessageResponse(message=f"Revoked {revoked} active session(s).")


@router.get("/me", response_model=AuthenticatedPrincipalResponse)
async def get_current_principal(
    auth: AuthContext = Depends(get_auth_context),
    container: AppContainer = Depends(get_container),
) -> AuthenticatedPrincipalResponse:
    """Return verified identity, permissions, and org memberships derived from JWT + DB."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        user = await IdentityRepository(db_sess).get_user_by_id(
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
        )
        if user is None:
            raise NotFoundError("Authenticated user profile not found.")
        email = user.email
        full_name = user.full_name
        email_verified = user.email_verified

    async with container.database.system_session() as lookup_sess:
        memberships = await IdentityRepository(lookup_sess).lookup_memberships_by_email(email)

    visible_memberships = (
        memberships
        if email_verified
        else [m for m in memberships if m.tenant_id == auth.tenant_id]
    )
    perms = sorted(p.value for p in get_permissions_for_role(auth.role))
    return AuthenticatedPrincipalResponse(
        user_id=auth.user_id,
        tenant_id=auth.tenant_id,
        role=auth.role,
        session_jti=auth.jti,
        email=email,
        full_name=full_name,
        email_verified=email_verified,
        permissions=perms,
        organizations=_to_org_summaries(visible_memberships),
    )


@router.patch("/me", response_model=AuthenticatedPrincipalResponse)
async def update_profile(
    payload: ProfileUpdateRequest,
    auth: AuthContext = Depends(get_auth_context),
    container: AppContainer = Depends(get_container),
) -> AuthenticatedPrincipalResponse:
    """Update profile fields for the authenticated user."""
    async with container.database.tenant_session(auth.tenant_id) as db_sess:
        repo = IdentityRepository(db_sess)
        user = await repo.update_user_profile(
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            full_name=payload.full_name,
        )
        await repo.record_audit_log(
            tenant_id=auth.tenant_id,
            actor_user_id=auth.user_id,
            action="profile_updated",
            resource_type="user",
            resource_id=str(auth.user_id),
        )
        email = user.email
        full_name = user.full_name
        email_verified = user.email_verified

    async with container.database.system_session() as lookup_sess:
        memberships = await IdentityRepository(lookup_sess).lookup_memberships_by_email(email)

    visible_memberships = (
        memberships
        if email_verified
        else [m for m in memberships if m.tenant_id == auth.tenant_id]
    )
    return AuthenticatedPrincipalResponse(
        user_id=auth.user_id,
        tenant_id=auth.tenant_id,
        role=auth.role,
        session_jti=auth.jti,
        email=email,
        full_name=full_name,
        email_verified=email_verified,
        permissions=sorted(p.value for p in get_permissions_for_role(auth.role)),
        organizations=_to_org_summaries(visible_memberships),
    )


@router.get("/oidc/providers", response_model=list[OIDCProviderResponse])
async def list_oidc_providers(
    container: AppContainer = Depends(get_container),
) -> list[OIDCProviderResponse]:
    """List enabled external OAuth2/OIDC sign-in providers."""
    return [
        OIDCProviderResponse(
            name=p.name,
            display_name=p.display_name,
            issuer=p.issuer,
            client_id=p.client_id,
            authorization_endpoint=p.authorization_endpoint,
        )
        for p in container.oidc_verifier.list_providers()
    ]


@router.post("/oidc/{provider}/callback", response_model=TokenResponse)
async def oidc_callback(
    provider: str,
    payload: OIDCCallbackRequest,
    request: Request,
    container: AppContainer = Depends(get_container),
) -> TokenResponse:
    """Authenticate or provision an organization user via a signed OIDC ID token."""
    ua, ip = _extract_client_meta(request)
    claims = container.oidc_verifier.verify_id_token(
        provider_name=provider,
        id_token=payload.id_token,
    )

    async with container.database.system_session() as lookup_sess:
        lookup_repo = IdentityRepository(lookup_sess)
        existing_link = await lookup_repo.lookup_oidc_identity(
            provider=claims.provider,
            subject=claims.subject,
        )
        memberships = await lookup_repo.lookup_memberships_by_email(claims.email)

    active_memberships = [m for m in memberships if m.is_active]
    target_tenant_id: uuid.UUID | None = None
    target_user_id: uuid.UUID | None = None

    if payload.organization_id is not None:
        if (existing_link is None or existing_link.tenant_id != payload.organization_id) and not claims.email_verified:
            raise AuthenticationError(
                "OIDC email must be verified before matching or linking an existing account."
            )
        matched = next(
            (m for m in active_memberships if m.tenant_id == payload.organization_id),
            None,
        )
        if matched is None:
            raise AuthenticationError("OIDC identity does not belong to target organization.")
        target_tenant_id = matched.tenant_id
        target_user_id = matched.user_id
    elif existing_link is not None:
        target_tenant_id = existing_link.tenant_id
        target_user_id = existing_link.user_id
    elif active_memberships:
        if not claims.email_verified:
            raise AuthenticationError(
                "OIDC email must be verified before matching or linking an existing account."
            )
        target_tenant_id = active_memberships[0].tenant_id
        target_user_id = active_memberships[0].user_id

    if target_tenant_id is not None and target_user_id is not None:
        async with container.database.tenant_session(target_tenant_id) as db_sess:
            repo = IdentityRepository(db_sess)
            user_role = await repo.get_user_with_role(
                tenant_id=target_tenant_id,
                user_id=target_user_id,
            )
            if user_role is None:
                raise AuthenticationError("OIDC user lacks active organization membership.")
            user, role_name = user_role
            await repo.link_oidc_identity(
                tenant_id=target_tenant_id,
                user_id=user.id,
                provider=claims.provider,
                provider_subject=claims.subject,
                email=claims.email,
                claims_json=claims.raw_claims,
            )
            if claims.email_verified:
                await repo.mark_email_verified_for_tenant(
                    tenant_id=target_tenant_id,
                    email=claims.email,
                )
            token_resp = await _issue_session_and_tokens(
                repo=repo,
                container=container,
                tenant_id=target_tenant_id,
                user_id=user.id,
                role_name=role_name,
                email_verified=bool(user.email_verified or claims.email_verified),
                memberships=active_memberships,
                user_agent=ua,
                ip_address=ip,
            )
            await repo.record_audit_log(
                tenant_id=target_tenant_id,
                actor_user_id=user.id,
                action="oidc_logged_in",
                resource_type="oauth_identity",
                resource_id=f"{claims.provider}:{claims.subject}",
                ip_address=ip,
            )
        return token_resp

    # First-time OIDC user onboarding: create organization and link federated identity
    org_name = payload.organization_name or f"{claims.full_name} Workspace"
    org_slug = payload.organization_slug or f"oidc-{uuid.uuid4().hex[:10]}"
    async with container.database.system_session() as db_sess:
        repo = IdentityRepository(db_sess)
        org, user, role = await repo.create_organization_with_admin(
            org_name=org_name,
            org_slug=org_slug,
            admin_email=claims.email,
            admin_password=uuid.uuid4().hex + "Aa1!",
            admin_full_name=claims.full_name,
            role_name=SystemRole.ORGANIZATION_ADMIN.value,
            email_verified=claims.email_verified,
        )
        await repo.link_oidc_identity(
            tenant_id=org.id,
            user_id=user.id,
            provider=claims.provider,
            provider_subject=claims.subject,
            email=claims.email,
            claims_json=claims.raw_claims,
        )
        token_resp = await _issue_session_and_tokens(
            repo=repo,
            container=container,
            tenant_id=org.id,
            user_id=user.id,
            role_name=role.name,
            email_verified=user.email_verified,
            memberships=[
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
            action="oidc_organization_registered",
            resource_type="organization",
            resource_id=str(org.id),
            ip_address=ip,
        )
    return token_resp
