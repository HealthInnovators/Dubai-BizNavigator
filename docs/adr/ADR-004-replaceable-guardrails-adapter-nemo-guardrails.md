# Architecture Decision Record 004: Replaceable Guardrails Adapter Architecture with NVIDIA NeMo Guardrails & Pydantic v2

- **Status:** Proposed
- **Date:** 2026-12-08
- **Decision Makers:** Principal Software Architect, Security Lead, AI Engineer
- **Related Documents:** Master Project Instructions (§2, §4, §5), SRD (§7.3), `reference_repos/Guardrails-develop/`

---

## 1. Context & Identified Gap

1. **Missing Guardrails Layer:**
   - **Master Project Instructions (§2 & §4)** mandate **NVIDIA NeMo Guardrails** as the initial guardrails implementation alongside **Pydantic v2** deterministic validation, kept replaceable behind an adapter interface.
   - Currently, `backend/` has Pydantic v2 models and regex PII masking in `langfuse_adapter.py`, but has **zero** NeMo Guardrails integration, prompt-injection defense, tool-call policy rails, or output fact/citation rails.
2. **Upstream NeMo Guardrails API Evolution:**
   - Inspection of `reference_repos/Guardrails-develop/README.md` reveals that `nemoguardrails` v0.25.0+ deprecates `LLMRails` in favor of the `Guardrails` class, supports Python 3.11–3.13, and provides modular input rails, output rails, tool-calling rails, PII detection rails, and jailbreak/prompt-injection checks.

## 2. Impact

- Without programmable input/tool/output rails, user prompts containing prompt-injection payloads or requests for unauthorized legal/tax representation could reach subagents.
- Coupling agent orchestration directly to `nemoguardrails` internals would make future swaps (e.g., proprietary UAE sovereign policy engines) expensive.

## 3. Decision

1. **Define Domain `GuardrailsPort` (`backend/app/domain/ports.py`):**
   - Pure Python abstract interface exposing:
     - `validate_input(text, context) -> GuardrailResult` (prompt-injection, jailbreak, PII detection, scope check)
     - `validate_tool_call(agent_name, tool_name, arguments, context) -> GuardrailResult` (allowlist enforcement, domain restrictions, HITL check)
     - `validate_output(agent_name, content, citations, context) -> GuardrailResult` (disclaimer verification, no ungrounded legal/tax claims, zero leaked PII, official URL citation verification)
2. **Implement `NemoGuardrailsAdapter` (`backend/app/infrastructure/guardrails/nemo_adapter.py`):**
   - Uses NVIDIA NeMo Guardrails Colang / YAML rail definitions in `backend/config/guardrails/` (`config.yml`, `rails.co`, `prompts.yml`), built on the modern `Guardrails` / compatible async API rather than deprecated patterns.
   - Paired with deterministic fast-path validators (Pydantic v2 schema validation, regex PII scanner, domain allowlist verification) so deterministic safety invariants never rely solely on probabilistic LLM rails.
3. **Fail-Closed Policy:**
   - Critical violations (prompt injection, unauthorized external write tool call without HITL gate, unredacted PII leak, missing legal disclaimer) block execution (`allowed=False`) and emit an audited security event.

## 4. Consequences

- **Positive:** Satisfies Master Project Instructions (§2, §4, §5), protects against prompt injection and unauthorized tool execution, and keeps NeMo Guardrails swappable via Clean Architecture DI.
- **Negative:** Adds Colang/rail latency on input/output boundaries (mitigated via fast deterministic pre-checks and async execution).
