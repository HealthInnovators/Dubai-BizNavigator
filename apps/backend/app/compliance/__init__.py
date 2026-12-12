"""Phase 12 UAE Tax and Regulatory Compliance Engine package."""

from app.compliance.assessment_engine import (
    ComplianceAssessmentProfile,
    ComplianceDomainReport,
    CorporateTaxAssessment,
    DomainObligationFinding,
    VATAssessment,
    evaluate_compliance_obligations,
)
from app.compliance.calendar import (
    ComplianceCalendarEntry,
    generate_workspace_compliance_calendar,
)
from app.compliance.change_management import (
    RegulatoryChangeEvaluation,
    evaluate_regulatory_change_impact,
)
from app.compliance.rules import (
    ComplianceRuleConfig,
    CorporateTaxConfig,
    OfficialRuleVerificationResult,
    VATThresholdConfig,
    verify_current_official_rules,
)

__all__ = [
    "ComplianceAssessmentProfile",
    "ComplianceCalendarEntry",
    "ComplianceDomainReport",
    "ComplianceRuleConfig",
    "CorporateTaxAssessment",
    "CorporateTaxConfig",
    "DomainObligationFinding",
    "OfficialRuleVerificationResult",
    "RegulatoryChangeEvaluation",
    "VATAssessment",
    "VATThresholdConfig",
    "evaluate_compliance_obligations",
    "evaluate_regulatory_change_impact",
    "generate_workspace_compliance_calendar",
    "verify_current_official_rules",
]
