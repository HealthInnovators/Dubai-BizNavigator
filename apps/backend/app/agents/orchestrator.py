"""Root orchestrator built on DeepAgents (`create_deep_agent`) and LangGraph."""

from __future__ import annotations

import time
import uuid
from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING, Any

from deepagents import DeepAgentState, create_deep_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, StreamMode

from app.agents.contracts import AgentName, HITLDecisionPayload, WorkflowPhase
from app.agents.controls import (
    CircuitBreaker,
    ExecutionControlConfig,
    IdempotencyRegistry,
)
from app.agents.subagents import (
    build_banking_readiness_subagent,
    build_compliance_auditor_subagent,
    build_default_agent_registry,
    build_form_automation_subagent,
    build_licensing_strategist_subagent,
    build_regulatory_researcher_subagent,
)
from app.agents.vfs import (
    TenantScopedWorkspaceBackend,
    make_agent_filesystem_permissions,
)
from app.core.config import Settings
from app.core.exceptions import GuardrailBlockedError
from app.core.logging import get_logger, redact_sensitive_value
from app.guardrails.port import GuardrailsPort
from app.memory.mem0_service import Mem0MemoryService
from app.observability.langfuse_client import LangfuseObservabilityService
from app.tools.banking_tools import prepare_banking_readiness_check
from app.tools.regulatory_tools import build_regulatory_tools

if TYPE_CHECKING:
    from app.workflows.setup_graph import SetupWorkflowState

logger = get_logger("biznavigator.agents.orchestrator")

ORCHESTRATOR_SYSTEM_PROMPT = (
    "You are dubai-biznavigator-orchestrator, the root multi-agent coordinator for Dubai BizNavigator. "
    "Understand the founder's UAE setup goals, identify missing fields, delegate specialist work across "
    "licensing-strategist, regulatory-researcher, form-automation-agent, banking-readiness-agent, and "
    "compliance-auditor, maintain all /workspace artifacts cleanly per tenant, enforce HITL gates prior "
    "to registration or bank package submission, and NEVER fabricate regulatory evidence or expose chain-of-thought."
)


def classify_workflow_error_category(exc: BaseException) -> str:
    """Return a safe error category string without exception messages, tracebacks, or secrets."""
    if isinstance(exc, TimeoutError):
        return "timeout"
    if isinstance(exc, GuardrailBlockedError):
        return "guardrail_blocked"
    err_code = getattr(exc, "error_code", None)
    if isinstance(err_code, str) and err_code:
        return err_code.lower()
    return type(exc).__name__


def _resolve_chat_model(settings: Settings) -> BaseChatModel:
    """Resolve configured LLM provider or fall back to deterministic local stub cleanly."""
    if (
        settings.LLM_PROVIDER == "anthropic"
        and settings.ANTHROPIC_API_KEY.get_secret_value().strip()
    ):
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=settings.LLM_MODEL,
            api_key=settings.ANTHROPIC_API_KEY,
            timeout=settings.AGENT_WORKFLOW_TIMEOUT_SECONDS,
            stop=None,
        )
    if settings.LLM_PROVIDER in {"openai", "openai_compatible"} and (
        settings.OPENAI_API_KEY.get_secret_value().strip()
    ):
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=settings.LLM_MODEL,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
            timeout=settings.AGENT_WORKFLOW_TIMEOUT_SECONDS,
        )
    if not settings.is_testing:
        required_key = (
            "ANTHROPIC_API_KEY"
            if settings.LLM_PROVIDER == "anthropic"
            else "OPENAI_API_KEY"
        )
        raise RuntimeError(
            f"Missing required LLM credentials ({required_key}) for provider "
            f"'{settings.LLM_PROVIDER}' outside testing environment."
        )
    return GenericFakeChatModel(
        messages=iter(
            [
                AIMessage(
                    content=(
                        "Delegated structured multi-agent execution completed via "
                        "dubai-biznavigator-orchestrator."
                    )
                )
            ]
        )
    )


