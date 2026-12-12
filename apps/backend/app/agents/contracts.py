"""Strict Pydantic v2 contracts, schemas, and handoff validators for all agents."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.core.exceptions import ValidationError


class AgentName(StrEnum):
    """Authoritative orchestrator and specialist subagent identifiers."""

    ROOT_ORCHESTRATOR = "dubai-biznavigator-orchestrator"
    LICENSING_STRATEGIST = "licensing-strategist"
    REGULATORY_RESEARCHER = "regulatory-researcher"
    FORM_AUTOMATION_AGENT = "form-automation-agent"
    BANKING_READINESS_AGENT = "banking-readiness-agent"
    COMPLIANCE_AUDITOR = "compliance-auditor"


class WorkflowPhase(StrEnum):
    """Explicit durable states in the Dubai BizNavigator LangGraph workflow."""

    START = "START"
    USER_INTAKE = "USER_INTAKE"
    PROFILE_VALIDATION = "PROFILE_VALIDATION"
    LICENSING_ANALYSIS = "LICENSING_ANALYSIS"
    REGULATORY_RESEARCH = "REGULATORY_RESEARCH"
    LICENSING_RECOMMENDATION = "LICENSING_RECOMMENDATION"
    HITL_GATE_1 = "HITL_GATE_1"
    FORM_PREPARATION = "FORM_PREPARATION"
    BANKING_READINESS = "BANKING_READINESS"
    COMPLIANCE_AUDIT = "COMPLIANCE_AUDIT"
    HITL_GATE_2 = "HITL_GATE_2"
    FINAL_ARTIFACT_GENERATION = "FINAL_ARTIFACT_GENERATION"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


class VFSArtifactPath(StrEnum):
    """Canonical DeepAgents Virtual Filesystem paths scoped per tenant and workflow."""

    STARTUP_PROFILE = "/workspace/startup_profile.json"
    LICENSING_MATRIX = "/workspace/licensing_matrix.md"
    REGULATORY_RESEARCH = "/workspace/regulatory_research.json"
    REGISTRATION_PAYLOAD = "/workspace/registration_payload.json"
    BUSINESS_PLAN = "/workspace/business_plan.md"
    COMPLIANCE_CHECKLIST = "/workspace/compliance_checklist.md"
    BANKING_READINESS = "/workspace/banking_readiness.json"
    AUDIT_REPORT = "/workspace/audit_report.json"


REQUIRED_VFS_ARTIFACTS: tuple[VFSArtifactPath, ...] = tuple(VFSArtifactPath)


class AgentExecutionLimits(BaseModel):
    """Per-agent operational bounds preventing runaway loops and cost spikes."""

    max_tool_calls: int = Field(default=6, ge=0, le=50)
    timeout_seconds: float = Field(default=30.0, gt=0.0, le=300.0)
    max_retries: int = Field(default=2, ge=0, le=5)
    max_delegation_depth: int = Field(default=2, ge=0, le=5)
    allow_external_writes: bool = False


class AgentHandoff(BaseModel):
    """Typed contract governing validated state transfer between agents."""

    from_agent: AgentName
    to_agent: AgentName
    vfs_artifacts: list[str] = Field(default_factory=list)
    requires_hitl_gate: str | None = None
    payload_schema: str = ""
    validated: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentContract(BaseModel):
    """Structural contract defining a specialist agent's scope and permissions."""

    name: AgentName
    description: str
    input_schema: str = ""
    output_schema: str = ""
    allowed_tools: list[str] = Field(default_factory=list)
    denied_tools: list[str] = Field(default_factory=list)
    read_only_vfs: bool = False
    limits: AgentExecutionLimits = Field(default_factory=AgentExecutionLimits)


class AgentRegistry:
    """In-memory registry holding authoritative agent contracts."""

    def __init__(self) -> None:
        self._contracts: dict[AgentName, AgentContract] = {}

    def register(self, contract: AgentContract) -> None:
        """Register an agent contract."""
        self._contracts[contract.name] = contract

    def get(self, name: AgentName) -> AgentContract | None:
        """Fetch an agent contract by identifier."""
        return self._contracts.get(name)

    def list_contracts(self) -> list[AgentContract]:
        """Return all registered agent contracts."""
        return list(self._contracts.values())


