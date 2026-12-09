# Dubai BizNavigator — System Architecture & Requirements Traceability

- **Version:** 2.0 (Foundation Architecture Baseline)
- **Date:** 2026-12-08
- **Authoritative Sources:** BRD v1.0, PRD v1.0, SRD v1.0, Master Project Instructions
- **Architecture Style:** Clean Architecture (Hexagonal / Ports & Adapters) + Multi-Agent StateGraph Runtime

---

## 1. Proposed System Architecture

Dubai BizNavigator is structured across five concentric/layered tiers enforcing strict inward dependency rules, multi-tenant data isolation, programmable AI safety guardrails, durable checkpointed agent workflows, and zero-OTLP-conflict observability via Langfuse.

```mermaid
flowchart TB
    subgraph ClientTier ["1. Presentation & Client Tier (Next.js 15 / React / TypeScript / shadcn/ui)"]
        NextUI["Next.js App Router + Tailwind CSS + shadcn/ui"]
        SSEClient["Fetch ReadableStream SSE Consumer (POST + JWT Bearer)"]
        HITLUI["Dual HITL Gate Views (Gate 1 Jurisdiction / Gate 2 Sign-off)"]
        ArtifactUI["Document & Citation Inspector (react-markdown + DOMPurify)"]
        NextUI --> SSEClient
        NextUI --> HITLUI
        NextUI --> ArtifactUI
    end

    subgraph APITier ["2. API Gateway & Security Edge (FastAPI / Python 3.12+ / Pydantic v2)"]
        AuthMW["OAuth2 / JWT Tenant Auth & RBAC Middleware"]
        RateLimitMW["Redis Token-Bucket Rate Limiter & Idempotency Guard"]
        InputRail["Guardrails Adapter: Input & Prompt-Injection Check"]
        APIRoutes["REST & SSE Endpoints (/v1/auth, /v1/sessions, /v1/workspaces, /v1/webhooks)"]
        AuthMW --> RateLimitMW --> InputRail --> APIRoutes
    end

    subgraph AppTier ["3. Application & Domain Core (Clean Architecture Center)"]
        UseCases["Use Cases: StartSession, ProcessMessage, ApproveHITLGate, MonitorUpdates"]
        DomainCore["Pure Domain: Entities, Value Objects, Exceptions, Port Interfaces"]
        AuditSvc["Immutable Audit Trail Service"]
        UseCases --> DomainCore
        UseCases --> AuditSvc
    end

    subgraph AgentTier ["4. Agentic Execution Tier (DeepAgents + LangGraph)"]
        RootOrch["Root Orchestrator (create_deep_agent on LangGraph)"]
        VFS["Tenant-Scoped Virtual Filesystem (/tenants/{tenant_id}/{session_id}/)"]
        ToolRail["Guardrails Adapter: Tool-Call & Output Validation"]
        Sub1["1. licensing-strategist"]
        Sub2["2. regulatory-researcher"]
        Sub3["3. form-automation-agent"]
        Sub4["4. banking-readiness-agent"]
        Sub5["5. compliance-auditor (Read-Only Critique)"]
        RootOrch --> VFS
        RootOrch --> ToolRail
        RootOrch --> Sub1 & Sub2 & Sub3 & Sub4 & Sub5
    end

    subgraph DataTier ["5. Persistence, Memory, Integrations & Observability"]
        PG[("PostgreSQL 16 + RLS + pgvector<br/>App Tables + AsyncPostgresSaver Checkpointer")]
        Redis[("Redis<br/>Rate Limits, Replay Protection, Cache")]
        S3[("S3-Compatible Object Storage<br/>AES-256 PDFs & MOA Artifacts")]
        Mem0["Mem0 Tenant-Isolated Long-Term Memory"]
        Langfuse["Langfuse SDK v3+ (UAE VPC / Cloud)<br/>CallbackHandler + PII Redactor (LANGSMITH=false)"]
        Tavily["Tavily UAE Whitelisted Search"]
        BankGW["Corporate Banking Gateway (mTLS + OAuth2 + HMAC)"]
    end

    ClientTier -->|TLS 1.3 HTTPS / SSE| APITier
    APITier --> AppTier
    AppTier --> AgentTier
    AppTier --> PG
    AppTier --> Redis
    AppTier --> S3
    AgentTier --> PG
    AgentTier --> Mem0
    Mem0 --> PG
    AgentTier --> Langfuse
    Sub2 --> Tavily
    Sub4 --> BankGW
    BankGW -->|HMAC-SHA256 Webhooks| APITier
```

---

## 2. Clean Architecture Layering & Component Dependency Map

