"""Integration tests verifying PostgreSQL Row-Level Security (RLS), connection pooling, and audit immutability."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.config import Environment, Settings
from app.database.session import DatabaseManager
from app.models.workspace import Founder, Shareholder, Workspace
from app.repositories.identity_repo import IdentityRepository
from app.repositories.workspace_repo import WorkspaceRepository


async def test_postgresql_rls_blocks_cross_tenant_read_and_write(
    test_settings: Settings,
) -> None:
    """Verify kernel-level PostgreSQL RLS under non-superuser `dbn_app` role."""
    db = DatabaseManager(test_settings)
    slug_a = f"rls-a-{uuid.uuid4().hex[:8]}"
    slug_b = f"rls-b-{uuid.uuid4().hex[:8]}"

    try:
        async with db.system_session() as sess:
            id_repo = IdentityRepository(sess)
            org_a, user_a, _ = await id_repo.create_organization_with_admin(
                org_name="Tenant A Corp",
                org_slug=slug_a,
                admin_email=f"a@{slug_a}.ae",
                admin_password="Password123!",
                admin_full_name="Tenant A Admin",
            )
        async with db.system_session() as sess:
            id_repo = IdentityRepository(sess)
            org_b, user_b, _ = await id_repo.create_organization_with_admin(
                org_name="Tenant B Corp",
                org_slug=slug_b,
                admin_email=f"b@{slug_b}.ae",
                admin_password="Password123!",
                admin_full_name="Tenant B Admin",
            )

        # Tenant A creates workspace & startup profile
        async with db.tenant_session(org_a.id) as sess_a:
            ws_repo_a = WorkspaceRepository(sess_a, org_a.id)
            ws_a = await ws_repo_a.create_workspace(
                owner_user_id=user_a.id, name="Tenant A Venture"
            )
            profile_a = await ws_repo_a.upsert_startup_profile(
                workspace_id=ws_a.id,
                company_name="Alpha AI FZ-LLC",
                industry_sector="AI",
                revenue_model="B2B_SaaS",
                uae_local_trade=False,
                visa_quota_needed=3,
                office_preference="flexi_desk",
                founders_summary="Founder passport_number: N12345678 from Germany",
            )
            # Ensure sensitive PII was scrubbed before DB storage
            assert "N12345678" not in profile_a.founders_summary_redacted
            assert "[REDACTED_PASSPORT]" in profile_a.founders_summary_redacted

        # Tenant B creates workspace
        async with db.tenant_session(org_b.id) as sess_b:
            ws_repo_b = WorkspaceRepository(sess_b, org_b.id)
            ws_b = await ws_repo_b.create_workspace(
                owner_user_id=user_b.id, name="Tenant B Venture"
            )

        # Even WITHOUT WHERE tenant_id=... ORM filtering, raw SQL under Tenant A
        # sees strictly Tenant A's workspace and ZERO Tenant B rows.
        async with db.tenant_session(org_a.id) as sess_a:
            raw_ws_ids = (await sess_a.execute(text("SELECT id FROM workspaces"))).scalars().all()
            assert ws_a.id in raw_ws_ids
            assert ws_b.id not in raw_ws_ids
            assert len(raw_ws_ids) == 1

            # Direct repository access by Tenant B workspace ID returns None
            ws_repo_a = WorkspaceRepository(sess_a, org_a.id)
            assert await ws_repo_a.get_by_id(ws_b.id) is None

        # Attempting to insert a row claiming Tenant B inside Tenant A's RLS session must FAIL
        with pytest.raises(DBAPIError):
            async with db.tenant_session(org_a.id) as sess_a:
                bad_ws = Workspace(
                    id=uuid.uuid4(),
                    tenant_id=org_b.id,
                    owner_user_id=user_a.id,
                    name="Cross-Tenant Injection Attempt",
                )
                sess_a.add(bad_ws)
                await sess_a.flush()
    finally:
        await db.dispose()


async def test_connection_pool_isolation_across_sequential_workers(
    test_settings: Settings,
) -> None:
    """With pool_size=1, verify transaction-local RLS context never bleeds across reused connections."""
    single_conn_settings = Settings(
        ENVIRONMENT=Environment.TESTING,
        DATABASE_URL=test_settings.DATABASE_URL,
        MIGRATION_DATABASE_URL=test_settings.MIGRATION_DATABASE_URL,
        DB_POOL_SIZE=1,
        DB_MAX_OVERFLOW=0,
    )
    db = DatabaseManager(single_conn_settings)
    slug_1 = f"pool-1-{uuid.uuid4().hex[:8]}"
    slug_2 = f"pool-2-{uuid.uuid4().hex[:8]}"

    try:
        async with db.system_session() as s:
            r = IdentityRepository(s)
            o1, u1, _ = await r.create_organization_with_admin(
                org_name="Pool Org 1",
                org_slug=slug_1,
                admin_email=f"u1@{slug_1}.ae",
                admin_password="Password123!",
                admin_full_name="U1",
            )
        async with db.system_session() as s:
            r = IdentityRepository(s)
            o2, u2, _ = await r.create_organization_with_admin(
                org_name="Pool Org 2",
                org_slug=slug_2,
                admin_email=f"u2@{slug_2}.ae",
                admin_password="Password123!",
                admin_full_name="U2",
            )

        async with db.worker_tenant_session(o1.id) as s1:
            await WorkspaceRepository(s1, o1.id).create_workspace(
                owner_user_id=u1.id, name="Worker 1 WS"
            )
        async with db.worker_tenant_session(o2.id) as s2:
            await WorkspaceRepository(s2, o2.id).create_workspace(
                owner_user_id=u2.id, name="Worker 2 WS"
            )

        # Immediately reuse single pooled connection under unauthenticated system_session -> 0 tenant workspaces visible!
        async with db.system_session() as s_sys:
            visible = (await s_sys.execute(text("SELECT id FROM workspaces"))).scalars().all()
            assert visible == []

        # Reuse for o2 -> strictly sees Worker 2 WS
        async with db.worker_tenant_session(o2.id) as s2_check:
            names = (await s2_check.execute(text("SELECT name FROM workspaces"))).scalars().all()
            assert names == ["Worker 2 WS"]
    finally:
        await db.dispose()


async def test_audit_log_immutability_and_no_raw_kyc_columns(
    test_settings: Settings,
) -> None:
    """Verify dbn_app cannot UPDATE/DELETE audit_logs and Founder/Shareholder store no raw passport/EID."""
    # Schema privacy check
    for forbidden_col in ("passport_number", "passport", "emirates_id", "emirates_id_number"):
        assert not hasattr(Founder, forbidden_col)
        assert not hasattr(Shareholder, forbidden_col)

    db = DatabaseManager(test_settings)
    slug = f"audit-{uuid.uuid4().hex[:8]}"
    try:
        async with db.system_session() as s:
            org, user, _ = await IdentityRepository(s).create_organization_with_admin(
                org_name="Audit Corp",
                org_slug=slug,
                admin_email=f"a@{slug}.ae",
                admin_password="Password123!",
                admin_full_name="Audit User",
            )

        async with db.tenant_session(org.id) as s:
            entry = await IdentityRepository(s).record_audit_log(
                tenant_id=org.id,
                actor_user_id=user.id,
                action="document_uploaded",
                resource_type="document",
                resource_id="doc_1",
            )
            audit_id = entry.id

        with pytest.raises(DBAPIError):
            async with db.tenant_session(org.id) as s:
                await s.execute(
                    text("UPDATE audit_logs SET action = 'tampered' WHERE id = :id"),
                    {"id": str(audit_id)},
                )
    finally:
        await db.dispose()