# ---------------------------------------------------------------------------
# Intake & Shared Domain Schemas (Strictly PII-Safe)
# ---------------------------------------------------------------------------


class FounderInput(BaseModel):
    """PII-safe founder summary (never stores raw passport or Emirates ID numbers)."""

    full_name: str = Field(..., min_length=2, max_length=200)
    nationality: str = Field(..., min_length=2, max_length=100)
    is_uae_resident: bool = False
    ownership_percentage: float = Field(default=100.0, gt=0.0, le=100.0)
    role_title: str = Field(default="Founder & Director", max_length=100)


class StartupProfileInput(BaseModel):
    """Validated startup intake profile shared across all specialist agents."""

    company_name: str = Field(..., min_length=2, max_length=200)
    industry_sector: str = Field(..., min_length=2, max_length=120)
    revenue_model: str = Field(..., min_length=2, max_length=100)
    uae_local_trade: bool = False
    visa_quota_needed: int = Field(default=2, ge=0, le=100)
    office_preference: Literal["flexi_desk", "coworking", "serviced_office", "physical_lease"] = (
        "flexi_desk"
    )
    capital_aed: float = Field(default=50_000.0, ge=0.0)
    business_description: str = Field(default="", max_length=2000)
    founders: list[FounderInput] = Field(default_factory=list)
    preferred_bank_tier: Literal["digital", "tier1_uae", "international"] = "digital"
    is_sample_demo: bool = False
    missing_fields: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Agent 2: regulatory-researcher Contracts
# ---------------------------------------------------------------------------


class RegulatoryResearchInput(BaseModel):
    """Typed handoff input for `regulatory-researcher`."""

    tenant_id: str
    workflow_id: str
    business_sector: str
    jurisdictions: list[str] = Field(
        default_factory=lambda: ["Dubai DET", "DMCC", "DIFC", "Dubai Internet City", "ADGM"]
    )
    uae_local_trade: bool = False
    activity_keywords: list[str] = Field(default_factory=list)


class RegulatoryCitation(BaseModel):
    """Single source-verified official UAE regulatory evidence entry."""

    authority: str
    title: str
    url: str
    jurisdiction: str = "Dubai"
    publication_date: str | None = None
    effective_date: str | None = None
    retrieval_date: str = Field(default_factory=lambda: datetime.now(UTC).date().isoformat())
    summary: str
    supporting_excerpt: str = ""
    evidence_reference: str = ""
    trust_status: Literal["official_authority", "third_party_discovery_only", "unverified"] = (
        "official_authority"
    )
    verified: bool = True
    is_whitelisted_domain: bool = True
    is_sample_data: bool = False


class RegulatoryResearchResult(BaseModel):
    """Validated output produced by `regulatory-researcher`."""

    citations: list[RegulatoryCitation] = Field(default_factory=list)
    unverified_claims: list[dict[str, Any]] = Field(default_factory=list)
    conflicts_detected: list[dict[str, Any]] = Field(default_factory=list)
    identified_authorities: list[str] = Field(default_factory=list)
    identified_jurisdictions: list[str] = Field(default_factory=list)
    corporate_tax_summary: str
    vat_summary: str
    special_approvals_required: list[str] = Field(default_factory=list)
    ubo_and_aml_obligations: list[str] = Field(default_factory=list)
    validated_urls: list[str] = Field(default_factory=list)
    rejected_urls: list[str] = Field(default_factory=list)
    third_party_discovery_urls: list[str] = Field(default_factory=list)
    evidence_mode: Literal["live_search", "hybrid_kb_search", "sample_reference"] = (
        "sample_reference"
    )
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


# ---------------------------------------------------------------------------
# Agent 1: licensing-strategist Contracts
# ---------------------------------------------------------------------------


class LicensingStrategistInput(BaseModel):
    """Typed handoff input for `licensing-strategist`."""

    tenant_id: str
    workflow_id: str
    startup_profile: StartupProfileInput
    regulatory_context: list[RegulatoryCitation] = Field(default_factory=list)


