"""Identity, organization, invitation, session revocation, and audit log repositories."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from app.core.logging import redact_sensitive_value
from app.core.rbac import (
    ROLE_RANK,
    SystemRole,
    assert_can_assign_role,
    parse_system_role,
)
from app.core.security import generate_opaque_token, hash_password, verify_password
from app.models.identity import (
    AuditLog,
    EmailVerificationToken,
    OAuthIdentity,
    Organization,
    OrganizationInvitation,
    OrganizationMember,
    PasswordResetToken,
    Role,
    User,
    UserSession,
)


@dataclass(frozen=True)
class MembershipLookup:
    """Tenant discovery record returned by SECURITY DEFINER email lookup."""

    tenant_id: uuid.UUID
    user_id: uuid.UUID
    org_name: str
    org_slug: str
    role_name: str
    is_active: bool


@dataclass(frozen=True)
class TokenTenantLookup:
    """Tenant discovery record for verification or password-reset token redemption."""

    tenant_id: uuid.UUID
    token_id: uuid.UUID
    user_id: uuid.UUID
    email: str


@dataclass(frozen=True)
class InvitationTenantLookup:
    """Tenant discovery record for organization invitation token acceptance."""

    tenant_id: uuid.UUID
    invitation_id: uuid.UUID
    organization_id: uuid.UUID
    email: str


@dataclass(frozen=True)
class OIDCIdentityLookup:
    """Tenant discovery record for a previously linked external OIDC identity."""

    tenant_id: uuid.UUID
    identity_id: uuid.UUID
    user_id: uuid.UUID
    email: str


@dataclass(frozen=True)
class MemberSummary:
    """Joined organization member row returned inside tenant scope."""

    member_id: uuid.UUID
    user_id: uuid.UUID
    email: str
    full_name: str
    role_name: str
    is_active: bool
    email_verified: bool
    joined_at: datetime


class IdentityRepository:
    """Handles tenant creation, user auth, invitations, RBAC, sessions, and audit logs."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def ensure_role(self, name: str, description: str = "") -> Role:
        """Fetch or create a canonical RBAC role."""
        res = await self._session.execute(select(Role).where(Role.name == name))
        role = res.scalar_one_or_none()
        if role is not None:
            return role
        role = Role(name=name, description=description, is_system=True)
        self._session.add(role)
        await self._session.flush()
        return role

    async def lookup_memberships_by_email(self, email: str) -> list[MembershipLookup]:
        """Resolve organization memberships for an email without weakening users RLS."""
        rows = (
            await self._session.execute(
                text(
                    "SELECT tenant_id, user_id, org_name, org_slug, role_name, is_active "
                    "FROM auth_lookup_memberships_by_email(:email)"
                ),
                {"email": email.lower().strip()},
            )
        ).all()
        return [
            MembershipLookup(
                tenant_id=row.tenant_id,
                user_id=row.user_id,
                org_name=row.org_name,
                org_slug=row.org_slug,
                role_name=row.role_name,
                is_active=row.is_active,
            )
            for row in rows
        ]

    async def lookup_email_token(self, token_hash: str) -> TokenTenantLookup | None:
        """Discover tenant owning a hashed email verification token."""
        row = (
            await self._session.execute(
                text(
                    "SELECT tenant_id, token_id, user_id, email "
                    "FROM auth_lookup_email_token(:token_hash)"
                ),
                {"token_hash": token_hash},
            )
        ).first()
        if row is None:
            return None
        return TokenTenantLookup(
            tenant_id=row.tenant_id,
            token_id=row.token_id,
            user_id=row.user_id,
            email=row.email,
        )

    async def lookup_reset_token(self, token_hash: str) -> TokenTenantLookup | None:
        """Discover tenant owning a hashed password reset token."""
        row = (
            await self._session.execute(
                text(
                    "SELECT tenant_id, token_id, user_id, email "
                    "FROM auth_lookup_reset_token(:token_hash)"
                ),
                {"token_hash": token_hash},
            )
        ).first()
        if row is None:
            return None
        return TokenTenantLookup(
            tenant_id=row.tenant_id,
            token_id=row.token_id,
            user_id=row.user_id,
            email=row.email,
        )

    async def lookup_invitation_token(self, token_hash: str) -> InvitationTenantLookup | None:
        """Discover tenant owning a hashed organization invitation token."""
        row = (
            await self._session.execute(
                text(
                    "SELECT tenant_id, invitation_id, organization_id, email "
                    "FROM auth_lookup_invitation_token(:token_hash)"
                ),
                {"token_hash": token_hash},
            )
        ).first()
        if row is None:
            return None
        return InvitationTenantLookup(
            tenant_id=row.tenant_id,
            invitation_id=row.invitation_id,
            organization_id=row.organization_id,
            email=row.email,
        )

    async def lookup_oidc_identity(
        self, *, provider: str, subject: str
    ) -> OIDCIdentityLookup | None:
        """Discover tenant owning a linked external OIDC identity."""
        row = (
            await self._session.execute(
                text(
                    "SELECT tenant_id, identity_id, user_id, email "
                    "FROM auth_lookup_oidc_identity(:provider, :subject)"
                ),
                {"provider": provider, "subject": subject},
            )
        ).first()
        if row is None:
            return None
        return OIDCIdentityLookup(
            tenant_id=row.tenant_id,
            identity_id=row.identity_id,
            user_id=row.user_id,
            email=row.email,
        )

    async def create_organization_with_admin(
        self,
        *,
        org_name: str,
        org_slug: str,
        admin_email: str,
        admin_password: str | None = None,
        admin_password_hash: str | None = None,
        admin_full_name: str,
        role_name: str = SystemRole.ORGANIZATION_ADMIN.value,
        email_verified: bool = False,
    ) -> tuple[Organization, User, Role]:
        """Provision a new tenant organization, role assignment, and initial administrator."""
        normalized_slug = org_slug.lower().strip()
        existing = await self._session.execute(
            select(Organization).where(Organization.slug == normalized_slug)
        )
        if existing.scalar_one_or_none() is not None:
            raise ConflictError(f"Organization slug '{normalized_slug}' already exists.")

        if admin_password_hash is None:
            if not admin_password:
                raise ValidationError("A password is required to provision organization admin.")
            admin_password_hash = hash_password(admin_password)

        org_id = uuid.uuid4()
        # Bind transaction-local RLS context BEFORE inserting Organization
        await self._session.execute(
            text("SELECT set_config('app.current_tenant_id', :tid, true)"),
            {"tid": str(org_id)},
        )

        org = Organization(id=org_id, name=org_name.strip(), slug=normalized_slug)
        self._session.add(org)
        await self._session.flush()

        role = await self.ensure_role(role_name, "Organization administrator")
        now = datetime.now(UTC)
        user = User(
            id=uuid.uuid4(),
            tenant_id=org.id,
            email=admin_email.lower().strip(),
            password_hash=admin_password_hash,
            full_name=admin_full_name.strip(),
            is_active=True,
            email_verified=email_verified,
            email_verified_at=now if email_verified else None,
        )
        self._session.add(user)
        await self._session.flush()

        member = OrganizationMember(
            tenant_id=org.id,
            organization_id=org.id,
            user_id=user.id,
            role_id=role.id,
        )
        self._session.add(member)
        await self._session.flush()
        return org, user, role

    async def authenticate_user(
        self,
        *,
        tenant_id: uuid.UUID,
        email: str,
        plain_password: str,
        require_email_verified: bool = False,
    ) -> tuple[User, str]:
        """Verify user credentials, email verification, and active membership in tenant."""
        stmt = select(User).where(
            User.tenant_id == tenant_id,
            func.lower(User.email) == email.lower().strip(),
            User.is_active.is_(True),
        )
        user = (await self._session.execute(stmt)).scalar_one_or_none()
        if user is None or not verify_password(plain_password, user.password_hash):
            raise AuthenticationError("Invalid email, password, or tenant scope.")

        if require_email_verified and not user.email_verified:
            raise AuthenticationError(
                "Email address has not been verified. Please verify your email before signing in."
            )

        member_stmt = (
            select(Role.name)
            .join(OrganizationMember, OrganizationMember.role_id == Role.id)
            .join(Organization, Organization.id == OrganizationMember.organization_id)
            .where(
                OrganizationMember.tenant_id == tenant_id,
                OrganizationMember.organization_id == tenant_id,
                Organization.status == "active",
                OrganizationMember.user_id == user.id,
            )
        )
        role_name = (await self._session.execute(member_stmt)).scalar_one_or_none()
        if role_name is None:
            raise AuthenticationError("User lacks active membership in organization.")

        user.last_login_at = datetime.now(UTC)
        await self._session.flush()
        return user, role_name

    async def get_user_by_id(self, *, tenant_id: uuid.UUID, user_id: uuid.UUID) -> User | None:
        """Load tenant-scoped user profile."""
        stmt = select(User).where(User.tenant_id == tenant_id, User.id == user_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_user_with_role(
        self, *, tenant_id: uuid.UUID, user_id: uuid.UUID
    ) -> tuple[User, str] | None:
        """Fetch active user and current organization role."""
        stmt = (
            select(User, Role.name)
            .join(OrganizationMember, OrganizationMember.user_id == User.id)
            .join(Role, Role.id == OrganizationMember.role_id)
            .join(Organization, Organization.id == OrganizationMember.organization_id)
            .where(
                User.tenant_id == tenant_id,
                User.id == user_id,
                User.is_active.is_(True),
                OrganizationMember.tenant_id == tenant_id,
                OrganizationMember.organization_id == tenant_id,
                Organization.status == "active",
            )
        )
        row = (await self._session.execute(stmt)).first()
        if row is None:
            return None
        return row[0], str(row[1])

    async def update_user_profile(
        self,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        full_name: str,
    ) -> User:
        """Update tenant-scoped user's display name."""
        user = await self.get_user_by_id(tenant_id=tenant_id, user_id=user_id)
        if user is None:
            raise NotFoundError("User not found.")
        user.full_name = full_name.strip()
        await self._session.flush()
        return user

    async def create_user_session(
        self,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        jti: str,
        expires_minutes: int,
        refresh_token_hash: str | None = None,
        refresh_expires_days: int = 7,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> UserSession:
        """Persist active JWT + refresh session reference for revocation and rotation checks."""
        now = datetime.now(UTC)
        sess = UserSession(
            tenant_id=tenant_id,
            user_id=user_id,
            jti=jti,
            refresh_token_hash=refresh_token_hash,
            refresh_expires_at=(
                now + timedelta(days=refresh_expires_days) if refresh_token_hash else None
            ),
            user_agent=user_agent[:255] if user_agent else None,
            ip_address=ip_address[:64] if ip_address else None,
            expires_at=now + timedelta(minutes=expires_minutes),
        )
        self._session.add(sess)
        await self._session.flush()
        return sess

    async def verify_active_session(
        self, *, tenant_id: uuid.UUID, user_id: uuid.UUID, jti: str
    ) -> bool:
        """Confirm JWT session exists, is unrevoked, non-expired, and user has active membership."""
        return (
            await self.resolve_active_session_role(tenant_id=tenant_id, user_id=user_id, jti=jti)
        ) is not None

    async def resolve_active_session_role(
        self,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        jti: str,
        require_email_verified: bool = False,
    ) -> str | None:
        """Return DB-current RBAC role when JWT session & membership are valid, else None."""
        now = datetime.now(UTC)
        stmt = select(UserSession).where(
            UserSession.tenant_id == tenant_id,
            UserSession.user_id == user_id,
            UserSession.jti == jti,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
        )
        session_row = (await self._session.execute(stmt)).scalar_one_or_none()
        if session_row is None:
            return None

        member_stmt = (
            select(Role.name)
            .join(OrganizationMember, OrganizationMember.role_id == Role.id)
            .join(Organization, Organization.id == OrganizationMember.organization_id)
            .join(User, User.id == OrganizationMember.user_id)
            .where(
                OrganizationMember.tenant_id == tenant_id,
                OrganizationMember.organization_id == tenant_id,
                Organization.status == "active",
                OrganizationMember.user_id == user_id,
                User.is_active.is_(True),
                User.tenant_id == tenant_id,
            )
        )
        if require_email_verified:
            member_stmt = member_stmt.where(User.email_verified.is_(True))
        return (await self._session.execute(member_stmt)).scalar_one_or_none()

    async def get_session_by_refresh_hash(
        self, *, tenant_id: uuid.UUID, refresh_token_hash: str
    ) -> UserSession | None:
        """Locate UserSession matching a refresh token digest inside tenant scope."""
        stmt = select(UserSession).where(
            UserSession.tenant_id == tenant_id,
            UserSession.refresh_token_hash == refresh_token_hash,
        )
        return (await self._session.execute(stmt.with_for_update())).scalar_one_or_none()

    async def list_user_sessions(
        self, *, tenant_id: uuid.UUID, user_id: uuid.UUID
    ) -> Sequence[UserSession]:
        """List recent sessions (active and revoked) belonging to a user."""
        stmt = (
            select(UserSession)
            .where(UserSession.tenant_id == tenant_id, UserSession.user_id == user_id)
            .order_by(UserSession.created_at.desc())
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def revoke_session(self, *, tenant_id: uuid.UUID, jti: str) -> None:
        """Mark a JWT session token as revoked by its JTI."""
        stmt = select(UserSession).where(
            UserSession.tenant_id == tenant_id,
            UserSession.jti == jti,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is not None and row.revoked_at is None:
            row.revoked_at = datetime.now(UTC)
            await self._session.flush()

    async def revoke_session_by_id(
        self, *, tenant_id: uuid.UUID, user_id: uuid.UUID, session_id: uuid.UUID
    ) -> bool:
        """Revoke a specific user session by row ID."""
        stmt = select(UserSession).where(
            UserSession.tenant_id == tenant_id,
            UserSession.user_id == user_id,
            UserSession.id == session_id,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Session not found.")
        if row.revoked_at is None:
            row.revoked_at = datetime.now(UTC)
            await self._session.flush()
            return True
        return False

    async def revoke_all_user_sessions(
        self, *, tenant_id: uuid.UUID, user_id: uuid.UUID, except_jti: str | None = None
    ) -> int:
        """Revoke all active sessions for a user inside tenant scope."""
        stmt = select(UserSession).where(
            UserSession.tenant_id == tenant_id,
            UserSession.user_id == user_id,
            UserSession.revoked_at.is_(None),
        )
        if except_jti:
            stmt = stmt.where(UserSession.jti != except_jti)
        rows = (await self._session.execute(stmt)).scalars().all()
        now = datetime.now(UTC)
        for row in rows:
            row.revoked_at = now
        await self._session.flush()
        return len(rows)

    async def create_email_verification_token(
        self,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        email: str,
        expire_hours: int,
    ) -> str:
        """Issue a single-use email verification token, invalidating prior unused ones."""
        now = datetime.now(UTC)
        prior_stmt = select(EmailVerificationToken).where(
            EmailVerificationToken.tenant_id == tenant_id,
            EmailVerificationToken.user_id == user_id,
            EmailVerificationToken.used_at.is_(None),
        )
        for prior in (await self._session.execute(prior_stmt)).scalars().all():
            prior.used_at = now

        raw_token, token_hash = generate_opaque_token()
        row = EmailVerificationToken(
            tenant_id=tenant_id,
            user_id=user_id,
            email=email.lower().strip(),
            token_hash=token_hash,
            expires_at=now + timedelta(hours=expire_hours),
        )
        self._session.add(row)
        await self._session.flush()
        return raw_token

    async def consume_email_verification_token(
        self, *, tenant_id: uuid.UUID, token_hash: str
    ) -> User:
        """Verify and consume an email verification token inside tenant RLS scope."""
        now = datetime.now(UTC)
        stmt = select(EmailVerificationToken).where(
            EmailVerificationToken.tenant_id == tenant_id,
            EmailVerificationToken.token_hash == token_hash,
        )
        row = (await self._session.execute(stmt.with_for_update())).scalar_one_or_none()
        if row is None or row.used_at is not None or row.expires_at <= now:
            raise AuthenticationError("Invalid or expired email verification token.")

        user = await self.get_user_by_id(tenant_id=tenant_id, user_id=row.user_id)
        if user is None or not user.is_active or user.email.lower().strip() != row.email:
            raise AuthenticationError("Associated account is unavailable or changed.")
        row.used_at = now
        user.email_verified = True
        user.email_verified_at = now
        await self._session.flush()
        return user

    async def mark_email_verified_for_tenant(self, *, tenant_id: uuid.UUID, email: str) -> None:
        """Synchronize verified email flag across matching user record inside tenant."""
        stmt = select(User).where(
            User.tenant_id == tenant_id,
            func.lower(User.email) == email.lower().strip(),
        )
        user = (await self._session.execute(stmt)).scalar_one_or_none()
        if user is not None and not user.email_verified:
            user.email_verified = True
            user.email_verified_at = datetime.now(UTC)
            await self._session.flush()

    async def create_password_reset_token(
        self,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        email: str,
        expire_minutes: int,
    ) -> str:
        """Issue a single-use password reset token."""
        now = datetime.now(UTC)
        prior_stmt = select(PasswordResetToken).where(
            PasswordResetToken.tenant_id == tenant_id,
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
        )
        for prior in (await self._session.execute(prior_stmt)).scalars().all():
            prior.used_at = now

        raw_token, token_hash = generate_opaque_token()
        row = PasswordResetToken(
            tenant_id=tenant_id,
            user_id=user_id,
            email=email.lower().strip(),
            token_hash=token_hash,
            expires_at=now + timedelta(minutes=expire_minutes),
        )
        self._session.add(row)
        await self._session.flush()
        return raw_token

    async def consume_password_reset_token(
        self,
        *,
        tenant_id: uuid.UUID,
        token_hash: str,
        new_password_hash: str,
    ) -> tuple[User, int]:
        """Validate reset token, update password, and revoke active sessions in tenant."""
        now = datetime.now(UTC)
        stmt = select(PasswordResetToken).where(
            PasswordResetToken.tenant_id == tenant_id,
            PasswordResetToken.token_hash == token_hash,
        )
        row = (await self._session.execute(stmt.with_for_update())).scalar_one_or_none()
        if row is None or row.used_at is not None or row.expires_at <= now:
            raise AuthenticationError("Invalid or expired password reset token.")

        user = await self.get_user_by_id(tenant_id=tenant_id, user_id=row.user_id)
        if user is None or not user.is_active or user.email.lower().strip() != row.email:
            raise AuthenticationError("Associated account is unavailable or changed.")
        row.used_at = now
        user.password_hash = new_password_hash
        user.email_verified = True
        user.email_verified_at = user.email_verified_at or now
        revoked = await self.revoke_all_user_sessions(tenant_id=tenant_id, user_id=user.id)
        await self._session.flush()
        return user, revoked

    async def sync_password_and_revoke_for_tenant(
        self, *, tenant_id: uuid.UUID, email: str, new_password_hash: str
    ) -> int:
        """Propagate password reset and session revocation across secondary tenant memberships."""
        stmt = select(User).where(
            User.tenant_id == tenant_id,
            func.lower(User.email) == email.lower().strip(),
        )
        user = (await self._session.execute(stmt)).scalar_one_or_none()
        if user is None:
            return 0
        user.password_hash = new_password_hash
        return await self.revoke_all_user_sessions(tenant_id=tenant_id, user_id=user.id)

    async def get_organization(self, *, tenant_id: uuid.UUID) -> Organization:
        """Load the current tenant organization."""
        stmt = select(Organization).where(Organization.id == tenant_id)
        org = (await self._session.execute(stmt)).scalar_one_or_none()
        if org is None:
            raise NotFoundError("Organization not found.")
        return org

    async def update_organization(
        self,
        *,
        tenant_id: uuid.UUID,
        name: str | None = None,
        data_region: str | None = None,
        settings_json: dict[str, Any] | None = None,
    ) -> Organization:
        """Update tenant organization settings."""
        org = await self.get_organization(tenant_id=tenant_id)
        if name is not None:
            org.name = name.strip()
        if data_region is not None:
            org.data_region = data_region.strip()
        if settings_json is not None:
            merged = dict(org.settings_json or {})
            merged.update(settings_json)
            org.settings_json = merged
        await self._session.flush()
        return org

    async def list_organization_members(self, *, tenant_id: uuid.UUID) -> list[MemberSummary]:
        """List all members of the organization with their current RBAC role."""
        stmt = (
            select(OrganizationMember, User, Role)
            .join(User, User.id == OrganizationMember.user_id)
            .join(Role, Role.id == OrganizationMember.role_id)
            .where(
                OrganizationMember.tenant_id == tenant_id,
                OrganizationMember.organization_id == tenant_id,
            )
            .order_by(OrganizationMember.created_at.asc())
        )
        rows = (await self._session.execute(stmt)).all()
        return [
            MemberSummary(
                member_id=member.id,
                user_id=user.id,
                email=user.email,
                full_name=user.full_name,
                role_name=role.name,
                is_active=user.is_active,
                email_verified=user.email_verified,
                joined_at=member.created_at,
            )
            for member, user, role in rows
        ]

    async def _lock_membership_changes(self, tenant_id: uuid.UUID) -> None:
        result = await self._session.execute(
            select(Organization.id)
            .where(Organization.id == tenant_id, Organization.status == "active")
            .with_for_update()
        )
        if result.scalar_one_or_none() is None:
            raise AuthorizationError("Organization is unavailable for membership changes.")

    async def _count_admins(self, *, tenant_id: uuid.UUID) -> int:
        stmt = (
            select(func.count(OrganizationMember.id))
            .join(Role, Role.id == OrganizationMember.role_id)
            .join(User, User.id == OrganizationMember.user_id)
            .where(
                OrganizationMember.tenant_id == tenant_id,
                OrganizationMember.organization_id == tenant_id,
                User.is_active.is_(True),
                or_(
                    Role.name == SystemRole.ORGANIZATION_ADMIN.value,
                    Role.name == SystemRole.PLATFORM_ADMIN.value,
                ),
            )
        )
        return int((await self._session.execute(stmt)).scalar_one())

    async def update_member_role(
        self,
        *,
        tenant_id: uuid.UUID,
        actor_role: str,
        member_id: uuid.UUID,
        target_role_name: str,
    ) -> MemberSummary:
        """Assign a new RBAC role to an existing organization member with escalation checks."""
        target_role_enum = assert_can_assign_role(actor_role, target_role_name)
        actor_enum = parse_system_role(actor_role)

        await self._lock_membership_changes(tenant_id)
        stmt = (
            select(OrganizationMember, User, Role)
            .join(User, User.id == OrganizationMember.user_id)
            .join(Role, Role.id == OrganizationMember.role_id)
            .where(
                OrganizationMember.tenant_id == tenant_id,
                OrganizationMember.organization_id == tenant_id,
                OrganizationMember.id == member_id,
            )
        )
        row = (await self._session.execute(stmt)).first()
        if row is None:
            raise NotFoundError("Organization member not found.")
        member, user, current_role = row

        current_enum = parse_system_role(current_role.name)
        if ROLE_RANK[current_enum] > ROLE_RANK[actor_enum]:
            raise AuthorizationError(
                "Cannot modify the role of a member with higher privilege than your own."
            )

        is_admin_now = current_enum in {
            SystemRole.ORGANIZATION_ADMIN,
            SystemRole.PLATFORM_ADMIN,
        }
        will_be_admin = target_role_enum in {
            SystemRole.ORGANIZATION_ADMIN,
            SystemRole.PLATFORM_ADMIN,
        }
        if (
            is_admin_now
            and not will_be_admin
            and await self._count_admins(tenant_id=tenant_id) <= 1
        ):
            raise ValidationError("Organization must retain at least one active administrator.")

        new_role = await self.ensure_role(target_role_enum.value)
        member.role_id = new_role.id
        await self._session.flush()
        return MemberSummary(
            member_id=member.id,
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            role_name=new_role.name,
            is_active=user.is_active,
            email_verified=user.email_verified,
            joined_at=member.created_at,
        )

    async def remove_member(
        self,
        *,
        tenant_id: uuid.UUID,
        actor_role: str,
        actor_user_id: uuid.UUID,
        member_id: uuid.UUID,
    ) -> uuid.UUID:
        """Remove a teammate from the organization and revoke their sessions."""
        actor_enum = parse_system_role(actor_role)
        await self._lock_membership_changes(tenant_id)
        stmt = (
            select(OrganizationMember, User, Role)
            .join(User, User.id == OrganizationMember.user_id)
            .join(Role, Role.id == OrganizationMember.role_id)
            .where(
                OrganizationMember.tenant_id == tenant_id,
                OrganizationMember.organization_id == tenant_id,
                OrganizationMember.id == member_id,
            )
        )
        row = (await self._session.execute(stmt)).first()
        if row is None:
            raise NotFoundError("Organization member not found.")
        member, user, current_role = row

        if user.id == actor_user_id:
            raise ValidationError("Use session/account controls rather than removing yourself.")
        if ROLE_RANK[parse_system_role(current_role.name)] > ROLE_RANK[actor_enum]:
            raise AuthorizationError("Cannot remove a member holding a higher role than your own.")

        if (
            current_role.name
            in {SystemRole.ORGANIZATION_ADMIN.value, SystemRole.PLATFORM_ADMIN.value}
            and await self._count_admins(tenant_id=tenant_id) <= 1
        ):
            raise ValidationError("Cannot remove the last administrator of an organization.")

        await self.revoke_all_user_sessions(tenant_id=tenant_id, user_id=user.id)
        user.is_active = False
        await self._session.delete(member)
        await self._session.flush()
        return user.id

    async def create_invitation(
        self,
        *,
        tenant_id: uuid.UUID,
        actor_role: str,
        invited_by_user_id: uuid.UUID,
        email: str,
        target_role_name: str,
        expire_days: int,
    ) -> tuple[OrganizationInvitation, str, str]:
        """Create a pending team invitation after anti-escalation validation."""
        target_role_enum = assert_can_assign_role(actor_role, target_role_name)
        normalized_email = email.lower().strip()

        existing_member = (
            await self._session.execute(
                select(OrganizationMember.id)
                .join(User, User.id == OrganizationMember.user_id)
                .where(
                    OrganizationMember.tenant_id == tenant_id,
                    OrganizationMember.organization_id == tenant_id,
                    func.lower(User.email) == normalized_email,
                    User.is_active.is_(True),
                )
            )
        ).scalar_one_or_none()
        if existing_member is not None:
            raise ConflictError(f"'{normalized_email}' is already a member of this organization.")

        prior_stmt = select(OrganizationInvitation).where(
            OrganizationInvitation.tenant_id == tenant_id,
            func.lower(OrganizationInvitation.email) == normalized_email,
            OrganizationInvitation.status == "pending",
        )
        for prior in (await self._session.execute(prior_stmt)).scalars().all():
            prior.status = "revoked"

        role = await self.ensure_role(target_role_enum.value)
        raw_token, token_hash = generate_opaque_token()
        inv = OrganizationInvitation(
            tenant_id=tenant_id,
            organization_id=tenant_id,
            email=normalized_email,
            role_id=role.id,
            invited_by_user_id=invited_by_user_id,
            token_hash=token_hash,
            status="pending",
            expires_at=datetime.now(UTC) + timedelta(days=expire_days),
        )
        self._session.add(inv)
        await self._session.flush()
        return inv, role.name, raw_token

    async def list_invitations(
        self, *, tenant_id: uuid.UUID
    ) -> list[tuple[OrganizationInvitation, str]]:
        """List invitations issued inside the organization."""
        stmt = (
            select(OrganizationInvitation, Role.name)
            .join(Role, Role.id == OrganizationInvitation.role_id)
            .where(OrganizationInvitation.tenant_id == tenant_id)
            .order_by(OrganizationInvitation.created_at.desc())
        )
        rows = (await self._session.execute(stmt)).all()
        return [(inv, str(role_name)) for inv, role_name in rows]

    async def revoke_invitation(self, *, tenant_id: uuid.UUID, invitation_id: uuid.UUID) -> None:
        """Revoke a pending organization invitation."""
        stmt = select(OrganizationInvitation).where(
            OrganizationInvitation.tenant_id == tenant_id,
            OrganizationInvitation.id == invitation_id,
        )
        inv = (await self._session.execute(stmt)).scalar_one_or_none()
        if inv is None:
            raise NotFoundError("Invitation not found.")
        inv.status = "revoked"
        await self._session.flush()

    async def accept_invitation(
        self,
        *,
        tenant_id: uuid.UUID,
        invitation_id: uuid.UUID,
        full_name: str,
        password: str | None = None,
        password_hash_override: str | None = None,
    ) -> tuple[Organization, User, str]:
        """Accept a valid invitation, creating tenant-scoped user & membership."""
        now = datetime.now(UTC)
        stmt = (
            select(OrganizationInvitation, Role, Organization)
            .join(Role, Role.id == OrganizationInvitation.role_id)
            .join(Organization, Organization.id == OrganizationInvitation.organization_id)
            .where(
                OrganizationInvitation.tenant_id == tenant_id,
                OrganizationInvitation.id == invitation_id,
                Organization.status == "active",
            )
        )
        row = (await self._session.execute(stmt.with_for_update(of=OrganizationInvitation))).first()
        if row is None:
            raise AuthenticationError("Invalid organization invitation.")
        inv, role, org = row

        if inv.status != "pending" or inv.expires_at <= now:
            raise AuthenticationError("Invitation has expired or already been used.")

        pw_hash = password_hash_override or (hash_password(password) if password else "")
        if not pw_hash:
            raise ValidationError("Password is required when accepting an invitation.")

        user = (
            await self._session.execute(
                select(User).where(
                    User.tenant_id == tenant_id,
                    func.lower(User.email) == inv.email.lower(),
                )
            )
        ).scalar_one_or_none()
        if user is None:
            user = User(
                id=uuid.uuid4(),
                tenant_id=tenant_id,
                email=inv.email.lower(),
                password_hash=pw_hash,
                full_name=full_name.strip(),
                is_active=True,
                email_verified=True,
                email_verified_at=now,
            )
            self._session.add(user)
            await self._session.flush()
        else:
            user.is_active = True
            user.password_hash = pw_hash
            user.full_name = full_name.strip() or user.full_name
            user.email_verified = True
            user.email_verified_at = user.email_verified_at or now
            await self._session.flush()

        existing_member = (
            await self._session.execute(
                select(OrganizationMember).where(
                    OrganizationMember.tenant_id == tenant_id,
                    OrganizationMember.organization_id == org.id,
                    OrganizationMember.user_id == user.id,
                )
            )
        ).scalar_one_or_none()
        if existing_member is None:
            self._session.add(
                OrganizationMember(
                    tenant_id=tenant_id,
                    organization_id=org.id,
                    user_id=user.id,
                    role_id=role.id,
                )
            )
        else:
            existing_member.role_id = role.id

        inv.status = "accepted"
        inv.accepted_at = now
        await self._session.flush()
        return org, user, role.name

    async def link_oidc_identity(
        self,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        provider: str,
        provider_subject: str,
        email: str,
        claims_json: dict[str, Any],
    ) -> OAuthIdentity:
        """Persist or update an OIDC federated identity link inside tenant scope."""
        stmt = select(OAuthIdentity).where(
            OAuthIdentity.tenant_id == tenant_id,
            OAuthIdentity.provider == provider.lower(),
            OAuthIdentity.provider_subject == provider_subject,
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            if existing.user_id != user_id:
                raise AuthorizationError("OIDC subject is bound to another identity.")
            existing.claims_json = redact_sensitive_value(
                {
                    k: v
                    for k, v in claims_json.items()
                    if k in {"iss", "aud", "sub", "email_verified"}
                }
            )
            await self._session.flush()
            return existing

        ident = OAuthIdentity(
            tenant_id=tenant_id,
            user_id=user_id,
            provider=provider.lower(),
            provider_subject=provider_subject,
            email=email.lower().strip(),
            claims_json=redact_sensitive_value(
                {
                    k: v
                    for k, v in claims_json.items()
                    if k in {"iss", "aud", "sub", "email_verified"}
                }
            ),
        )
        self._session.add(ident)
        await self._session.flush()
        return ident

    async def list_audit_logs(self, *, tenant_id: uuid.UUID, limit: int = 50) -> Sequence[AuditLog]:
        """Fetch recent immutable audit trail logs for the organization."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.tenant_id == tenant_id)
            .order_by(AuditLog.created_at.desc())
            .limit(min(max(limit, 1), 200))
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def record_audit_log(
        self,
        *,
        tenant_id: uuid.UUID,
        actor_user_id: uuid.UUID | None,
        action: str,
        resource_type: str,
        resource_id: str,
        workspace_id: uuid.UUID | None = None,
        trace_id: str | None = None,
        details: dict[str, Any] | None = None,
        ip_address: str | None = None,
        notes: str = "",
    ) -> AuditLog:
        """Append a redacted immutable audit trail entry."""
        entry = AuditLog(
            tenant_id=tenant_id,
            actor_user_id=actor_user_id,
            workspace_id=workspace_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            trace_id=trace_id,
            details_redacted=redact_sensitive_value(details or {}),
            ip_address=ip_address,
            notes=str(redact_sensitive_value(notes)),
        )
        self._session.add(entry)
        await self._session.flush()
        return entry
