# Dubai BizNavigator

> **Production-Oriented Multi-Agent AI Platform for Dubai Corporate Setup, Regulatory Compliance & Corporate Banking Readiness**

Dubai BizNavigator is built as a modular monolith evolving cleanly across independent development phases, grounded in the **Business Requirements Document (BRD)**, **Product Requirements Document (PRD)**, and **System Requirements Document (SRD)** located in [docs/](docs/).

> **Advisory Disclaimer:** Dubai BizNavigator is an intelligent business setup and compliance preparation copilot. It does **not** provide licensed legal or tax representation, submit legal/bank applications without explicit human authorization, or execute government fee payments.

---

## High-Level System Architecture

```mermaid
flowchart TB
    Frontend["apps/frontend (Next.js / React / TypeScript / shadcn/ui)"]
    API["apps/backend/app/api (FastAPI REST v1 + POST SSE)"]
    Services["apps/backend/app/services (Execution Coordinator)"]
    Engine["apps/backend/app/workflows (Decoupled Async Engine + LangGraph)"]
    Modules["agents | tools | guardrails (NeMo) | memory (Mem0) | observability (Langfuse)"]
    Data[("PostgreSQL 16 + pgvector + RLS | Redis | S3 / MinIO")]

    Frontend -->|"TLS / Fetch ReadableStream SSE"| API
    API --> Services
    Services --> Engine
    Engine --> Modules
    Modules --> Data
    Services --> Data
```

### Repository Structure

```text
dubai-biznavigator/
├── apps/
│   ├── frontend/                 # Next.js (App Router) + React + TypeScript + Tailwind + shadcn/ui
│   └── backend/                  # Python 3.12+ FastAPI Modular Monolith (uv + pyproject.toml + uv.lock)
│       ├── app/
│       │   ├── api/              # Versioned REST (/api/v1) & SSE streaming routes
│       │   ├── core/             # Centralized Pydantic Settings, structured logging, JWT/Argon2, errors
│       │   ├── database/         # Async SQLAlchemy 2 engine & PostgreSQL RLS session hooks
│       │   ├── models/           # ORM models
│       │   ├── schemas/          # Pydantic v2 API/SSE contracts
│       │   ├── repositories/     # Tenant-scoped repository protocols
│       │   ├── services/         # Application orchestration services
│       │   ├── agents/           # Root + 5 specialist agent contracts & registry
│       │   ├── workflows/        # Decoupled async execution engine & SSE event bus
│       │   ├── tools/            # Tool allowlist & permission policies
│       │   ├── memory/           # Tenant-isolated Mem0 port interface
│       │   ├── guardrails/       # Replaceable Guardrails port (NeMo Guardrails)
│       │   ├── observability/    # Langfuse SDK v5+ client (LANGSMITH_TRACING=false)
│       │   ├── integrations/     # Resilient httpx base transport
│       │   └── workers/          # Standalone async background worker runner
│       └── tests/                # Unit & integration tests (pytest + pytest-asyncio)
├── infrastructure/
│   ├── docker/                   # Multi-stage Python 3.12 (uv) & Next.js Dockerfiles
│   ├── database/                 # PostgreSQL pgvector initialization scripts
│   ├── kubernetes/               # UAE-region Kubernetes manifests
│   └── monitoring/               # Langfuse & observability operational notes
├── docs/
│   ├── architecture/             # System architecture, DB ERD, agent design, testing, roadmap
│   ├── adr/                      # Architecture Decision Records (ADR-001 .. ADR-008)
│   ├── api/                      # API specification & integration contracts
│   ├── security/                 # Security, RLS, NeMo Guardrails & PII redaction design
│   └── deployment/               # Deployment & CI/CD runbooks
├── scripts/                      # Bootstrap automation scripts
├── .github/workflows/ci.yml      # GitHub Actions CI gates
├── docker-compose.yml            # PostgreSQL (pgvector), Redis, MinIO, Backend, Worker, Frontend
├── .env.example                  # Complete environment variable template
├── .pre-commit-config.yaml       # Ruff, Mypy, ESLint, TypeScript & security hooks
└── Makefile                      # Common developer workflows
```

---

## Documentation Index

- **Architecture & Roadmap:** [docs/architecture/SYSTEM_ARCHITECTURE.md](docs/architecture/SYSTEM_ARCHITECTURE.md), [docs/architecture/IMPLEMENTATION_STATUS.md](docs/architecture/IMPLEMENTATION_STATUS.md)
- **Database & Agents:** [docs/architecture/DATABASE_DESIGN.md](docs/architecture/DATABASE_DESIGN.md), [docs/architecture/AGENT_DESIGN.md](docs/architecture/AGENT_DESIGN.md)
- **Security & Guardrails:** [docs/security/SECURITY_DESIGN.md](docs/security/SECURITY_DESIGN.md)
- **API & Integrations:** [docs/api/API_SPECIFICATION.md](docs/api/API_SPECIFICATION.md), [docs/api/INTEGRATION_SPECIFICATION.md](docs/api/INTEGRATION_SPECIFICATION.md)
- **ADRs:** [docs/adr/](docs/adr/)

---

## Quickstart (Phase 1 Foundation)

```bash
# 1. Copy environment template
cp .env.example .env

# 2. Backend (Python 3.12 + uv)
uv sync --directory apps/backend --locked --python 3.12
uv run --directory apps/backend uvicorn app.main:app --reload

# 3. Frontend (Next.js + TypeScript)
cd apps/frontend && npm install && npm run dev

# 4. Run Quality Checks
make lint
make typecheck
make test
```
