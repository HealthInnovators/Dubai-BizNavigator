"""API schemas for Phase 11 Corporate Banking Readiness, Financials & Approval."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.banking.adapters import BankingPartnerRequirement, BankingSandboxSubmissionResult
from app.banking.business_plan import BankReadyBusinessPlan
from app.banking.financial_engine import FinancialAssumptions, FinancialModelResult
from app.banking.readiness_engine import BankingReadinessInputProfile, BankingReadinessReport


class BankingPartnerSummary(BaseModel):
    """Partner adapter capabilities and retrieved 13-category requirements."""

    capabilities: dict[str, Any]
    requirements: list[BankingPartnerRequirement]


class CreateProjectionsRequest(BaseModel):
    """Calculate deterministic 12-month financial projections with explicit assumption sources."""

    model_config = ConfigDict(extra="forbid")

    assumptions: FinancialAssumptions = Field(default_factory=FinancialAssumptions)
    title: str = Field(default="12-Month Financial Projection Plan", max_length=255)


class EditAssumptionsRequest(BaseModel):
    """Allow founders to override any financial assumption, updating source to `user_provided`."""

    model_config = ConfigDict(extra="forbid")

    overrides: dict[str, float | int] = Field(..., min_length=1)


class PersistedFinancialProjectionResponse(BaseModel):
    """Persisted financial projection model and assumption source breakdown."""

    projection_id: uuid.UUID
    business_plan_id: uuid.UUID
    workspace_id: uuid.UUID
    model: FinancialModelResult
    created_at: datetime


class AssessReadinessRequest(BaseModel):
    """Run KYB/KYC readiness evaluation, 17-section plan, and banking package preparation."""

    model_config = ConfigDict(extra="forbid")

    readiness_profile: BankingReadinessInputProfile = Field(
        default_factory=BankingReadinessInputProfile
    )
    assumptions: FinancialAssumptions | None = None
    source_of_funds_notes: str = Field(default="", max_length=2000)


class BankingPackageResponse(BaseModel):
    """Complete corporate banking readiness package & HITL submission state."""

    package_id: uuid.UUID
    assessment_id: uuid.UUID
    business_plan_id: uuid.UUID
    projection_id: uuid.UUID
    workspace_id: uuid.UUID
    partner_code: str
    readiness_report: BankingReadinessReport
    business_plan: BankReadyBusinessPlan
    financial_model: FinancialModelResult
    hitl_approved: bool
    approved_partner_integration: bool
    transaction_execution_blocked: bool = True
    submission_status: str
    approved_at: datetime | None = None


class ApproveBankingPackageRequest(BaseModel):
    """Explicit user authorization prior to banking application submission."""

    model_config = ConfigDict(extra="forbid")

    authorized_by_user: bool
    approved_partner_integration: bool = True
    notes: str = Field(default="", max_length=2000)


class SubmitBankingPackageRequest(BaseModel):
    """Sandbox/mock submission request enforcing HITL + partner approval + no transactions."""

    model_config = ConfigDict(extra="forbid")

    initiate_transaction: bool = False
    notes: str = Field(default="", max_length=1000)


class SubmitBankingPackageResponse(BaseModel):
    """Audited banking sandbox dispatch response."""

    package_id: uuid.UUID
    submission: BankingSandboxSubmissionResult
    log_id: uuid.UUID
