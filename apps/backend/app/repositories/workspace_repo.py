"""Tenant-scoped business workspace, founder, shareholder, and startup profile repositories."""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, NotFoundError, ValidationError
from app.core.logging import redact_sensitive_value
from app.core.rbac import ORG_WIDE_WORKSPACE_READ_ROLES, ORG_WIDE_WORKSPACE_WRITE_ROLES
from app.models.document import GeneratedArtifact
from app.models.identity import User
from app.models.workspace import (
    BusinessActivity,
    Founder,
    JurisdictionPreference,
    Shareholder,
    StartupProfile,
    Workspace,
    WorkspaceShare,
)
from app.repositories.base import TenantRepositoryBase


class WorkspaceRepository(TenantRepositoryBase[Workspace]):
    """Repository managing workspaces and normalized startup entities."""

    model = Workspace

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        super().__init__(session, tenant_id)

    async def create_workspace(
        self,
        *,
        owner_user_id: uuid.UUID,
        name: str,
        retention_days: int = 365,
    ) -> Workspace:
        """Create a tenant-scoped workspace with an explicit data retention boundary."""
        ws = Workspace(
            tenant_id=self._tenant_id,
            owner_user_id=owner_user_id,
            name=name.strip(),
            status="intake",
            current_gate_state="none",
            retention_until=datetime.now(UTC) + timedelta(days=retention_days),
        )
        return await self.add(ws)

    async def upsert_startup_profile(
        self,
        *,
        workspace_id: uuid.UUID,
        company_name: str,
        industry_sector: str,
        revenue_model: str,
        uae_local_trade: bool,
        visa_quota_needed: int,
        office_preference: str,
        founders_summary: str,
    ) -> StartupProfile:
        """Persist redacted StartupProfile for a workspace."""
        stmt = select(StartupProfile).where(
            StartupProfile.tenant_id == self._tenant_id,
            StartupProfile.workspace_id == workspace_id,
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        scrubbed_summary = str(redact_sensitive_value(founders_summary))

        if existing is not None:
            existing.company_name = company_name.strip()
            existing.industry_sector = industry_sector.strip()
            existing.revenue_model = revenue_model.strip()
            existing.uae_local_trade = uae_local_trade
            existing.visa_quota_needed = visa_quota_needed
            existing.office_preference = office_preference.strip()
            existing.founders_summary_redacted = scrubbed_summary
            await self._session.flush()
            return existing

        profile = StartupProfile(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            company_name=company_name.strip(),
            industry_sector=industry_sector.strip(),
            revenue_model=revenue_model.strip(),
            uae_local_trade=uae_local_trade,
            visa_quota_needed=visa_quota_needed,
            office_preference=office_preference.strip(),
            founders_summary_redacted=scrubbed_summary,
        )
        self._session.add(profile)
        await self._session.flush()
        return profile

    async def add_founder(
        self,
        *,
        workspace_id: uuid.UUID,
        startup_profile_id: uuid.UUID,
        full_name: str,
        nationality: str,
        is_uae_resident: bool,
        kyc_document_id: uuid.UUID | None = None,
        identity_material_to_hash: str | None = None,
        encrypted_identity_ref: str | None = None,
    ) -> Founder:
        """Store founder record using S3 KYC document FK + SHA-256 verification hash only."""
        verification_hash = (
            hashlib.sha256(identity_material_to_hash.encode("utf-8")).hexdigest()
            if identity_material_to_hash
            else None
        )
        founder = Founder(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            startup_profile_id=startup_profile_id,
            full_name=full_name.strip(),
            nationality=nationality.strip(),
            is_uae_resident=is_uae_resident,
            kyc_document_id=kyc_document_id,
            identity_verification_hash=verification_hash,
            encrypted_identity_ref=encrypted_identity_ref,
        )
        self._session.add(founder)
        await self._session.flush()
        return founder

    async def list_founders(self, workspace_id: uuid.UUID) -> Sequence[Founder]:
        """List founders for a workspace scoped strictly by tenant."""
        stmt = select(Founder).where(
            Founder.tenant_id == self._tenant_id,
            Founder.workspace_id == workspace_id,
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def add_shareholder(
        self,
        *,
        workspace_id: uuid.UUID,
        startup_profile_id: uuid.UUID,
        holder_name: str,
        ownership_percentage: float,
        share_count: int = 100,
        holder_type: str = "individual",
        is_ubo: bool = True,
        kyc_document_id: uuid.UUID | None = None,
    ) -> Shareholder:
        """Store shareholder ownership record."""
        row = Shareholder(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            startup_profile_id=startup_profile_id,
            holder_name=holder_name.strip(),
            holder_type=holder_type,
            ownership_percentage=ownership_percentage,
            share_count=share_count,
            is_ubo=is_ubo,
            kyc_document_id=kyc_document_id,
        )
        self._session.add(row)
        await self._session.flush()
        return row

    async def add_activity(
        self,
        *,
        workspace_id: uuid.UUID,
        activity_name: str,
        isic_code: str | None = None,
        is_primary: bool = True,
    ) -> BusinessActivity:
        """Add commercial business activity to workspace."""
        act = BusinessActivity(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            activity_name=activity_name.strip(),
            isic_code=isic_code,
            is_primary=is_primary,
        )
        self._session.add(act)
        await self._session.flush()
        return act

    async def set_jurisdiction_preference(
        self,
        *,
        workspace_id: uuid.UUID,
        preferred_pathway: str | None,
        preferred_authority: str | None,
        requires_mainland_direct_trade: bool,
        notes: str = "",
    ) -> JurisdictionPreference:
        """Record founder jurisdiction preferences."""
        pref = JurisdictionPreference(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            preferred_pathway=preferred_pathway,
            preferred_authority=preferred_authority,
            requires_mainland_direct_trade=requires_mainland_direct_trade,
            notes=notes,
        )
        self._session.add(pref)
        await self._session.flush()
        return pref

    async def list_accessible_workspaces(
        self, *, user_id: uuid.UUID, role_name: str
    ) -> Sequence[Workspace]:
        """List workspaces owned by, shared with, or org-wide readable for the user."""
        if role_name in ORG_WIDE_WORKSPACE_READ_ROLES:
            stmt = (
                select(Workspace)
                .where(Workspace.tenant_id == self._tenant_id)
                .order_by(Workspace.created_at.desc())
            )
            return (await self._session.execute(stmt)).scalars().all()

        now = datetime.now(UTC)
        shared_ws_subq = select(WorkspaceShare.workspace_id).where(
            WorkspaceShare.tenant_id == self._tenant_id,
            WorkspaceShare.shared_with_user_id == user_id,
            or_(WorkspaceShare.expires_at.is_(None), WorkspaceShare.expires_at > now),
        )
        stmt = (
            select(Workspace)
            .where(
                Workspace.tenant_id == self._tenant_id,
                or_(
                    Workspace.owner_user_id == user_id,
                    Workspace.id.in_(shared_ws_subq),
                ),
            )
            .order_by(Workspace.created_at.desc())
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def check_workspace_access(
        self,
        *,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        required_level: str = "view",
    ) -> tuple[Workspace, str]:
        """Verify workspace ownership, org admin privilege, or non-expired WorkspaceShare grant."""
        ws = (
            await self._session.execute(
                select(Workspace).where(
                    Workspace.tenant_id == self._tenant_id,
                    Workspace.id == workspace_id,
                )
            )
        ).scalar_one_or_none()
        if ws is None:
            raise NotFoundError("Workspace not found inside organization.")

        if ws.owner_user_id == user_id:
            return ws, "owner"

        if required_level == "view" and role_name in ORG_WIDE_WORKSPACE_READ_ROLES:
            return ws, "org_read"

        if required_level in ("edit", "share") and role_name in ORG_WIDE_WORKSPACE_WRITE_ROLES:
            return ws, "org_admin"

        now = datetime.now(UTC)
        shares = (
            (
                await self._session.execute(
                    select(WorkspaceShare).where(
                        WorkspaceShare.tenant_id == self._tenant_id,
                        WorkspaceShare.workspace_id == workspace_id,
                        WorkspaceShare.shared_with_user_id == user_id,
                        or_(WorkspaceShare.expires_at.is_(None), WorkspaceShare.expires_at > now),
                    )
                )
            )
            .scalars()
            .all()
        )

        if not shares:
            raise AuthorizationError("User lacks access rights to this workspace.")

        level_rank = {"view": 1, "review": 2, "edit": 3}
        req_rank = level_rank.get(required_level, 99)

        workspace_wide = [s for s in shares if s.artifact_id is None]
        if workspace_wide:
            best_rank = max(level_rank.get(s.access_level, 1) for s in workspace_wide)
            if best_rank >= req_rank:
                return ws, "shared_workspace"

        if required_level == "view":
            return ws, "shared_artifacts_only"

        raise AuthorizationError("Shared grant does not permit modifying this workspace.")

    async def update_workspace(
        self,
        *,
        workspace_id: uuid.UUID,
        name: str | None = None,
        status: str | None = None,
    ) -> Workspace:
        """Update workspace name or workflow status inside tenant scope."""
        ws = (
            await self._session.execute(
                select(Workspace).where(
                    Workspace.tenant_id == self._tenant_id,
                    Workspace.id == workspace_id,
                )
            )
        ).scalar_one_or_none()
        if ws is None:
            raise NotFoundError("Workspace not found.")
        if name is not None:
            ws.name = name.strip()
        if status is not None:
            ws.status = status.strip()
        await self._session.flush()
        return ws

    async def upsert_share(
        self,
        *,
        workspace_id: uuid.UUID,
        shared_with_user_id: uuid.UUID,
        granted_by_user_id: uuid.UUID,
        artifact_id: uuid.UUID | None = None,
        access_level: str = "view",
        expires_at: datetime | None = None,
    ) -> WorkspaceShare:
        """Share an entire workspace or single generated artifact with a verified org member."""
        if access_level not in {"view", "review", "edit"}:
            raise ValidationError("access_level must be one of 'view', 'review', or 'edit'.")

        target_user = (
            await self._session.execute(
                select(User).where(
                    User.tenant_id == self._tenant_id,
                    User.id == shared_with_user_id,
                    User.is_active.is_(True),
                )
            )
        ).scalar_one_or_none()
        if target_user is None:
            raise NotFoundError("Target user is not an active member of this organization.")

        if artifact_id is not None:
            artifact = (
                await self._session.execute(
                    select(GeneratedArtifact).where(
                        GeneratedArtifact.tenant_id == self._tenant_id,
                        GeneratedArtifact.workspace_id == workspace_id,
                        GeneratedArtifact.id == artifact_id,
                    )
                )
            ).scalar_one_or_none()
            if artifact is None:
                raise NotFoundError("Artifact not found in workspace.")

        cond = [
            WorkspaceShare.tenant_id == self._tenant_id,
            WorkspaceShare.workspace_id == workspace_id,
            WorkspaceShare.shared_with_user_id == shared_with_user_id,
            (
                WorkspaceShare.artifact_id.is_(None)
                if artifact_id is None
                else WorkspaceShare.artifact_id == artifact_id
            ),
        ]
        existing = (
            await self._session.execute(select(WorkspaceShare).where(and_(*cond)))
        ).scalar_one_or_none()
        if existing is not None:
            existing.access_level = access_level
            existing.expires_at = expires_at
            existing.granted_by_user_id = granted_by_user_id
            await self._session.flush()
            return existing

        share = WorkspaceShare(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            artifact_id=artifact_id,
            shared_with_user_id=shared_with_user_id,
            granted_by_user_id=granted_by_user_id,
            access_level=access_level,
            expires_at=expires_at,
        )
        self._session.add(share)
        await self._session.flush()
        return share

    async def list_shares(
        self, *, workspace_id: uuid.UUID
    ) -> list[tuple[WorkspaceShare, str, str]]:
        """List sharing grants for a workspace along with recipient user email and name."""
        stmt = (
            select(WorkspaceShare, User.email, User.full_name)
            .join(User, User.id == WorkspaceShare.shared_with_user_id)
            .where(
                WorkspaceShare.tenant_id == self._tenant_id,
                WorkspaceShare.workspace_id == workspace_id,
            )
            .order_by(WorkspaceShare.created_at.desc())
        )
        rows = (await self._session.execute(stmt)).all()
        return [(share, str(email), str(name)) for share, email, name in rows]

    async def revoke_share(self, *, workspace_id: uuid.UUID, share_id: uuid.UUID) -> None:
        """Delete a workspace or artifact sharing grant."""
        stmt = select(WorkspaceShare).where(
            WorkspaceShare.tenant_id == self._tenant_id,
            WorkspaceShare.workspace_id == workspace_id,
            WorkspaceShare.id == share_id,
        )
        share = (await self._session.execute(stmt)).scalar_one_or_none()
        if share is None:
            raise NotFoundError("Workspace share grant not found.")
        await self._session.delete(share)
        await self._session.flush()

    async def list_accessible_artifacts(
        self,
        *,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
    ) -> Sequence[GeneratedArtifact]:
        """List generated artifacts visible to the user (honoring selective artifact shares)."""
        ws, scope = await self.check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="view",
        )
        if scope in {"owner", "org_read", "org_admin", "shared_workspace"}:
            stmt = (
                select(GeneratedArtifact)
                .where(
                    GeneratedArtifact.tenant_id == self._tenant_id,
                    GeneratedArtifact.workspace_id == ws.id,
                )
                .order_by(GeneratedArtifact.created_at.desc())
            )
            return (await self._session.execute(stmt)).scalars().all()

        now = datetime.now(UTC)
        shared_ids_subq = select(WorkspaceShare.artifact_id).where(
            WorkspaceShare.tenant_id == self._tenant_id,
            WorkspaceShare.workspace_id == ws.id,
            WorkspaceShare.shared_with_user_id == user_id,
            WorkspaceShare.artifact_id.is_not(None),
            or_(WorkspaceShare.expires_at.is_(None), WorkspaceShare.expires_at > now),
        )
        stmt = (
            select(GeneratedArtifact)
            .where(
                GeneratedArtifact.tenant_id == self._tenant_id,
                GeneratedArtifact.workspace_id == ws.id,
                GeneratedArtifact.id.in_(shared_ids_subq),
            )
            .order_by(GeneratedArtifact.created_at.desc())
        )
        return (await self._session.execute(stmt)).scalars().all()