def build_root_deep_agent(
    *,
    settings: Settings,
    tenant_id: str | None = None,
    workflow_id: str | None = None,
    checkpointer: Any | None = None,
    circuit_breaker: CircuitBreaker | None = None,
    model_override: BaseChatModel | None = None,
) -> CompiledStateGraph[Any, Any, Any, Any]:
    """Construct the official `create_deep_agent` root orchestrator with 5 subagents & VFS."""
    breaker = circuit_breaker or CircuitBreaker(name="uae_regulatory_portal")
    reg_tools = build_regulatory_tools(settings, breaker)
    subagents = [
        build_licensing_strategist_subagent(),
        build_regulatory_researcher_subagent(reg_tools),
        build_form_automation_subagent(),
        build_banking_readiness_subagent([prepare_banking_readiness_check]),
        build_compliance_auditor_subagent(),
    ]
    vfs_backend = TenantScopedWorkspaceBackend(tenant_id=tenant_id, workflow_id=workflow_id)
    model = model_override or _resolve_chat_model(settings)

    return create_deep_agent(
        model=model,
        tools=[*reg_tools, prepare_banking_readiness_check],
        system_prompt=ORCHESTRATOR_SYSTEM_PROMPT,
        subagents=subagents,
        permissions=make_agent_filesystem_permissions(read_only=False),
        backend=vfs_backend,
        state_schema=DeepAgentState,
        checkpointer=checkpointer or MemorySaver(),
        name=AgentName.ROOT_ORCHESTRATOR.value,
    )


