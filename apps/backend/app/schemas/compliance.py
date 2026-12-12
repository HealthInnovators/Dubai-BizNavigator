"""Pydantic v2 API schemas for Phase 12 Tax/Regulatory Compliance Engine & Calendar."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.compliance.assessment_engine import ComplianceAssessmentProfile, ComplianceDomainReport
from app.compliance.calendar import ComplianceCalendarEntry
from app.compliance.change_management import RegulatoryChangeEvaluation
from app.compliance.rules import ComplianceRuleConfig


class RunComplianceAssessmentRequest(BaseModel):
    """Run verified 6-domain UAE compliance assessment & generate workspace calendar."""

    model_config = ConfigDict(extra="forbid")

    profile: ComplianceAssessmentProfile = Field(default_factory=ComplianceAssessmentProfile)
    rules: ComplianceRuleConfig | None = None
    regenerate_calendar: bool = True


class PersistedComplianceAssessmentSummary(BaseModel):
    """Summary of one persisted domain assessment version."""

    assessment_id: uuid.UUID
    requirement_id: uuid.UUID
    workspace_id: uuid.UUID
    domain_category: str
    assessment_version: int
    status: str
    official_verified: bool
    is_historical_preserved: bool
    citation_urls: list[str]
    notes: str
    details_json: dict[str, Any]
    assessed_at: datetime


class WorkspaceComplianceAssessmentResponse(BaseModel):
    """Complete assessment output paired with versioned DB records & compliance calendar."""

    workspace_id: uuid.UUID
    assessment_version: int
    report: ComplianceDomainReport
    persisted_assessments: list[PersistedComplianceAssessmentSummary]
    calendar_entries: list[ComplianceCalendarEntry]


class WorkspaceCalendarItemResponse(BaseModel):
    """Workspace compliance calendar deadline item."""

    deadline_id: uuid.UUID
    workspace_id: uuid.UUID
    requirement_id: uuid.UUID | None
    title: str
    requirement_text: str
    responsible_party: str
    due_date: date
    status: str
    applicable_authority: str
    evidence_source_url: str
    reminder_schedule: list[int]
    notify_email: bool
    notify_in_app: bool
    last_notified_at: datetime | None = None


class TriggerCalendarNotificationsRequest(BaseModel):
    """Trigger email & in-app compliance deadline reminders as of reference date."""

    model_config = ConfigDict(extra="forbid")

    reference_date: date | None = None


class CalendarNotificationDispatchResponse(BaseModel):
    """Report of email and in-app notifications emitted for upcoming deadlines."""

    workspace_id: uuid.UUID
    deadlines_checked: int
    emails_sent: int
    in_app_alerts_created: int
    notified_deadline_titles: list[str]


class EvaluateRegulatoryChangeRequest(BaseModel):
    """Evaluate a newly detected regulatory update against tenant workspaces (preserves history)."""

    model_config = ConfigDict(extra="forbid")

    authority: str = Field(..., min_length=2, max_length=120)
    title: str = Field(..., min_length=3, max_length=255)
    change_summary: str = Field(..., min_length=5, max_length=4000)
    source_url: str = Field(..., min_length=8, max_length=512)
    effective_date: date | None = None


class EvaluateRegulatoryChangeResponse(BaseModel):
    """7-step Regulatory Change Management result & created alert IDs."""

    evaluation: RegulatoryChangeEvaluation
    alerts_created: list[uuid.UUID]
    prior_assessments_preserved_count: int
