"""Foundational ORM model for tracking asynchronous background workflow jobs."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampTenantMixin


class WorkflowJobModel(Base, TimestampTenantMixin):
    """Persistent record of decoupled background workflow execution jobs."""

    __tablename__ = "workflow_jobs"
    __table_args__ = (
        UniqueConstraint("id", "tenant_id", name="uq_workflow_jobs_id_tenant"),
        Index(
            "uq_workflow_jobs_durable_session",
            "tenant_id",
            "session_id",
            unique=True,
            postgresql_where=text("public_job_id IS NOT NULL"),
        ),
        CheckConstraint("event_sequence >= 0", name="event_sequence_nonnegative"),
    )

    session_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    workflow_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued")
    trace_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    public_job_id: Mapped[str | None] = mapped_column(String(48), unique=True)
    workspace_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE")
    )
    agent_session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("agent_sessions.id", ondelete="CASCADE")
    )
    thread_id: Mapped[str | None] = mapped_column(String(128))
    checkpoint_id: Mapped[str | None] = mapped_column(String(128))
    owner_token: Mapped[str | None] = mapped_column(String(64))
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancel_requested: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    event_sequence: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )


class WorkflowJobEvent(Base, TimestampTenantMixin):
    """Ordered, privacy-minimized API event journal, separate from graph checkpoints."""

    __tablename__ = "workflow_job_events"
    __table_args__ = (
        UniqueConstraint("job_id", "sequence"),
        ForeignKeyConstraint(
            ["job_id", "tenant_id"],
            ["workflow_jobs.id", "workflow_jobs.tenant_id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("sequence > 0", name="positive_sequence"),
    )
    job_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), index=True)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    event_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
