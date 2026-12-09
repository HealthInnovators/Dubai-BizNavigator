"""Replaceable Guardrails port interface, action policies, and legal safety types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class GuardrailAction(StrEnum):
    """Explicit guardrail enforcement outcomes supporting fail-closed escalation."""

    ALLOW = "allow"
    BLOCK = "block"
    REDACT = "redact"
    REJECT = "reject"
    CLARIFY = "request_clarification"
    REQUIRE_HUMAN_REVIEW = "require_human_review"
    ESCALATE_TO_ADMIN = "escalate_to_admin"


class EvidenceCategory(StrEnum):
    """Required provenance labeling separating official facts from AI estimates."""

    OFFICIAL_VERIFIED = "official_verified_regulatory_requirement"
    RETRIEVED_UNVERIFIED = "retrieved_unverified_information"
    AI_INTERPRETATION = "ai_generated_interpretation"
    BUSINESS_RECOMMENDATION = "business_recommendation"
    ESTIMATED_COST = "estimated_cost"
    USER_ASSUMPTION = "user_provided_assumption"


class GuardrailVerdict(BaseModel):
    """Standardized evaluation result returned by any swappable guardrails adapter."""

    allowed: bool
    action: GuardrailAction = GuardrailAction.ALLOW
    rail_name: str
    reason: str = ""
    sanitized_content: str | None = None
    violations: list[str] = Field(default_factory=list)
    redacted_categories: list[str] = Field(default_factory=list)
    requires_hitl: bool = False
    escalate_to_admin: bool = False
    evidence_posture: EvidenceCategory | None = None


class GuardrailsPort(ABC):
    """Abstract adapter decoupling AI safety policy engines from business workflows."""

    @abstractmethod
    async def validate_input(
        self, text: str, *, context: dict[str, Any] | None = None
    ) -> GuardrailVerdict:
        """Screen incoming user prompts for injection, jailbreaks, cross-tenant probes & PII."""
        ...

    @abstractmethod
    async def validate_retrieval(
        self,
        *,
        source_url: str,
        content: str,
        task_topic: str = "",
        context: dict[str, Any] | None = None,
    ) -> GuardrailVerdict:
        """Screen untrusted retrieved web/document text for domain trust and indirect injection."""
        ...

    @abstractmethod
    async def validate_tool_call(
        self,
        agent_name: str,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        context: dict[str, Any] | None = None,
    ) -> GuardrailVerdict:
        """Enforce authorization, tenant ownership, tool allowlists, business rules & HITL."""
        ...

    @abstractmethod
    async def validate_output(
        self,
        agent_name: str,
        output_text: str,
        *,
        context: dict[str, Any] | None = None,
    ) -> GuardrailVerdict:
        """Validate legal safety, citations, structured payloads, and zero sensitive data leakage."""
        ...