class JurisdictionOptionAnalysis(BaseModel):
    """Structured option comparing Mainland DET and Free Zone jurisdictions."""

    jurisdiction_type: Literal["Mainland_DET", "FreeZone"]
    authority_code: str
    authority_name: str
    entity_structure: str
    det_pathway: str | None = None
    office_requirement: str
    max_visa_quota_estimate: int = Field(ge=0)
    estimated_setup_cost_aed_min: float = Field(ge=0.0)
    estimated_setup_cost_aed_max: float = Field(ge=0.0)
    estimated_annual_renewal_aed: float = Field(ge=0.0)
    mainland_trading_restrictions: str
    key_advantages: list[str] = Field(default_factory=list)
    key_limitations: list[str] = Field(default_factory=list)
    fit_score: float = Field(ge=0.0, le=100.0)

    @model_validator(mode="after")
    def _validate_cost_band(self) -> JurisdictionOptionAnalysis:
        if self.estimated_setup_cost_aed_max < self.estimated_setup_cost_aed_min:
            raise ValueError("estimated_setup_cost_aed_max must be >= estimated_setup_cost_aed_min")
        return self


class LicensingRecommendation(BaseModel):
    """Validated licensing matrix and pathway recommendation output."""

    recommended_pathway: Literal["Mainland_DET", "FreeZone"]
    recommended_authority: str
    license_category: str
    activity_mappings: list[str] = Field(default_factory=list)
    comparison_matrix: list[JurisdictionOptionAnalysis] = Field(default_factory=list)
    office_guidance: str
    visa_quota_analysis: str
    mainland_restriction_notes: str
    rationale: str
    official_source_urls: list[str] = Field(default_factory=list)
    markdown_matrix: str
    is_sample_estimate: bool = False


# ---------------------------------------------------------------------------
# Agent 3: form-automation-agent Contracts
# ---------------------------------------------------------------------------


class FormAutomationInput(BaseModel):
    """Typed handoff input for `form-automation-agent` (gated by HITL Gate 1)."""

    tenant_id: str
    workflow_id: str
    startup_profile: StartupProfileInput
    locked_recommendation: LicensingRecommendation
    selected_pathway: Literal["Mainland_DET", "FreeZone"]
    selected_authority: str
    regulatory_research: RegulatoryResearchResult
    hitl_gate_1_approved: bool

    @model_validator(mode="after")
    def _require_gate_1(self) -> FormAutomationInput:
        if not self.hitl_gate_1_approved:
            raise ValueError(
                "HITL Gate 1 jurisdiction approval is required before form preparation."
            )
        return self


class ActivityCodeEntry(BaseModel):
    """Mapped commercial activity descriptor for DET or Free Zone authority."""

    code: str
    authority: str
    title: str
    requires_external_approval: bool = False


class ShareholderEntry(BaseModel):
    """Cap-table and Ultimate Beneficial Owner entry."""

    holder_name: str
    holder_type: Literal["individual", "corporate"] = "individual"
    nationality_or_jurisdiction: str
    ownership_percentage: float = Field(..., gt=0.0, le=100.0)
    is_ubo: bool = True


class RegistrationPayload(BaseModel):
    """Structured authority registration dossier (`hitl_approved=False` until Gate 2)."""

    target_authority: str
    entity_legal_form: str
    licence_category: str
    licence_track: str
    trade_name_candidates: list[str] = Field(..., min_length=3)
    activity_codes: list[ActivityCodeEntry] = Field(default_factory=list)
    founders_redacted: list[FounderInput] = Field(default_factory=list)
    shareholders: list[ShareholderEntry] = Field(default_factory=list)
    ubo_declaration_required: bool = True
    missing_required_documents: list[str] = Field(default_factory=list)
    submission_ready: bool = False
    hitl_approved: bool = False
    validation_errors: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Agent 4: banking-readiness-agent Contracts
# ---------------------------------------------------------------------------


