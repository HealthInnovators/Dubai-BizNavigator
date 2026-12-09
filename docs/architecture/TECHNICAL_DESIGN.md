# Dubai BizNavigator — Technical Design Specification

- **Version:** 2.0
- **Date:** 2026-12-08
- **Backend:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2 (Async), DeepAgents, LangGraph, Mem0, NeMo Guardrails, Langfuse v3+
- **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS, shadcn/ui

---

## 1. Backend Clean Architecture Module Blueprint

```text
backend/
├── alembic/                        # Database schema & RLS policy migrations
├── config/
│   └── guardrails/                 # NVIDIA NeMo Guardrails YAML & Colang policies
├── evals/
│   ├── dataset_dubai_setup.json    # Target: 50 benchmark scenarios across DET & Free Zones
│   └── run_langfuse_evals.py       # Langfuse dataset runner + LLM-as-a-Judge (>=95% gate)
├── app/
│   ├── core/
│   │   ├── config.py               # Centralized Pydantic Settings (LLM, DB, Redis, S3, Langfuse, Guardrails)
│   │   └── logging.py              # Structured JSON logging with trace_id & PII filter
│   ├── domain/                     # ZERO external framework imports (only stdlib + pydantic)
│   │   ├── entities.py             # StartupProfile, LicensingRecommendation, RegistrationPayload, BankingReadinessPackage, RegulatoryAlert, HITLGate, AuditEvent
│   │   ├── value_objects/          # Jurisdiction, LicenseCategory, MonetaryRangeAED
│   │   ├── exceptions.py           # Typed domain hierarchy
│   │   └── ports.py                # Abstract ABC/Protocol interfaces (Repo, Orchestrator, Guardrails, Memory, Observability, Search, Banking, Storage, Audit)
│   ├── application/                # Pure use-case orchestration (depends ONLY on domain/)
│   │   ├── dtos/
│   │   ├── use_cases.py            # StartSession, ProcessMessage, ApproveHITLGate (Gate 1 & Gate 2), GetArtifacts
│   │   └── regulatory_monitor.py   # RegulatoryUpdateMonitor service
│   ├── infrastructure/             # Concrete framework implementations of domain ports
│   │   ├── agents/
│   │   │   ├── orchestrator.py     # DeepAgentsOrchestrator + AsyncPostgresSaver + LLM provider factory
│   │   │   ├── subagents/          # 5 specialist DeepAgents subagents
│   │   │   └── tools/              # Domain-restricted regulatory search & file tools
│   │   ├── banking/                # CorporateBankingAdapter (mTLS, OAuth2, backoff, HMAC, sandbox flag)
│   │   ├── cache/                  # RedisRateLimiter & ReplayProtectionStore
│   │   ├── guardrails/             # NemoGuardrailsAdapter + deterministic Pydantic validators
│   │   ├── memory/                 # Mem0MemoryAdapter (tenant-isolated pgvector)
│   │   ├── observability/          # LangfuseObservabilityAdapter (SDK v3+, PII masking)
│   │   ├── persistence/            # SQLAlchemy 2 models, RLS session dependency, AsyncWorkspaceRepository
│   │   ├── security/               # JWT auth, password hashing, encryption helpers
│   │   ├── storage/                # S3ObjectStorageAdapter (PDF/Markdown export)
│   │   └── workers/                # RegulatoryMonitorWorker
│   └── interfaces/                 # HTTP / SSE / DI adapters
│       ├── api/v1/                 # Auth, Sessions, Workspaces, Alerts, Banking Webhooks, Audit routes
│       ├── middleware/             # Auth context, RLS transaction binding, Rate limiting, Security headers
│       ├── presenters/             # Maps domain progress events into typed SSE UI surface payloads
│       └── container.py            # Composition root wiring all adapters to ports
└── tests/
    ├── unit/
    ├── integration/                # Real PostgreSQL + RLS + AsyncPostgresSaver + MinIO/Redis tests
    └── safety/                     # Guardrails, prompt injection, PII leak & cross-tenant isolation tests
```

---

## 2. Frontend Next.js Architecture (`frontend-next/`)

Built strictly per Master Project Instructions (§2) and **ADR-001**:

```text
frontend-next/
├── src/
│   ├── app/
│   │   ├── layout.tsx              # Root layout, dark/executive theme, auth provider
│   │   ├── page.tsx                # Landing / Session Launcher
│   │   ├── login/page.tsx          # OAuth2/JWT Authentication
│   │   └── workspace/[id]/page.tsx # 3-Panel Setup Cockpit (Subagent Tree, Dynamic UI Workspace, Chat)
│   ├── components/
│   │   ├── ui/                     # shadcn/ui primitives (Card, Table, Badge, Button, Dialog, Alert, Tabs)
│   │   ├── swarm/                  # SubagentExecutionTree & live LangGraph timeline
│   │   ├── workspace/
│   │   │   ├── IntakeForm.tsx      # React Hook Form + Zod validated StartupProfile intake
│   │   │   ├── LicensingMatrix.tsx # Mainland DET vs Free Zone comparison DataTable + verified citations
│   │   │   ├── HitlGateModal.tsx   # Gate 1 (Jurisdiction Lock) & Gate 2 (Submission Sign-off) controls
│   │   │   ├── DocumentViewer.tsx  # Sanitized Markdown + PDF download links + compliance checklist
│   │   │   └── RegulatoryBanner.tsx# Proactive RegulatoryAlert notifications
│   │   └── layout/                 # Advisory legal/tax disclaimer banner (always visible)
│   ├── lib/
│   │   ├── sseClient.ts            # fetch() + ReadableStream POST SSE consumer with JWT & AbortController
│   │   ├── apiClient.ts            # Typed REST wrapper for /v1/sessions, /approve, /artifacts, /alerts
│   │   └── schemas.ts              # Zod schemas mirroring backend Pydantic v2 contracts
│   └── types/
└── tests/                          # Vitest unit tests + Playwright E2E journey tests
```

---

## 3. Core Engineering Standards
1. **Strict Async I/O:** All database queries, HTTP client calls (`httpx.AsyncClient`), S3 uploads, Redis operations, Mem0 lookups, and LangGraph streams execute asynchronously without blocking the ASGI event loop.
2. **No Unvalidated LLM JSON:** Every structured agent response (`LicensingRecommendation`, `RegistrationPayload`, `BankingReadinessPackage`, `ComplianceAuditReport`) is parsed through Pydantic v2 `model_validate()` inside `GuardrailsPort.validate_output()`.
3. **Structured JSON Logging:** Every log record embeds `timestamp`, `level`, `logger`, `tenant_id`, `workspace_id`, `trace_id`, and `event`, scrubbed by PII filters before emission.
4. **Advisory Disclaimer Enforcement:** Both API responses and Next.js workspace chrome permanently surface the non-legal/non-tax-representation notice required by Section 5.