Dependencies MUST point strictly inward toward `app/domain/`. Outer frameworks implement domain-defined `Protocol` / `ABC` ports injected through FastAPI dependency injection (`app/interfaces/container.py`).

```mermaid
flowchart LR
    subgraph Interfaces ["app/interfaces/ (FastAPI, SSE, Middleware)"]
        Routers["api/v1/ (sessions, workspaces, alerts, auth, webhooks)"]
        Presenter["presenters/ (SSE & UI Event Serializer)"]
        Container["container.py (DI Composition Root)"]
    end

    subgraph Application ["app/application/ (Pure Orchestration)"]
        SessionUC["Session & Workflow Use Cases"]
        HITLUC["Dual-Gate HITL Use Cases"]
        RegMon["RegulatoryUpdateMonitor"]
        DTOs["Application DTOs"]
    end

    subgraph Domain ["app/domain/ (Zero External Frameworks)"]
        Entities["Entities (StartupProfile, LicensingRecommendation, RegistrationPayload, BankingReadinessPackage, RegulatoryAlert, AuditEvent, HITLGate)"]
        VOs["Value Objects (Jurisdiction, LicenseCategory, MonetaryRangeAED)"]
        Ports["Ports (WorkspaceRepo, Checkpointer, Guardrails, Memory, Observability, Search, Banking, ObjectStorage, AuditLog)"]
        Exceptions["Domain Exceptions"]
    end

    subgraph Infrastructure ["app/infrastructure/ (Concrete Adapters)"]
        PGAdapter["persistence/ (SQLAlchemy 2 + RLS + Alembic)"]
        LGOrch["agents/ (DeepAgentsOrchestrator + AsyncPostgresSaver)"]
        NemoAdapter["guardrails/ (NemoGuardrailsAdapter + Pydantic)"]
        Mem0Adapter["memory/ (Mem0MemoryAdapter + pgvector)"]
        LFAdapter["observability/ (LangfuseObservabilityAdapter v3+)"]
        BankAdapter["banking/ (CorporateBankingAdapter mTLS/HMAC)"]
        TavilyAdapter["search/ (TavilyRegulatorySearchAdapter)"]
        S3Adapter["storage/ (S3ObjectStorageAdapter)"]
        RedisAdapter["cache/ (RedisRateLimiter & IdempotencyStore)"]
        Worker["workers/ (RegulatoryMonitorWorker)"]
    end

    Interfaces --> Application
    Interfaces --> Domain
    Container --> Infrastructure
    Container --> Application
    Application --> Domain
    Infrastructure -->|Implements| Domain
```

### Strict Dependency Invariants (to be enforced in CI)
1. `app/domain/` imports **only** Python stdlib and `pydantic` (v2). Zero imports from `fastapi`, `sqlalchemy`, `langchain`, `langgraph`, `deepagents`, `langfuse`, `mem0`, `nemoguardrails`, or `httpx`.
2. `app/application/` imports **only** `app/domain/` and Python stdlib/Pydantic. (See **ADR-007**: existing `app.interfaces.a2ui` imports in `use_cases.py` will be removed).
3. `app/infrastructure/` implements `app/domain/ports.py` interfaces; no direct cross-layer leaks to `app/interfaces/`.
4. `frontend-next/` never accesses PostgreSQL, S3, Redis, or secret keys directly—only FastAPI HTTP/SSE endpoints.

---

## 3. Requirements Traceability Matrix (RTM)

