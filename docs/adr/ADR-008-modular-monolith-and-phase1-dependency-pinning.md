# Architecture Decision Record 008: Phase 1 Modular Monolith Layout & Verified Dependency Pinning

- **Status:** Accepted
- **Date:** 2026-12-08
- **Decision Makers:** Principal Software Architect, DevOps Lead, AI Engineer
- **Related Files:** `apps/backend/pyproject.toml`, `apps/backend/uv.lock`

---

## 1. Context & Empirical Findings During Dependency Resolution

While selecting compatible pinned versions across DeepAgents, LangGraph, LangChain, Langfuse, Mem0, NVIDIA NeMo Guardrails, and Pydantic v2, inspecting upstream `pyproject.toml` files and testing `uv lock` uncovered three concrete dependency constraints:

1. **Python Version Ceiling (`>=3.12,<3.14`):**
   - `nemoguardrails==0.25.0` specifies `requires-python = ">=3.11,<3.14"` (excluding Python 3.14), while project standards mandate **Python 3.12+**. Therefore `requires-python = ">=3.12,<3.14"` is enforced across `apps/backend/pyproject.toml`, Dockerfiles, and CI.
2. **`mem0ai[vector-stores]` vs. `deepagents` Dependency Collision:**
   - `deepagents==0.7.46` requires `langchain>=1.5.2,<2.0.0` and `langchain-core>=1.8.4,<2.0.0`.
   - Installing the `mem0ai[vector-stores]` extra (`2.2.1`) pulls in `langchain-aws>=0.2.23,<0.3.0`, which hard-pins `langchain-core<0.4.0`, making resolution impossible alongside `deepagents`.
   - Inspecting `reference_repos/mem0-main/mem0/vector_stores/pgvector.py` confirms Mem0's PostgreSQL `pgvector` backend uses `psycopg` (`psycopg_pool`) directly and does **not** require `mem0ai[vector-stores]` or `langchain-aws`.
3. **Langfuse SDK v5+ OTLP Transport:**
   - `langfuse==5.3.0` internally depends on `opentelemetry-exporter-otlp-proto-http` to export spans to Langfuse's `/api/public/otel` endpoint.
   - To avoid global `TracerProvider` contention without breaking `langfuse`, `langsmith[otel]` is excluded and `LANGSMITH_TRACING="false"` + `LANGSMITH_OTEL_ENABLED="false"` are strictly enforced in `Settings`.

## 2. Decision

1. **Adopt `apps/backend/` + `apps/frontend/` Modular Monolith Layout:** Consolidate the repository under `apps/`, `infrastructure/`, `docs/`, `scripts/`, and `.github/workflows/`.
2. **Manage Python Dependencies via `uv` (`pyproject.toml` + `uv.lock`) on Python 3.12:**
   - Depend on `mem0ai>=2.2.1,<3.0.0` directly alongside `psycopg[binary,pool]>=3.2.8,<4.0.0` and `pgvector>=0.3.6,<1.0.0` (never `mem0ai[vector-stores]` or `mem0ai[extras]`).
   - Pin major/minor compatibility windows for `deepagents`, `langgraph`, `langchain`, `langfuse`, `nemoguardrails`, `pydantic`, `fastapi`, `sqlalchemy`, and `redis`, locked deterministically in `apps/backend/uv.lock`.

## 3. Consequences

- **Positive:** Zero dependency conflicts across all 180 resolved Python packages, reproducible builds via `uv sync --locked`, and verified Python 3.12 runtime imports.
- **Negative:** If AWS Bedrock (`langchain-aws`) is needed later alongside `mem0ai`, `langchain-aws>=1.10.0` must be explicitly specified rather than `mem0ai[vector-stores]`.
