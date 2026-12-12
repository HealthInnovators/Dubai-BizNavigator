# Architecture Decision Record 007: Clean Architecture Boundary Enforcement & Legacy Module Consolidation

- **Status:** Proposed
- **Date:** 2026-12-08
- **Decision Makers:** Principal Software Architect
- **Related Documents:** Master Project Instructions (§6, §7), `backend/app/`

---

## 1. Context & Identified Violations

Inspection of `backend/app/` uncovered architectural drift and duplicated modules from iterative prototyping:

1. **Dependency Rule Violation:** `backend/app/application/use_cases.py` directly imports from `app.interfaces.a2ui.sse_streamer` and `app.interfaces.a2ui.surface_builder`. Application use cases must NOT depend on outer interface/presentation serializers.
2. **Duplicate / Legacy Parallel Modules:**
   - Config: `app/core/config.py` vs `app/infrastructure/config.py`
   - Search: `app/infrastructure/adapters/tavily_search.py` vs `app/infrastructure/agents/tools/regulatory_search.py`
   - Banking: `app/infrastructure/adapters/banking_api.py` vs `app/infrastructure/banking/corporate_banking_adapter.py`
   - Agents: `app/infrastructure/agents/langgraph_adapter.py` vs `app/infrastructure/agents/orchestrator.py`
   - API / SSE: `app/interfaces/api/v1/endpoints/business.py` + `app/interfaces/sse/sse_handler.py` vs `app/interfaces/api/routes.py` + `app/interfaces/a2ui/sse_streamer.py`

## 2. Impact

- Confuses engineers over which module is canonical, risks bugs being fixed in the wrong adapter, and causes circular import workarounds (`app/interfaces/__init__.py` dynamic `__getattr__`).

## 3. Decision

1. **Enforce Strict Inward Dependencies:** Refactor application use cases to return pure domain entities and domain events (`AgentProgressEvent`, `WorkflowSnapshot`). Move all UI/SSE response formatting strictly into `app/interfaces/` handlers/presenters.
2. **Consolidate Duplicate Modules:** During Phase 1 cleanup, merge or remove legacy v0 duplicates (`langgraph_adapter.py`, `banking_api.py`, `tavily_search.py`, `business.py`, `sse_handler.py`, and legacy `BusinessProfile` aliases once tests migrate) so every capability has exactly one authoritative port and adapter.

## 4. Consequences

- **Positive:** Eliminates circular imports, clarifies onboarding for new engineers, and establishes strict Clean Architecture enforcement (verified via `import-linter` or unit test architectural checks).
- **Negative:** Requires updating existing unit tests that reference legacy `BusinessProfile` helpers during the Phase 1 consolidation step.