| Req ID | Source | Requirement Summary | Target Architectural Component(s) | Verification Method | Current Repo Status |
|---|---|---|---|---|---|
| **BO-1 / FR-1 / BR-1** | BRD §2, §6; PRD §4.1 | Structured founder intake (revenue, local trade, visas, office, capital) & DET Normal/Instant vs. Free Zone (DMCC, DIFC, DIC, IFZA) scored matrix with restrictions | `StartupProfile`, `LicensingRecommendation`, `licensing-strategist`, `POST /v1/sessions/{id}/messages` | Unit + Langfuse 50-case eval (`>=95%` accuracy) | Partial (prompt & entity exist; in-memory & hardcoded fallback) |
| **BO-2 / BR-6** | BRD §2, §6; PRD §7; SRD §7.3 | >=95% recommendation accuracy; <1% hallucination; mandatory official government source URLs & unique Langfuse `trace_id` | `regulatory-researcher`, `TavilyRegulatorySearchAdapter`, `compliance-auditor`, `GuardrailsPort` | Langfuse LLM-as-a-Judge + Citation URL validator | Partial (10 eval cases with deterministic stub; needs 50 cases + NeMo output rail) |
| **FR-2 / BR-2** | PRD §4.2; BRD §6 | Extract structured KYC metadata, shareholding, UBOs, activity codes into validated JSON; pre-fill trade name & MOA inputs | `RegistrationPayload`, `form-automation-agent`, `Pydantic v2` | Unit schema validation + integration tests | Partial (prompt & entity exist; needs deeper DET/FreeZone activity validation) |
| **BR-5 / SRD §3.3** | BRD §5, §7; PRD §4.2; SRD §3.3 | **Two** mandatory HITL gates: Gate 1 (Jurisdiction Lock) & Gate 2 (Pre-Submission Payload + Banking Package Sign-off) with durable LangGraph interrupts | `AsyncPostgresSaver`, `HITLGate` entity/table, `ApproveHITLGateUseCase`, `POST /v1/sessions/{id}/approve` | Integration test simulating restart mid-pause + E2E Playwright | Partial (single gate w/ `MemorySaver` — see **ADR-003**) |
| **BO-3 / BR-4 / FR-4** | BRD §2, §6; PRD §4.4; SRD §6.2 | Corporate banking KYB/KYC workflow (mTLS + OAuth2 + Idempotency-Key + exponential backoff + HMAC-SHA256 webhooks); 12m plan & readiness package | `CorporateBankingAdapter`, `banking-readiness-agent`, `POST /v1/webhooks/banking`, `S3ObjectStorageAdapter` | Mock server tests (retries, idempotency, HMAC) + Sandbox integration | Partial (sandbox + HMAC + backoff exist; needs mTLS/OAuth2 hooks & S3 PDF/doc output) |
| **BO-4 / FR-3 / BR-3** | BRD §2, §6; PRD §4.3 | Corporate Tax (9% / 0% QFZP), VAT (375k / 187.5k), ESR, UBO, AML compliance + scheduled regulatory monitor alerting impacted workspaces | `RegulatoryUpdateMonitor`, `RegulatoryMonitorWorker`, `GET /v1/workspaces/{id}/alerts` | Unit + worker trace flush tests + DB persistence tests | Partial (logic exists against in-memory repo; needs DB persistence & worker scheduling) |
| **NFR-OBS / SRD §4** | PRD §6; SRD §4.1–4.4 | Langfuse tracing replacing LangChain/LangSmith OTLP (`LANGSMITH_TRACING=false`, `LANGSMITH_OTEL_ENABLED=false`), `CallbackHandler`, multi-tenant attributes, PII masking | `LangfuseObservabilityAdapter`, `Settings` | Unit tests verifying env flags, zero OTLP conflict, PII masking, flush | Implemented (v3/v5 compatible; needs UAE VPC config & 50-case eval gate) |
| **NFR-MEM / MI §2,4** | PRD §5; MI §2, §4 | **Mem0** tenant-isolated long-term memory backed by `pgvector` with pre-write PII scrubbing | `MemoryPort`, `Mem0MemoryAdapter`, `pgvector` | Cross-tenant isolation integration test + PII scrub test | **Missing** (tracked for Phase 3) |
| **NFR-GRD / MI §2,4** | MI §2, §4, §5; SRD §7.3 | Replaceable **NVIDIA NeMo Guardrails** adapter + Pydantic v2 for prompt-injection defense, tool-call checks, legal disclaimer, output & citation checks | `GuardrailsPort`, `NemoGuardrailsAdapter`, `config/guardrails/` | Red-team prompt-injection & tool-abuse unit/integration tests | **Missing** (tracked for Phase 3) |
| **NFR-SEC / SRD §7** | BRD §6; PRD §7; SRD §7 | Multi-tenant OAuth2/JWT auth, PostgreSQL RLS, TLS 1.3, AES-256 at rest, Redis rate limits, immutable audit trail | `auth` middleware, SQLAlchemy RLS session, `audit_logs` table, `Redis` | Cross-tenant RLS penetration tests, JWT tests, audit log assertions | **Missing** (tracked for Phase 2) |
| **NFR-STOR / SRD §2,5** | MI §2; SRD §2, §5 | PostgreSQL 16 + SQLAlchemy 2 + Alembic + `pgvector` + S3-compatible object storage + Redis | `SqlAlchemyWorkspaceRepository`, `S3ObjectStorageAdapter`, `alembic/` | Real PostgreSQL + MinIO container integration tests | **Missing** (currently in-memory stub — see **ADR-006**) |
| **NFR-UI / MI §2** | MI §2; SRD §2 | **Next.js, React, TypeScript, Tailwind CSS, shadcn/ui**, `POST` SSE streaming, HITL approval views | `frontend-next/` (replacing Vite prototype) | TypeScript build + Vitest + Playwright E2E | **Gap** (current `frontend/` is Vite + JS + A2UI — see **ADR-001**) |
| **NFR-INFRA / SRD §9** | MI §2; SRD §9 | Docker, Docker Compose (PG, Redis, MinIO, Backend, Next.js), GitHub Actions (`ruff`, `mypy`, `pytest`, 50-case >=95% eval), Kubernetes UAE manifests | `docker-compose.yml`, `.github/workflows/ci.yml`, `deploy/k8s/` | `docker compose build`, CI dry-run, `kubectl`/`helm` lint | Partial (Docker Compose needs Redis/MinIO; CI lacks `mypy` & 50-case gate; K8s missing) |

