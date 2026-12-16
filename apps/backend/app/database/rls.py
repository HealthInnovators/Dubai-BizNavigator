"""PostgreSQL Row-Level Security (RLS) policy definitions and helpers."""

from __future__ import annotations

# Legacy migration registry; kept stable because the initial migration imports it.
# Every table listed here has a non-null `tenant_id UUID` column.
TENANT_SCOPED_TABLES: tuple[str, ...] = (
    # Identity & Tenancy
    "users",
    "organization_members",
    "user_sessions",
    "email_verification_tokens",
    "password_reset_tokens",
    "organization_invitations",
    "oauth_identities",
    "audit_logs",
    # Business Workspaces
    "workspaces",
    "workspace_shares",
    "startup_profiles",
    "founders",
    "shareholders",
    "business_activities",
    "jurisdiction_preferences",
    # Licensing
    "licensing_recommendations",
    "jurisdiction_options",
    "licensing_cost_estimates",
    # Agent Execution
    "agent_sessions",
    "agent_executions",
    "agent_tasks",
    "agent_events",
    "agent_approvals",
    "workflow_checkpoints",
    "workflow_jobs",
    # Documents
    "documents",
    "generated_artifacts",
    "registration_payloads",
    "business_plans",
    "financial_projections",
    # Compliance
    "compliance_requirements",
    "compliance_assessments",
    "regulatory_alerts",
    "compliance_deadlines",
    # Banking
    "banking_readiness_assessments",
    "banking_packages",
    "banking_integration_logs",
    # Memory
    "memory_records",
    "memory_permissions",
    "memory_consent_records",
    "organization_memory_policies",
    "memory_audit_logs",
)

IMMUTABLE_AUDIT_TABLES: tuple[str, ...] = (
    "audit_logs",
    "memory_audit_logs",
)

# Later migrations must enable RLS explicitly after creating these tables.
WORKFLOW_PERSISTENCE_TABLES: tuple[str, ...] = ("workflow_job_events",)


def build_rls_enable_statements(table_name: str) -> list[str]:
    """Return DDL statements enabling and forcing strict tenant RLS on `table_name`."""
    policy_name = f"rls_tenant_isolation_{table_name}"
    return [
        f'ALTER TABLE "{table_name}" ENABLE ROW LEVEL SECURITY;',
        f'ALTER TABLE "{table_name}" FORCE ROW LEVEL SECURITY;',
        f'DROP POLICY IF EXISTS "{policy_name}" ON "{table_name}";',
        (
            f'CREATE POLICY "{policy_name}" ON "{table_name}" '
            "USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid) "
            "WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);"
        ),
    ]


def build_organizations_rls_statements() -> list[str]:
    """Organizations table RLS policy scoping org rows by `id = app.current_tenant_id`."""
    return [
        'ALTER TABLE "organizations" ENABLE ROW LEVEL SECURITY;',
        'ALTER TABLE "organizations" FORCE ROW LEVEL SECURITY;',
        'DROP POLICY IF EXISTS "rls_tenant_isolation_organizations" ON "organizations";',
        (
            'CREATE POLICY "rls_tenant_isolation_organizations" ON "organizations" '
            "USING (id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid) "
            "WITH CHECK (id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);"
        ),
    ]


def build_audit_immutability_statements(app_role: str = "dbn_app") -> list[str]:
    """Revoke UPDATE and DELETE on append-only audit logs from runtime role."""
    stmts: list[str] = []
    for table_name in IMMUTABLE_AUDIT_TABLES:
        stmts.append(f'REVOKE UPDATE, DELETE ON TABLE "{table_name}" FROM {app_role};')
    return stmts
