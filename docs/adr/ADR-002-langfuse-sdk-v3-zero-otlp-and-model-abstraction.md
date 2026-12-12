# Architecture Decision Record 002: Langfuse SDK v3+ Standardization, Zero-OTLP Isolation & Model Provider Abstraction

- **Status:** Accepted
- **Date:** 2026-12-08
- **Decision Makers:** Principal Software Architect, Senior AI Engineer
- **Related Documents:** PRD (§6), SRD (§4.1–§4.4), `backend/app/core/config.py`, `backend/app/infrastructure/observability/langfuse_adapter.py`

---

## 1. Context & Identified Outdated Examples

1. **Outdated Langfuse SDK v2 Snippets in PRD & SRD:**
   - **PRD §6** and **SRD §4.2–§4.4** show code samples using deprecated Langfuse v2 APIs:
     - `from langfuse.decorators import observe, langfuse_context`
     - `from langfuse.client import DataMaskingConfig`
     - `langfuse.start_as_current_observation(user_id=..., session_id=...)`
     - `Langfuse(mask=redact_sensitive_pii)`
   - The installed runtime (`langfuse==5.2.0` / SDK v3+ OTel architecture) uses `get_client`, `observe`, and `propagate_attributes` from top-level `langfuse`, and `langfuse.langchain.CallbackHandler`.
2. **Hardcoded Model Name Discrepancy:**
   - **PRD §6** and **SRD §3.1** specify `model="gpt-4o"`, whereas `backend/app/infrastructure/agents/orchestrator.py` defaults to `"claude-sonnet-4-6"` and `.env.example` configures `ANTHROPIC_API_KEY`.
3. **Python Runtime Version:**
   - **SRD §9.1** shows `python:3.11-slim` + `poetry`, whereas Master Project Instructions (§2) mandate **Python 3.12+** and the Vercel/local setup uses `uv` / `pyproject.toml`. Also, `nemoguardrails` currently supports Python 3.11–3.13.

## 2. Impact

- Importing `langfuse.decorators.langfuse_context` or `langfuse.client.DataMaskingConfig` raises `ImportError` on Langfuse v3+/v5+.
- Hardcoding a single vendor model string prevents failover or UAE-compliant LLM deployment switches.
- Targeting Python 3.14 breaks `nemoguardrails` compatibility (max 3.13 per `reference_repos/Guardrails-develop/README.md`).

## 3. Decision

1. **Standardize on Langfuse SDK v3+ (`langfuse>=3.0.0`):** Use `langfuse.get_client()`, `@observe()`, `propagate_attributes(user_id=..., session_id=..., tags=..., metadata=...)`, and `langfuse.langchain.CallbackHandler`. Keep `LANGSMITH_TRACING="false"` and `LANGSMITH_OTEL_ENABLED="false"` enforced in `Settings` and never install `langsmith[otel]` or `opentelemetry-exporter-otlp-proto-http`.
2. **PII Redaction Middleware:** Apply deterministic regex + structured field redaction (`LangfuseObservabilityAdapter.mask_pii` + Guardrails PII detector) before data enters `propagate_attributes`, LLM prompts, Mem0 storage, or PostgreSQL audit metadata.
3. **Configurable LLM Provider Factory:** Parameterize `LLM_PROVIDER` and `LLM_MODEL` (supporting Anthropic Claude, OpenAI GPT-4o, or Azure/UAE-region OpenAI-compatible endpoints) via `Settings` rather than hardcoding model strings inside `orchestrator.py`.
4. **Target Python 3.12:** Standardize `requires-python = ">=3.12,<3.14"` in Dockerfiles, CI workflows, and `pyproject.toml` so both Master Instructions (Python 3.12+) and `nemoguardrails` (<=3.13) are satisfied.

## 4. Consequences

- **Positive:** Eliminates `ImportError` and `TracerProvider` OTLP conflicts, preserves full UAE VPC residency compatibility, and decouples agent orchestration from a single LLM vendor.
- **Negative:** Requires keeping `PRD`/`SRD` snippet differences explicitly cross-referenced in `IMPLEMENTATION_STATUS.md` and `INTEGRATION_SPECIFICATION.md`.