---

## 4. Identified Technical Risks & Mitigations

| Risk ID | Risk Description | Severity | Likelihood | Mitigation Strategy |
|---|---|---|---|---|
| **TR-01** | **In-Memory Persistence & MemorySaver Illusion:** Current repo looks functional in demos because `PostgresBusinessProfileRepository` and `MemorySaver` run in RAM, silently losing state and bypassing multi-tenant RLS on restart. | Critical | High | Prioritize Phase 2 SQLAlchemy 2 + Alembic + PostgreSQL RLS + `AsyncPostgresSaver` before any feature work; fail startup if `ENVIRONMENT=production` lacks real PostgreSQL. |
| **TR-02** | **Frontend Stack Divergence (Vite JS vs. Next.js/shadcn/ui) & SSE `POST` Constraint:** Existing `frontend/` uses Vite + Vanilla JS + `@a2ui/lit`, while Master Instructions mandate Next.js + React + TS + Tailwind + shadcn/ui, and `EventSource` cannot send `POST` bodies/JWTs. | High | High | Follow **ADR-001**: implement Next.js App Router + TypeScript + shadcn/ui consuming `POST` SSE via `fetch` `ReadableStream`, preserving declarative typed payloads. |
| **TR-03** | **Python 3.14 Host vs. `nemoguardrails` (3.11–3.13) Compatibility:** Master Instructions require Python 3.12+, whereas `reference_repos/Guardrails-develop` documents Python 3.11–3.13 and deprecates `LLMRails` in 0.25.0+. Local Windows host has Python 3.14. | High | Medium | Pin `python:3.12-slim` in Docker/CI (`>=3.12,<3.14`), isolate NeMo Guardrails behind `GuardrailsPort` (**ADR-004**), and verify dependency resolution in Python 3.12 venv/container. |
| **TR-04** | **Cross-Tenant Data Leakage in Vector Memory (Mem0) & Checkpointer:** Shared `pgvector` embeddings or un-prefixed `thread_id`s could leak founder strategies across corporate tenants. | Critical | Medium | Namespace LangGraph threads as `{tenant_id}:{session_id}`, enforce PostgreSQL RLS on all tables including vector/checkpoint metadata, scrub PII before Mem0 ingestion (**ADR-005**). |
| **TR-05** | **Silent Fallback Masking Real Errors:** `orchestrator.py` currently catches exceptions and emits fake successful licensing/banking progress events. | Critical | High | Immediately eliminate fake fallback emissions (**ADR-003**); surface explicit `agent_error` SSE frames and preserve checkpoints for deterministic retry. |
| **TR-06** | **Outdated Langfuse v2 Snippets vs. SDK v3+/v5+:** Copy-pasting PRD/SRD v2 code breaks telemetry; OTLP exporter installation causes `TracerProvider` clashes. | Medium | Medium | Enforce `LangfuseObservabilityAdapter` using `langfuse.get_client()` + `@observe` + `propagate_attributes` (**ADR-002**) and assert `langsmith` OTLP disabling in tests. |
| **TR-07** | **Live Portal & Banking API Restrictions During Testing:** UAE government portals (DET, Invest in Dubai) and corporate banks restrict unapproved production write access. | Medium | High | Keep real Tavily domain-whitelisted search (`include_domains`), enforce strict explicit disclaimers & HITL gates, and implement faithful sandboxed banking partner gateways clearly flagged `sandbox_mode=True` (never claiming live bank execution when sandboxed). |
| **TR-08** | **Evaluation Accuracy & Latency SLA Compliance:** Achieving `>=95%` accuracy on 50 cases with `<=30s` initial response and `<=90s` full generation while executing guardrails + multi-agent tool calls. | High | Medium | Stream subagent events concurrently, cache static regulatory lookups in Redis/pgvector, use fast deterministic pre-checks before LLM rails, and enforce the 50-case Langfuse CI gate. |