class BankingReadinessInput(BaseModel):
    """Typed handoff input for `banking-readiness-agent`."""

    tenant_id: str
    workflow_id: str
    startup_profile: StartupProfileInput
    registration_payload: RegistrationPayload
    regulatory_research: RegulatoryResearchResult


class MonthlyFinancialProjection(BaseModel):
    """Single month within a 12-month startup financial projection."""

    month: int = Field(ge=1, le=12)
    projected_revenue_aed: float
    operating_expense_aed: float
    net_cashflow_aed: float


class BankingReadinessPackage(BaseModel):
    """Validated banking readiness dossier, business plan, and projections."""

    recommended_banks: list[str] = Field(default_factory=list)
    kyc_kyb_checklist: list[str] = Field(default_factory=list)
    source_of_funds_requirements: list[str] = Field(default_factory=list)
    missing_banking_documents: list[str] = Field(default_factory=list)
    readiness_score: float = Field(ge=0.0, le=100.0)
    business_plan_markdown: str
    compliance_checklist_markdown: str
    financial_projections_12m: list[MonthlyFinancialProjection] = Field(
        ..., min_length=12, max_length=12
    )
    hitl_approved: bool = False
    is_sample_projection: bool = False


# ---------------------------------------------------------------------------
# Agent 5: compliance-auditor Contracts
# ---------------------------------------------------------------------------


class ComplianceAuditInput(BaseModel):
    """Typed handoff input for read-only `compliance-auditor`."""

    tenant_id: str
    workflow_id: str
    licensing_recommendation: LicensingRecommendation | None = None
    regulatory_research: RegulatoryResearchResult | None = None
    registration_payload: RegistrationPayload | None = None
    banking_package: BankingReadinessPackage | None = None
    vfs_snapshot: dict[str, str] = Field(default_factory=dict)


class AuditFinding(BaseModel):
    """Individual audit verification issue discovered in workspace artifacts."""

    severity: Literal["critical", "warning", "info"]
    check_name: str
    artifact_path: str
    message: str
    remediation: str = ""


class ComplianceAuditResult(BaseModel):
    """Structured audit report able to reject or return artifacts for revision."""

    verdict: Literal["APPROVED", "CHANGES_REQUIRED", "REJECTED"]
    quality_score: float = Field(ge=0.0, le=100.0)
    citation_grounding_passed: bool
    cost_verification_passed: bool
    activity_mapping_passed: bool
    schema_validation_passed: bool
    pii_masking_passed: bool
    unsupported_claims_detected: list[str] = Field(default_factory=list)
    findings: list[AuditFinding] = Field(default_factory=list)
    audited_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


# ---------------------------------------------------------------------------
# HITL & Validation Utilities
# ---------------------------------------------------------------------------


class HITLDecisionPayload(BaseModel):
    """Structured human approval or edit request resuming a paused LangGraph interrupt."""

    gate_id: str
    gate_type: Literal["jurisdiction_lock", "submission_signoff"]
    decision: Literal["approve", "reject", "request_edits"]
    authorized_by_user: bool = False
    selected_pathway: Literal["Mainland_DET", "FreeZone"] | None = None
    selected_authority: str | None = None
    decision_notes: str = ""


def validate_handoff(
    *,
    from_agent: AgentName,
    to_agent: AgentName,
    payload: BaseModel,
    target_model: type[BaseModel],
    target_data: dict[str, Any],
    vfs_artifacts: list[str] | None = None,
    requires_hitl_gate: str | None = None,
) -> tuple[BaseModel, AgentHandoff]:
    """Validate producer schema + target consumer input contract cleanly before delegation."""
    try:
        validated_input = target_model.model_validate(target_data)
    except Exception as exc:
        raise ValidationError(
            f"Agent handoff validation failed ({from_agent.value} -> {to_agent.value}): {exc}"
        ) from exc

    handoff = AgentHandoff(
        from_agent=from_agent,
        to_agent=to_agent,
        vfs_artifacts=vfs_artifacts or [],
        requires_hitl_gate=requires_hitl_gate,
        payload_schema=f"{type(payload).__name__}->{target_model.__name__}",
        validated=True,
    )
    return validated_input, handoff
