"""Foundational ORM model for tracking asynchronous background workflow jobs."""

from __future__ import annotations

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampTenantMixin


class WorkflowJobModel(Base, TimestampTenantMixin):
    """Persistent record of decoupled background workflow execution jobs."""

    __tablename__ = "workflow_jobs"

    session_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    workflow_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued")
    trace_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
