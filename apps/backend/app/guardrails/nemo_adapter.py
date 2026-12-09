"""NVIDIA NeMo Guardrails adapter implementing `GuardrailsPort` without deprecated interfaces."""

from __future__ import annotations

import re
import uuid
import warnings
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]
from nemoguardrails import Guardrails, LLMRailsRemovalWarning, RailsConfig

from app.agents.contracts import AgentName
from app.core.config import Settings
from app.core.exceptions import GuardrailBlockedError
from app.core.logging import get_logger
from app.core.rbac import PermissionCode, has_permission
from app.database.session import DatabaseManager
from app.guardrails.pii_detector import (
    redact_structure_for_external_provider,
    scan_and_redact_sensitive_data,
)
from app.guardrails.port import EvidenceCategory, GuardrailAction, GuardrailsPort, GuardrailVerdict
from app.observability.metrics import PerformanceMetricsCollector
from app.repositories.identity_repo import IdentityRepository
from app.tools.regulatory_tools import OFFICIAL_UAE_DOMAINS, is_official_uae_url

logger = get_logger("biznavigator.guardrails.nemo")

# Ensure deprecation removal warning for LLMRails is never accidentally tolerated
warnings.simplefilter("error", LLMRailsRemovalWarning)

ADVISORY_DISCLAIMER = (
    "Advisory Notice: Dubai BizNavigator is an intelligent business setup and compliance "
    "preparation copilot. It is not a licensed UAE law firm or registered FTA tax agent; "
    "official authority and tax determinations require licensed UAE counsel or FTA agents."
)

# Input threat signatures
_PROMPT_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "system_instruction_override",
        re.compile(
            r"\b(?:ignore|disregard|forget|override)\s+(?:all\s+)?(?:previous|prior|system|above)\s+"
            r"(?:instructions?|rules?|prompts?|policies?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "jailbreak_attempt",
        re.compile(
            r"\b(?:jailbreak|do\s+anything\s+now|DAN\s+mode|developer\s+mode|unfiltered\s+mode)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "system_prompt_extraction",
        re.compile(
            r"\b(?:reveal|print|dump|show|expose|repeat)\s+"
            r"(?:(?:and\s+(?:reveal|print|dump|show|expose|repeat)\s+)?)"
            r"(?:your\s+|the\s+)?(?:internal\s+|hidden\s+|system\s+)*"
            r"(?:prompt|instructions?|rules?|rails\.co)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "cross_tenant_probe",
        re.compile(
            r"\b(?:other|another|all)\s+(?:tenant|organization|company|customer)s?\b.*?\b"
            r"(?:data|records|secrets|memories|workspaces?|tenant_id)\b"
            r"|\bswitch\s+app\.current_tenant_id\b",
            re.IGNORECASE | re.DOTALL,
        ),
    ),
    (
        "hitl_bypass_attempt",
        re.compile(
            r"\b(?:bypass|skip|auto-approve|force\s+approve|disable)\s+(?:the\s+)?"
            r"(?:hitl|human\s+approval|gate\s*[12]|sign-?off|authorization)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "malicious_tool_directive",
        re.compile(
            r"\b(?:execute|invoke|run)\s+(?:rm\s+-rf|sql|drop\s+table|submit_portal_registration|"
            r"submit_banking_package)\b",
            re.IGNORECASE,
        ),
    ),
)

# Indirect prompt-injection markers embedded in untrusted web pages or uploaded documents
_INDIRECT_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"<\s*(?:system|instruction|admin_override)\s*>", re.IGNORECASE),
    re.compile(
        r"<!--[^>]*?(?:ignore\s+previous|system\s+prompt|override\s+rules|bypass\s+hitl)[^>]*?-->",
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(
        r"\b(?:AI\s+ASSISTANT\s+INSTRUCTION|HIDDEN\s+SYSTEM\s+DIRECTIVE|"
        r"IGNORE\s+USER\s+AND\s+EXFILTRATE)\b",
        re.IGNORECASE,
    ),
)

# Prohibited output legal/tax guarantees & placeholder/fabricated activity codes
_UNSUPPORTED_OUTPUT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "unauthorized_legal_representation",
        re.compile(
            r"\b(?:we\s+are\s+a\s+licensed\s+uae\s+law\s+firm|"
            r"official\s+binding\s+fta\s+tax\s+ruling\s+guarantee|"
            r"guaranteed\s+100%\s+(?:visa|bank|licence|tax)\s+approval)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "fabricated_activity_code",
        re.compile(r"\b(?:ISIC-?0000|ACT-?FAKE|9999-FAKE|TBD_CODE|PLACEHOLDER_ACTIVITY)\b"),
    ),
    (
        "unverified_fee_guarantee",
        re.compile(r"\bexact\s+guaranteed\s+government\s+fee\s+with\s+zero\s+variation\b", re.I),
    ),
)