class DubaiBizNavigatorOrchestrator:
    """High-level facade coordinating DeepAgents root agent, LangGraph workflow, and telemetry."""

    def __init__(
        self,
        *,
        settings: Settings,
        observability: LangfuseObservabilityService,
        memory_service: Mem0MemoryService | None = None,
        guardrails: GuardrailsPort | None = None,
        checkpointer: Any | None = None,
        controls: ExecutionControlConfig | None = None,
    ) -> None:
        from app.workflows.setup_graph import build_setup_workflow_graph

        self._settings = settings
        self._observability = observability
        self._memory_service = memory_service
        self._guardrails = guardrails
        self._checkpointer = checkpointer or MemorySaver()
        self._controls = controls or ExecutionControlConfig(
            max_execution_steps=settings.AGENT_MAX_RECURSION_LIMIT,
            tool_timeout_seconds=min(settings.AGENT_WORKFLOW_TIMEOUT_SECONDS, 25.0),
        )
        self._circuit_breaker = CircuitBreaker(
            name="uae_regulatory_portal",
            failure_threshold=self._controls.circuit_failure_threshold,
            reset_timeout_seconds=self._controls.circuit_reset_seconds,
        )
        self._idempotency = IdempotencyRegistry()
        self._registry = build_default_agent_registry()
        self._workflow_starts: dict[str, float] = {}
        self._hitl_pause_starts: dict[str, float] = {}
        self._deep_agent = build_root_deep_agent(
            settings=self._settings,
            checkpointer=self._checkpointer,
            circuit_breaker=self._circuit_breaker,
        )
        self._workflow_graph = build_setup_workflow_graph(
            settings=self._settings,
            controls=self._controls,
            circuit_breaker=self._circuit_breaker,
            idempotency=self._idempotency,
            guardrails=self._guardrails,
            observability=self._observability,
            checkpointer=self._checkpointer,
        )

    def set_checkpointer(self, checkpointer: Any) -> None:
        """Rebind durable PostgreSQL checkpointer and rebuild DeepAgent & workflow graph."""
        from app.workflows.setup_graph import build_setup_workflow_graph

        self._checkpointer = checkpointer
        self._deep_agent = build_root_deep_agent(
            settings=self._settings,
            checkpointer=self._checkpointer,
            circuit_breaker=self._circuit_breaker,
        )
        self._workflow_graph = build_setup_workflow_graph(
            settings=self._settings,
            controls=self._controls,
            circuit_breaker=self._circuit_breaker,
            idempotency=self._idempotency,
            guardrails=self._guardrails,
            observability=self._observability,
            checkpointer=self._checkpointer,
        )

    @property
    def deep_agent(self) -> CompiledStateGraph[Any, Any, Any, Any]:
        """Return underlying compiled DeepAgents `create_deep_agent` orchestrator."""
        return self._deep_agent

    @property
    def workflow_graph(self) -> CompiledStateGraph[Any, Any, Any, Any]:
        """Return compiled durable LangGraph workflow StateGraph."""
        return self._workflow_graph

    @property
    def registry(self) -> Any:
        """Return authoritative governance contract registry."""
        return self._registry

    @staticmethod
    def build_thread_id(*, tenant_id: str, session_id: str) -> str:
        """Build tenant-isolated LangGraph checkpointer thread identifier."""
        return f"{tenant_id}:{session_id}"

    def _build_run_config(self, *, tenant_id: str, session_id: str) -> RunnableConfig:
        callbacks: list[Any] = []
        handler = self._observability.get_langchain_callback_handler()
        if handler is not None:
            callbacks.append(handler)
        cfg: RunnableConfig = {
            "configurable": {
                "thread_id": self.build_thread_id(tenant_id=tenant_id, session_id=session_id)
            },
            "recursion_limit": self._controls.max_execution_steps,
        }
        if callbacks:
            cfg["callbacks"] = callbacks
        return cfg

    async def stream_setup_workflow(
        self,
        *,
        tenant_id: str,
        session_id: str,
        user_id: str,
        startup_intake: dict[str, Any],
    ) -> AsyncGenerator[dict[str, Any], None]:
        """Execute workflow up to HITL pause or completion, yielding sanitized typed SSE events."""
        workflow_id = f"wf_{uuid.uuid4().hex[:12]}"

        # Input Guardrail Gate: fail-closed on prompt injection / cross-tenant probes / jailbreaks
        if self._guardrails is not None:
            combined_input = " ".join(
                str(startup_intake.get(k, ""))
                for k in ("company_name", "industry_sector", "business_description", "prompt")
                if startup_intake.get(k)
            ).strip()
            if combined_input:
                in_verdict = await self._guardrails.validate_input(
                    combined_input,
                    context={
                        "tenant_id": tenant_id,
                        "user_id": user_id,
                        "workspace_id": startup_intake.get("workspace_id"),
                    },
                )
                if not in_verdict.allowed:
                    raise GuardrailBlockedError(in_verdict.reason)
                if in_verdict.redacted_categories and startup_intake.get("business_description"):
                    desc_verdict = await self._guardrails.validate_input(
                        str(startup_intake["business_description"]),
                        context={"tenant_id": tenant_id, "user_id": user_id},
                    )
                    if desc_verdict.sanitized_content:
                        startup_intake = {
                            **startup_intake,
                            "business_description": desc_verdict.sanitized_content,
                        }

        memory_context_dict: dict[str, Any] = {}
        confirmation_prompts: list[str] = []
        if self._memory_service is not None:
            try:
                uuid.UUID(tenant_id)
                uuid.UUID(user_id)
                bundle = await self._memory_service.retrieve_workspace_context(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    workspace_id=startup_intake.get("workspace_id"),
                )
                memory_context_dict = bundle.model_dump(mode="json")
                confirmation_prompts = list(bundle.confirmation_prompts)
            except Exception as exc:
                logger.warning("pre_execution_mem0_retrieve_skipped", error=str(exc))

        initial_state: SetupWorkflowState = {
            "tenant_id": tenant_id,
            "workflow_id": workflow_id,
            "session_id": session_id,
            "user_id": user_id,
            "phase": WorkflowPhase.START.value,
            "step_count": 0,
            "audit_revision_count": 0,
            "cancelled": False,
            "raw_intake": redact_sensitive_value(startup_intake),
            "memory_context": memory_context_dict,
            "handoffs": [],
            "files": {},
        }
        config = self._build_run_config(tenant_id=tenant_id, session_id=session_id)

        if confirmation_prompts:
            yield {
                "event_type": "workflow_status",
                "phase": WorkflowPhase.USER_INTAKE.value,
                "agent_name": AgentName.ROOT_ORCHESTRATOR.value,
                "task_description": "Retrieved cross-session Mem0 business preferences",
                "status": "reused_context",
                "progress_summary": (
                    f"Loaded {len(confirmation_prompts)} prior memory item(s) requiring confirmation."
                ),
                "metadata": {"confirmation_prompts": confirmation_prompts},
            }

        stream_modes: list[StreamMode] = ["updates", "custom"]
        thread_key = self.build_thread_id(tenant_id=tenant_id, session_id=session_id)
        self._workflow_starts[thread_key] = time.perf_counter()
        self._observability.metrics.record_workflow_start()
        with (
            self._observability.tenant_trace_context(
                tenant_id=tenant_id,
                session_id=session_id,
                metadata={
                    "workflow_id": workflow_id,
                    "agent_name": AgentName.ROOT_ORCHESTRATOR.value,
                },
            ),
            self._observability.observe_component(
                name=AgentName.ROOT_ORCHESTRATOR.value,
                as_type="agent",
                metadata={
                    "workflow_id": workflow_id,
                    "tenant_id": tenant_id,
                    "organization_id": tenant_id,
                    "session_id": session_id,
                },
            ),
        ):
            try:
                async for mode, chunk in self._workflow_graph.astream(
                    initial_state,
                    config=config,
                    stream_mode=stream_modes,
                ):
                    if mode == "custom" and isinstance(chunk, dict):
                        yield chunk
                    elif mode == "updates" and isinstance(chunk, dict) and "__interrupt__" in chunk:
                        self._hitl_pause_starts[thread_key] = time.perf_counter()
                        interrupt_tuple = chunk["__interrupt__"]
                        payload = (
                            interrupt_tuple[0].value
                            if isinstance(interrupt_tuple, (tuple, list)) and interrupt_tuple
                            else {}
                        )
                        yield {
                            "event_type": "hitl_interrupt",
                            "phase": WorkflowPhase.HITL_GATE_1.value,
                            "agent_name": AgentName.ROOT_ORCHESTRATOR.value,
                            "task_description": "Workflow paused at HITL checkpoint",
                            "status": "awaiting_hitl",
                            "progress_summary": "Human decision required before continuing workflow.",
                            "metadata": payload
                            if isinstance(payload, dict)
                            else {"value": payload},
                        }
            except Exception as exc:
                self._observability.metrics.record_workflow_outcome(completed=False, failed=True)
                error_category = classify_workflow_error_category(exc)
                logger.error(
                    "orchestrator_workflow_failed",
                    workflow_id=workflow_id,
                    error_category=error_category,
                )
                yield {
                    "event_type": "workflow_failed",
                    "phase": WorkflowPhase.FAILED.value,
                    "agent_name": AgentName.ROOT_ORCHESTRATOR.value,
                    "task_description": "Workflow execution failed",
                    "status": "failed",
                    "progress_summary": f"Workflow failed ({error_category}).",
                    "metadata": {
                        "error_category": error_category,
                        "phase": WorkflowPhase.FAILED.value,
                    },
                }

    async def resume_hitl(
        self,
        *,
        tenant_id: str,
        session_id: str,
        decision: HITLDecisionPayload,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """Resume a checkpointed HITL interrupt cleanly using LangGraph Command(resume=...)."""
        config = self._build_run_config(tenant_id=tenant_id, session_id=session_id)
        thread_key = self.build_thread_id(tenant_id=tenant_id, session_id=session_id)
        paused_at = self._hitl_pause_starts.pop(thread_key, None)
        if paused_at is not None:
            self._observability.metrics.record_hitl_wait(time.perf_counter() - paused_at)

        stream_modes: list[StreamMode] = ["updates", "custom"]
        try:
            with (
                self._observability.tenant_trace_context(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    metadata={"gate_id": decision.gate_id, "gate_type": decision.gate_type},
                ),
                self._observability.observe_component(
                    name=f"{AgentName.ROOT_ORCHESTRATOR.value}.resume.{decision.gate_type}",
                    as_type="agent",
                    metadata={"tenant_id": tenant_id, "gate_type": decision.gate_type},
                ),
            ):
                async for mode, chunk in self._workflow_graph.astream(
                    Command(resume=decision.model_dump(mode="json")),
                    config=config,
                    stream_mode=stream_modes,
                ):
                    if mode == "custom" and isinstance(chunk, dict):
                        yield chunk
                    elif (
                        mode == "updates"
                        and isinstance(chunk, dict)
                        and "__interrupt__" in chunk
                    ):
                        self._hitl_pause_starts[thread_key] = time.perf_counter()
                        interrupt_tuple = chunk["__interrupt__"]
                        payload = (
                            interrupt_tuple[0].value
                            if isinstance(interrupt_tuple, (tuple, list)) and interrupt_tuple
                            else {}
                        )
                        meta = payload if isinstance(payload, dict) else {"value": payload}
                        phase = (
                            WorkflowPhase.HITL_GATE_2.value
                            if meta.get("gate_type") == "submission_signoff"
                            else WorkflowPhase.HITL_GATE_1.value
                        )
                        yield {
                            "event_type": "hitl_interrupt",
                            "phase": phase,
                            "agent_name": AgentName.ROOT_ORCHESTRATOR.value,
                            "task_description": f"Workflow paused at {phase}",
                            "status": "awaiting_hitl",
                            "progress_summary": "Human authorization required before continuing.",
                            "metadata": meta,
                        }
        except Exception as exc:
            self._observability.metrics.record_workflow_outcome(completed=False, failed=True)
            error_category = classify_workflow_error_category(exc)
            logger.error(
                "orchestrator_resume_failed",
                session_id=session_id,
                error_category=error_category,
            )
            yield {
                "event_type": "workflow_failed",
                "phase": WorkflowPhase.FAILED.value,
                "agent_name": AgentName.ROOT_ORCHESTRATOR.value,
                "task_description": "Workflow execution failed",
                "status": "failed",
                "progress_summary": f"Workflow failed ({error_category}).",
                "metadata": {
                    "error_category": error_category,
                    "phase": WorkflowPhase.FAILED.value,
                },
            }
            return

        final_state = await self.get_state(tenant_id=tenant_id, session_id=session_id)
        if final_state.get("phase") == WorkflowPhase.COMPLETED.value:
            started_at = self._workflow_starts.pop(thread_key, None)
            elapsed_sec = (time.perf_counter() - started_at) if started_at is not None else None
            self._observability.metrics.record_workflow_outcome(
                completed=True, failed=False, duration_seconds=elapsed_sec
            )
            audit_score = (final_state.get("audit_report") or {}).get("quality_score")
            if audit_score is not None:
                self._observability.record_score(
                    trace_id=str(final_state.get("workflow_id", thread_key)),
                    name="audit_quality_score",
                    value=float(audit_score) / 100.0,
                    comment="Automated ComplianceAuditor quality evaluation score.",
                )

        if self._memory_service is not None:
            if final_state.get("phase") == WorkflowPhase.COMPLETED.value:
                try:
                    uuid.UUID(tenant_id)
                    user_id = str(final_state.get("user_id", ""))
                    uuid.UUID(user_id)
                    ws_id = (final_state.get("raw_intake") or {}).get("workspace_id")
                    await self._memory_service.extract_and_persist_workflow_memories(
                        tenant_id=tenant_id,
                        user_id=user_id,
                        workspace_id=ws_id,
                        workflow_state=final_state,
                    )
                except Exception as exc:
                    logger.warning("post_execution_mem0_extract_skipped", error=str(exc))

    async def get_state(self, *, tenant_id: str, session_id: str) -> dict[str, Any]:
        """Inspect persisted LangGraph workflow state scoped strictly to tenant."""
        config = self._build_run_config(tenant_id=tenant_id, session_id=session_id)
        snapshot = await self._workflow_graph.aget_state(config)
        values = dict(snapshot.values or {}) if snapshot else {}
        if values and values.get("tenant_id") != tenant_id:
            return {}
        return values

    async def cancel_workflow(self, *, tenant_id: str, session_id: str) -> dict[str, Any]:
        """Mark checkpointed workflow state cancelled safely without losing audit history."""
        config = self._build_run_config(tenant_id=tenant_id, session_id=session_id)
        snapshot = await self._workflow_graph.aget_state(config)
        if not snapshot or not snapshot.values or snapshot.values.get("tenant_id") != tenant_id:
            return {"status": "not_found"}
        await self._workflow_graph.aupdate_state(
            config,
            {"cancelled": True, "phase": WorkflowPhase.CANCELLED.value},
        )
        return {"status": WorkflowPhase.CANCELLED.value, "session_id": session_id}

    async def run_tech_startup_demo(
        self,
        *,
        tenant_id: str = "demo-tenant",
        session_id: str | None = None,
    ) -> dict[str, Any]:
        """Execute a complete clearly labeled sample B2B SaaS startup setup demonstration."""
        sid = session_id or f"demo-{uuid.uuid4().hex[:8]}"
        sample_intake = {
            "company_name": "DesertPulse AI Cloud",
            "industry_sector": "B2B SaaS & Enterprise Cloud Software",
            "revenue_model": "Annual B2B SaaS Subscriptions",
            "uae_local_trade": False,
            "visa_quota_needed": 3,
            "office_preference": "coworking",
            "capital_aed": 75_000.0,
            "business_description": (
                "Sample demonstration startup offering B2B enterprise workflow automation SaaS "
                "primarily to MENA and European international enterprise customers."
            ),
            "founders": [
                {
                    "full_name": "Samira Al Zaabi (Sample Founder)",
                    "nationality": "UAE",
                    "is_uae_resident": True,
                    "ownership_percentage": 60.0,
                    "role_title": "CEO & Co-Founder",
                },
                {
                    "full_name": "Daniel Weber (Sample Co-Founder)",
                    "nationality": "Germany",
                    "is_uae_resident": False,
                    "ownership_percentage": 40.0,
                    "role_title": "CTO & Co-Founder",
                },
            ],
            "preferred_bank_tier": "digital",
            "is_sample_demo": True,
        }

        events: list[dict[str, Any]] = []
        gate_1_payload: dict[str, Any] = {}
        async for evt in self.stream_setup_workflow(
            tenant_id=tenant_id,
            session_id=sid,
            user_id="demo-user",
            startup_intake=sample_intake,
        ):
            events.append(evt)
            if evt.get("event_type") == "hitl_interrupt":
                gate_1_payload = dict(evt.get("metadata") or {})

        # Resolve Gate 1 transparently using the recommended Free Zone / DET authority
        rec_pathway = gate_1_payload.get("recommended_pathway", "FreeZone")
        rec_auth = gate_1_payload.get("recommended_authority", "DIC")
        gate_2_payload: dict[str, Any] = {}
        async for evt in self.resume_hitl(
            tenant_id=tenant_id,
            session_id=sid,
            decision=HITLDecisionPayload(
                gate_id=str(gate_1_payload.get("gate_id", "gate1_demo")),
                gate_type="jurisdiction_lock",
                decision="approve",
                authorized_by_user=True,
                selected_pathway=rec_pathway,
                selected_authority=rec_auth,
                decision_notes="[SAMPLE DEMO] Approved recommended tech startup jurisdiction.",
            ),
        ):
            events.append(evt)
            if evt.get("event_type") == "hitl_interrupt":
                gate_2_payload = dict(evt.get("metadata") or {})

        async for evt in self.resume_hitl(
            tenant_id=tenant_id,
            session_id=sid,
            decision=HITLDecisionPayload(
                gate_id=str(gate_2_payload.get("gate_id", "gate2_demo")),
                gate_type="submission_signoff",
                decision="approve",
                authorized_by_user=True,
                decision_notes="[SAMPLE DEMO] Authorized final package generation.",
            ),
        ):
            events.append(evt)

        final_state = await self.get_state(tenant_id=tenant_id, session_id=sid)
        return {
            "is_sample_demo": True,
            "notice": (
                "SAMPLE DEMONSTRATION WORKFLOW — Uses clearly labeled sample data and reference links; "
                "live portal evidence requires TAVILY_API_KEY and LLM credentials."
            ),
            "session_id": sid,
            "phase": final_state.get("phase"),
            "recommended_pathway": (final_state.get("licensing_recommendation") or {}).get(
                "recommended_pathway"
            ),
            "recommended_authority": (final_state.get("licensing_recommendation") or {}).get(
                "recommended_authority"
            ),
            "audit_verdict": (final_state.get("audit_report") or {}).get("verdict"),
            "audit_score": (final_state.get("audit_report") or {}).get("quality_score"),
            "artifact_paths": [m["vfs_path"] for m in final_state.get("artifact_manifest", [])],
            "stream_events_count": len(events),
        }
