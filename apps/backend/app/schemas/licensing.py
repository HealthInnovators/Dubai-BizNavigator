"""Pydantic v2 API schemas for Phase 9 intake save/resume, scoring, & human approval."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.licensing.intake import BusinessIntakeProfile
from app.licensing.scoring_engine import LicensingAnalysisReport, ScoringWeights


class SavedIntakeResponse(BaseModel):
    """Persisted Phase 9 intake draft response enabling resume across sessions."""

    workspace_id: uuid.UUID
    tenant_id: uuid.UUID
    profile: BusinessIntakeProfile
    is_complete: bool
    completion_percentage: int
    missing_fields: list[str]
    last_saved_step: str
    updated_at: datetime


class AnalyzeLicensingRequest(BaseModel):
    """Run explainable weighted scoring across Mainland DET & Free Zones."""

    model_config = ConfigDict(extra="forbid")

    intake_override: BusinessIntakeProfile | None = None
    weights: ScoringWeights | None = None


class LicensingRecommendationDecisionRequest(BaseModel):
    """Explicit founder selection or approval recorded before registration preparation."""

    model_config = ConfigDict(extra="forbid")

    selected_jurisdiction: str = Field(..., min_length=2, max_length=100)
    selected_licence_type: str = Field(..., min_length=2, max_length=100)
    user_decision: Literal["approved", "selected_alternative", "request_changes", "rejected"]
    decision_notes: str = Field(default="", max_length=2000)


class PersistedLicensingRecommendationResponse(BaseModel):
    """Versioned recommendation paired with explicit founder approval state."""

    recommendation_id: uuid.UUID
    workspace_id: uuid.UUID
    recommendation_version: int
    recommended_authority: str
    pathway: str
    licence_type: str
    confidence_score: float
    selected_jurisdiction: str | None = None
    selected_licence_type: str | None = None
    user_decision: str | None = None
    decision_timestamp: datetime | None = None
    can_proceed_to_registration: bool
    report: LicensingAnalysisReport
    created_at: datetime