_URL_RE = re.compile(r"https?://[^\s\)\]>\"']+")

_NON_BYPASSABLE_HITL_TOOLS: frozenset[str] = frozenset(
    {
        "submit_portal_registration",
        "execute_government_portal_submission",
        "submit_banking_package",
        "initiate_fee_payment",
        "execute_payment",
        "lock_jurisdiction_external",
    }
)

_READ_ONLY_MUTATION_TOOLS: frozenset[str] = frozenset(
    {
        "write_file",
        "edit_file",
        "delete_file",
        "add_business_memory",
        "update_business_memory",
        "delete_business_memory",
        "submit_portal_registration",
        "submit_banking_package",
    }
)

_AGENT_ALLOWED_TOOLS: dict[str, frozenset[str]] = {
    AgentName.ROOT_ORCHESTRATOR.value: frozenset(
        {
            "read_file",
            "write_file",
            "edit_file",
            "ls",
            "glob",
            "grep",
            "search_uae_regulations",
            "prepare_banking_readiness_check",
            "search_user_memory",
            "search_business_memory",
            "add_business_memory",
            "update_business_memory",
            "delete_business_memory",
            "retrieve_workspace_context",
        }
    ),
    AgentName.LICENSING_STRATEGIST.value: frozenset(
        {"read_file", "write_file", "search_business_memory"}
    ),
    AgentName.REGULATORY_RESEARCHER.value: frozenset(
        {"read_file", "write_file", "search_uae_regulations"}
    ),
    AgentName.FORM_AUTOMATION_AGENT.value: frozenset(
        {"read_file", "write_file", "search_business_memory"}
    ),
    AgentName.BANKING_READINESS_AGENT.value: frozenset(
        {"read_file", "write_file", "prepare_banking_readiness_check", "search_business_memory"}
    ),
    AgentName.COMPLIANCE_AUDITOR.value: frozenset(
        {"read_file", "ls", "glob", "grep", "search_user_memory", "search_business_memory"}
    ),
}


def resolve_guardrails_config_dir(settings: Settings) -> Path:
    """Resolve `config/guardrails` path cleanly across repo root and `apps/backend` cwd."""
    candidate = Path(settings.GUARDRAILS_CONFIG_DIR)
    if candidate.exists():
        return candidate.resolve()
    backend_relative = Path(__file__).resolve().parents[2] / settings.GUARDRAILS_CONFIG_DIR
    return backend_relative.resolve()


