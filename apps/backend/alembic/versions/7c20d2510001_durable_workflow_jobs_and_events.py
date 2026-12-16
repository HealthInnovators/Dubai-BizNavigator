"""Add durable API workflow metadata and ordered event history, preserving legacy rows."""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op
from app.database.rls import build_rls_enable_statements

revision = "7c20d2510001"
down_revision = "ef9424246c0e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for column in (
        sa.Column("public_job_id", sa.String(48), nullable=True),
        sa.Column("workspace_id", sa.Uuid(), nullable=True),
        sa.Column("agent_session_id", sa.Uuid(), nullable=True),
        sa.Column("thread_id", sa.String(128), nullable=True),
        sa.Column("checkpoint_id", sa.String(128), nullable=True),
        sa.Column("owner_token", sa.String(64), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancel_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("event_sequence", sa.Integer(), nullable=False, server_default="0"),
    ):
        op.add_column("workflow_jobs", column)
    op.create_foreign_key(
        "fk_workflow_jobs_workspace_id_workspaces",
        "workflow_jobs",
        "workspaces",
        ["workspace_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_workflow_jobs_agent_session_id_agent_sessions",
        "workflow_jobs",
        "agent_sessions",
        ["agent_session_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_unique_constraint(
        "uq_workflow_jobs_public_job_id", "workflow_jobs", ["public_job_id"]
    )
    op.create_unique_constraint("uq_workflow_jobs_id_tenant", "workflow_jobs", ["id", "tenant_id"])
    op.create_index(
        "uq_workflow_jobs_durable_session",
        "workflow_jobs",
        ["tenant_id", "session_id"],
        unique=True,
        postgresql_where=sa.text("public_job_id IS NOT NULL"),
    )
    op.create_check_constraint("event_sequence_nonnegative", "workflow_jobs", "event_sequence >= 0")
    op.create_table(
        "workflow_job_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(),
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("event_json", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(
            ["job_id", "tenant_id"],
            ["workflow_jobs.id", "workflow_jobs.tenant_id"],
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("job_id", "sequence"),
        sa.CheckConstraint("sequence > 0", name="positive_sequence"),
    )
    op.create_index("ix_workflow_job_events_tenant_id", "workflow_job_events", ["tenant_id"])
    op.create_index("ix_workflow_job_events_job_id", "workflow_job_events", ["job_id"])
    for stmt in build_rls_enable_statements("workflow_job_events"):
        op.execute(stmt)
    op.execute('GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "workflow_job_events" TO dbn_app')


def downgrade() -> None:
    # Explicit rollback discards only the new journal/metadata; legacy rows remain.
    op.drop_table("workflow_job_events")
    op.drop_constraint(
        "ck_workflow_jobs_event_sequence_nonnegative", "workflow_jobs", type_="check"
    )
    op.drop_index("uq_workflow_jobs_durable_session", table_name="workflow_jobs")
    for name in ("uq_workflow_jobs_public_job_id", "uq_workflow_jobs_id_tenant"):
        op.drop_constraint(name, "workflow_jobs", type_="unique")
    for name in (
        "fk_workflow_jobs_workspace_id_workspaces",
        "fk_workflow_jobs_agent_session_id_agent_sessions",
    ):
        op.drop_constraint(name, "workflow_jobs", type_="foreignkey")
    for name in (
        "public_job_id",
        "workspace_id",
        "agent_session_id",
        "thread_id",
        "checkpoint_id",
        "owner_token",
        "lease_expires_at",
        "cancel_requested",
        "event_sequence",
    ):
        op.drop_column("workflow_jobs", name)