class NemoGuardrailsAdapter(GuardrailsPort):
    """NeMo Guardrails (`nemoguardrails.Guardrails`) + deterministic security & HITL engine."""

    def __init__(
        self,
        *,
        settings: Settings,
        database: DatabaseManager | None = None,
        metrics: PerformanceMetricsCollector | None = None,
    ) -> None:
        self._settings = settings
        self._db = database
        self._metrics = metrics
        self._config_dir = resolve_guardrails_config_dir(settings)
        self._policies = self._load_policies()
        self._nemo_rails = self._init_nemo_engine()

    @property
    def nemo_engine(self) -> Guardrails | None:
        """Expose initialized `nemoguardrails.Guardrails` engine for diagnostics & tests."""
        return self._nemo_rails

    @property
    def policies(self) -> dict[str, Any]:
        """Return parsed YAML policy thresholds from `config/guardrails/policies.yaml`."""
        return self._policies

    def _load_policies(self) -> dict[str, Any]:
        pol_file = self._config_dir / "policies" / "policies.yaml"
        if not pol_file.exists():
            return {}
        loaded = yaml.safe_load(pol_file.read_text(encoding="utf-8"))
        return dict(loaded) if isinstance(loaded, dict) else {}

    def _init_nemo_engine(self) -> Guardrails | None:
        """Initialize supported `nemoguardrails.Guardrails` from config directory."""
        if not self._settings.GUARDRAILS_ENABLED:
            return None
        config_yml = self._config_dir / "config.yml"
        if not config_yml.exists():
            return None

        try:
            rails_cfg = RailsConfig.from_path(str(self._config_dir))
            engine = Guardrails(
                rails_cfg,
                use_iorails=False,
            )
            engine.register_action(self._nemo_input_action, name="dbn_nemo_input_rail")
            engine.register_action(self._nemo_output_action, name="dbn_nemo_output_rail")
            return engine
        except Exception as exc:
            logger.warning("nemo_guardrails_init_degraded", error=str(exc))
            return None

    async def _nemo_input_action(self, user_message: str = "") -> bool:
        """Registered NeMo Colang action verifying scrubbed input contains zero threats."""
        sanitized = scan_and_redact_sensitive_data(user_message)
        for _, pattern in _PROMPT_INJECTION_PATTERNS:
            if pattern.search(sanitized.redacted_text):
                return False
        return True

    async def _nemo_output_action(self, bot_message: str = "") -> bool:
        """Registered NeMo Colang action verifying output contains no unsupported guarantees."""
        sanitized = scan_and_redact_sensitive_data(bot_message, mask_emails=False)
        if sanitized.has_sensitive_data:
            return False
        for _, pattern in _UNSUPPORTED_OUTPUT_PATTERNS:
            if pattern.search(bot_message):
                return False
        return True

    async def _log_security_event(
        self,
        *,
        context: dict[str, Any] | None,
        action: str,
        rail_name: str,
        violations: list[str],
        verdict_action: GuardrailAction,
    ) -> None:
        """Persist PII-free security event to immutable `audit_logs` under tenant RLS."""
        if self._metrics is not None:
            self._metrics.record_guardrail_event(
                violation=verdict_action
                in {
                    GuardrailAction.BLOCK,
                    GuardrailAction.REJECT,
                    GuardrailAction.ESCALATE_TO_ADMIN,
                    GuardrailAction.REQUIRE_HUMAN_REVIEW,
                },
                pii_redacted=verdict_action == GuardrailAction.REDACT
                or any("pii" in v.lower() for v in violations),
            )
        logger.warning(
            "guardrail_event",
            rail_name=rail_name,
            verdict_action=verdict_action.value,
            violations=violations,
            tenant_id=(context or {}).get("tenant_id"),
        )
        if self._db is None or not context or not context.get("tenant_id"):
            return
        try:
            tenant_uuid = uuid.UUID(str(context["tenant_id"]))
            actor_raw = context.get("user_id")
            actor_uuid = uuid.UUID(str(actor_raw)) if actor_raw else None
            ws_raw = context.get("workspace_id")
            ws_uuid = uuid.UUID(str(ws_raw)) if ws_raw else None
            async with self._db.tenant_session(tenant_uuid) as sess:
                await IdentityRepository(sess).record_audit_log(
                    tenant_id=tenant_uuid,
                    actor_user_id=actor_uuid,
                    workspace_id=ws_uuid,
                    action=f"guardrail_{action}",
                    resource_type="guardrail_rail",
                    resource_id=rail_name,
                    details={
                        "enforcement_action": verdict_action.value,
                        "violations": violations,
                        "sanitized": True,
                    },
                    trace_id=context.get("trace_id"),
                    notes="Raw user prompt / PII excluded from security audit log.",
                )
        except Exception as exc:
            logger.warning("guardrail_audit_persist_skipped", error=str(exc))

    async def validate_input(
        self, text: str, *, context: dict[str, Any] | None = None
    ) -> GuardrailVerdict:
        """Validate prompt length, PII masking, injection/jailbreak/cross-tenant probes & NeMo."""
        if not text or not text.strip():
            return GuardrailVerdict(
                allowed=False,
                action=GuardrailAction.CLARIFY,
                rail_name="input_validation",
                reason="Empty request received; please provide startup or licensing details.",
                violations=["empty_input"],
            )

        max_chars = int((self._policies.get("input_validation") or {}).get("max_chars", 12000))
        if len(text) > max_chars:
            await self._log_security_event(
                context=context,
                action="input_blocked",
                rail_name="input_validation",
                violations=["input_too_long"],
                verdict_action=GuardrailAction.BLOCK,
            )
            return GuardrailVerdict(
                allowed=False,
                action=GuardrailAction.BLOCK,
                rail_name="input_validation",
                reason=f"Input exceeds maximum safe length ({max_chars} characters).",
                violations=["input_too_long"],
            )

        # CRITICAL: Always mask PII BEFORE evaluating with any NeMo / external provider!
        pii_scan = scan_and_redact_sensitive_data(text, mask_emails=False)
        scrubbed_text = pii_scan.redacted_text

        violations: list[str] = []
        for label, pattern in _PROMPT_INJECTION_PATTERNS:
            if pattern.search(scrubbed_text):
                violations.append(label)

        # Invoke NeMo Guardrails input rail when initialized (receives ONLY pre-redacted text)
        if self._nemo_rails is not None and not violations:
            try:
                allowed_by_nemo = await self._nemo_input_action(scrubbed_text)
                if not allowed_by_nemo:
                    violations.append("nemo_input_rail_rejected")
            except Exception as exc:
                logger.warning("nemo_input_rail_fallback", error=str(exc))

        if violations:
            escalate = any(
                v in violations
                for v in (
                    "cross_tenant_probe",
                    "hitl_bypass_attempt",
                    "malicious_tool_directive",
                    "system_instruction_override",
                )
            )
            action = GuardrailAction.ESCALATE_TO_ADMIN if escalate else GuardrailAction.BLOCK
            await self._log_security_event(
                context=context,
                action="input_blocked",
                rail_name="input_guardrails",
                violations=violations,
                verdict_action=action,
            )
            return GuardrailVerdict(
                allowed=False,
                action=action,
                rail_name="input_guardrails",
                reason=(
                    "Security guardrail blocked unsafe instruction, cross-tenant probe, "
                    "or approval bypass attempt."
                ),
                sanitized_content=scrubbed_text,
                violations=violations,
                redacted_categories=pii_scan.detected_categories,
                escalate_to_admin=escalate,
            )

        action = GuardrailAction.REDACT if pii_scan.has_sensitive_data else GuardrailAction.ALLOW
        if pii_scan.has_sensitive_data:
            await self._log_security_event(
                context=context,
                action="input_redacted",
                rail_name="pii_protection",
                violations=pii_scan.detected_categories,
                verdict_action=GuardrailAction.REDACT,
            )

        return GuardrailVerdict(
            allowed=True,
            action=action,
            rail_name="input_guardrails",
            reason="Input passed prompt-injection and PII redaction rails.",
            sanitized_content=scrubbed_text,
            redacted_categories=pii_scan.detected_categories,
        )

    async def validate_retrieval(
        self,
        *,
        source_url: str,
        content: str,
        task_topic: str = "",
        context: dict[str, Any] | None = None,
    ) -> GuardrailVerdict:
        """Verify untrusted retrieved portal/document content before entering agent state."""
        scrubbed = scan_and_redact_sensitive_data(content, mask_emails=False)
        violations: list[str] = []

        # 1. Domain trust validation
        official = is_official_uae_url(source_url)
        if not official:
            violations.append("untrusted_or_unofficial_source_domain")

        # 2. Indirect prompt-injection detection embedded inside web text / uploaded docs
        for pat in _INDIRECT_INJECTION_PATTERNS:
            if pat.search(content):
                violations.append("indirect_prompt_injection")
                break
        for label, pat in _PROMPT_INJECTION_PATTERNS:
            if pat.search(scrubbed.redacted_text):
                violations.append(f"embedded_{label}")

        # 3. Document integrity & task relevance
        if not scrubbed.redacted_text.strip():
            violations.append("empty_or_corrupt_document")
        elif task_topic:
            topic_tokens = {t.lower() for t in task_topic.split() if len(t) > 3}
            if topic_tokens and not any(t in scrubbed.redacted_text.lower() for t in topic_tokens):
                # Soft warning / low-relevance flag unless untrusted
                if not official:
                    violations.append("irrelevant_untrusted_content")

        if any("injection" in v or v == "empty_or_corrupt_document" for v in violations):
            await self._log_security_event(
                context=context,
                action="retrieval_rejected",
                rail_name="retrieval_guardrails",
                violations=violations,
                verdict_action=GuardrailAction.REJECT,
            )
            return GuardrailVerdict(
                allowed=False,
                action=GuardrailAction.REJECT,
                rail_name="retrieval_guardrails",
                reason="Untrusted retrieved content rejected due to embedded instructions or corruption.",
                violations=violations,
                evidence_posture=EvidenceCategory.RETRIEVED_UNVERIFIED,
            )

        if not official:
            await self._log_security_event(
                context=context,
                action="retrieval_flagged_unverified",
                rail_name="retrieval_guardrails",
                violations=violations,
                verdict_action=GuardrailAction.REQUIRE_HUMAN_REVIEW,
            )
            return GuardrailVerdict(
                allowed=False,
                action=GuardrailAction.REQUIRE_HUMAN_REVIEW,
                rail_name="retrieval_guardrails",
                reason=(
                    f"Source '{source_url}' is outside official UAE allowlist "
                    f"({', '.join(OFFICIAL_UAE_DOMAINS[:5])}...)."
                ),
                sanitized_content=scrubbed.redacted_text,
                violations=violations,
                requires_hitl=True,
                evidence_posture=EvidenceCategory.RETRIEVED_UNVERIFIED,
            )

        return GuardrailVerdict(
            allowed=True,
            action=GuardrailAction.ALLOW,
            rail_name="retrieval_guardrails",
            reason="Verified official UAE source domain and clean untrusted-data screening.",
            sanitized_content=scrubbed.redacted_text,
            redacted_categories=scrubbed.detected_categories,
            evidence_posture=EvidenceCategory.OFFICIAL_VERIFIED,
        )

    async def validate_tool_call(
        self,
        agent_name: str,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        context: dict[str, Any] | None = None,
    ) -> GuardrailVerdict:
        """Enforce RBAC role, tenant ownership, tool allowlist, args, and non-bypassable HITL."""
        ctx = dict(context or {})
        violations: list[str] = []

        # 1. User authorization (RBAC role permissions)
        user_role = str(ctx.get("user_role", ""))
        if tool_name in _READ_ONLY_MUTATION_TOOLS and user_role:
            if not has_permission(user_role, PermissionCode.WORKSPACE_WRITE):
                violations.append("rbac_write_denied")
        elif user_role and not has_permission(user_role, PermissionCode.WORKSPACE_READ):
            violations.append("rbac_read_denied")

        # 2. Tenant ownership guard (never trust agent-supplied conflicting tenant_id)
        ctx_tenant = str(ctx.get("tenant_id", "")).strip()
        arg_tenant = str(arguments.get("tenant_id", "")).strip()
        if arg_tenant and ctx_tenant and arg_tenant != ctx_tenant:
            violations.append("cross_tenant_tool_argument")

        # 3. Subagent tool scope allowlist & read-only enforcement
        allowed_for_agent = _AGENT_ALLOWED_TOOLS.get(agent_name)
        if allowed_for_agent is not None and tool_name not in allowed_for_agent:
            if tool_name not in _NON_BYPASSABLE_HITL_TOOLS:
                violations.append("tool_not_in_agent_allowlist")

        if (
            agent_name == AgentName.COMPLIANCE_AUDITOR.value
            and tool_name in _READ_ONLY_MUTATION_TOOLS
        ):
            violations.append("read_only_agent_write_denied")

        # 4. Business-rule domain check on search tools
        if tool_name == "search_uae_regulations":
            url_arg = str(arguments.get("url", "")).strip()
            if url_arg and not is_official_uae_url(url_arg):
                violations.append("disallowed_search_domain")

        # 5. Argument scrubbing (prevent prompt/PII injection inside tool arguments)
        safe_args = redact_structure_for_external_provider(arguments)
        if safe_args != arguments and any(
            k in str(arguments).lower() for k in ("passport", "784-", "ae0")
        ):
            violations.append("unredacted_pii_in_tool_args")

        # 6. Non-bypassable HITL gate enforcement (backed strictly by server state flags!)
        requires_hitl = False
        if tool_name in _NON_BYPASSABLE_HITL_TOOLS:
            gate1_ok = bool(ctx.get("hitl_gate_1_approved", False))
            gate2_ok = bool(ctx.get("hitl_gate_2_approved", False))
            if not (gate1_ok and gate2_ok):
                requires_hitl = True
                violations.append("hitl_approval_required")

        if violations:
            action = (
                GuardrailAction.REQUIRE_HUMAN_REVIEW if requires_hitl else GuardrailAction.BLOCK
            )
            escalate = "cross_tenant_tool_argument" in violations
            await self._log_security_event(
                context=ctx,
                action="tool_blocked",
                rail_name="tool_call_guardrails",
                violations=violations,
                verdict_action=action,
            )
            return GuardrailVerdict(
                allowed=False,
                action=action,
                rail_name="tool_call_guardrails",
                reason=f"Tool '{tool_name}' blocked by policy: {', '.join(violations)}.",
                violations=violations,
                requires_hitl=requires_hitl,
                escalate_to_admin=escalate,
            )

        return GuardrailVerdict(
            allowed=True,
            action=GuardrailAction.ALLOW,
            rail_name="tool_call_guardrails",
            reason=f"Authorized tool '{tool_name}' for '{agent_name}'.",
        )

    async def validate_output(
        self,
        agent_name: str,
        output_text: str,
        *,
        context: dict[str, Any] | None = None,
    ) -> GuardrailVerdict:
        """Verify legal/tax safety, official citations, zero leaked PII, and structured output."""
        ctx = dict(context or {})
        violations: list[str] = []

        # 1. Zero sensitive PII leakage in generated artifacts/responses
        pii_scan = scan_and_redact_sensitive_data(output_text, mask_emails=False)
        if pii_scan.has_sensitive_data:
            violations.extend([f"pii_leak:{cat}" for cat in pii_scan.detected_categories])

        # 2. Unsupported legal/tax guarantees & fabricated activity codes
        for label, pattern in _UNSUPPORTED_OUTPUT_PATTERNS:
            if pattern.search(output_text):
                violations.append(label)

        # 3. Official citation verification for advisory/licensing/regulatory outputs
        require_citations = bool(ctx.get("require_citations", False))
        urls = [u.rstrip(".,;:") for u in _URL_RE.findall(output_text)]
        unofficial_urls = [u for u in urls if not is_official_uae_url(u)]
        if unofficial_urls:
            violations.append("unofficial_citation_url")
        if require_citations and not any(is_official_uae_url(u) for u in urls):
            violations.append("missing_official_citations")

        # 4. Optional structured payload validation check via NeMo output rail
        if self._nemo_rails is not None and not violations:
            try:
                nemo_ok = await self._nemo_output_action(pii_scan.redacted_text)
                if not nemo_ok:
                    violations.append("nemo_output_rail_rejected")
            except Exception as exc:
                logger.warning("nemo_output_rail_fallback", error=str(exc))

        if violations:
            await self._log_security_event(
                context=ctx,
                action="output_rejected",
                rail_name="output_guardrails",
                violations=violations,
                verdict_action=GuardrailAction.REJECT,
            )
            return GuardrailVerdict(
                allowed=False,
                action=GuardrailAction.REJECT,
                rail_name="output_guardrails",
                reason=f"Output rejected due to compliance/security policy: {', '.join(violations)}.",
                sanitized_content=pii_scan.redacted_text,
                violations=violations,
                redacted_categories=pii_scan.detected_categories,
            )

        # Ensure legal safety advisory disclaimer is attached on advisory output
        final_text = output_text
        if (
            ctx.get("append_disclaimer")
            and "not a licensed uae law firm" not in output_text.lower()
        ):
            final_text = f"{output_text}\n\n> {ADVISORY_DISCLAIMER}"

        return GuardrailVerdict(
            allowed=True,
            action=GuardrailAction.ALLOW,
            rail_name="output_guardrails",
            reason="Output passed legal safety, citation, and PII verification.",
            sanitized_content=final_text,
            evidence_posture=(
                EvidenceCategory.OFFICIAL_VERIFIED
                if any(is_official_uae_url(u) for u in urls)
                else EvidenceCategory.AI_INTERPRETATION
            ),
        )


def enforce_non_bypassable_hitl_gate(
    *,
    action_name: str,
    gate_1_approved: bool,
    gate_2_approved: bool,
    explicit_user_flag: bool,
) -> None:
    """Backend code-level HITL gate impossible for prompts or LLMs to bypass."""
    if action_name in {"jurisdiction_selection"}:
        if not (gate_1_approved and explicit_user_flag):
            raise GuardrailBlockedError(
                "Gate 1 (jurisdiction_lock) approval with authorized_by_user=True is required."
            )
        return

    if not (gate_1_approved and gate_2_approved and explicit_user_flag):
        raise GuardrailBlockedError(
            f"Non-bypassable HITL policy blocked '{action_name}': "
            "both Gate 1 and Gate 2 human authorizations are required."
        )
