# Dubai BizNavigator — Deployment & Infrastructure Guide

- **Version:** 2.0
- **Date:** 2026-12-08
- **Targets:** Docker Compose (Local/Staging), Kubernetes (`me-central-1` / UAE Sovereign VPC), GitHub Actions CI/CD

---

## 1. Local & Staging Topology (Docker Compose)

Full local stack (`docker-compose.yml`) includes:
1. `postgres` (`pgvector/pgvector:pg16`): Primary relational DB, RLS policies, `pgvector` indexes, LangGraph `AsyncPostgresSaver` tables.
2. `redis` (`redis:7-alpine`): API rate limiting, banking webhook replay guard, Tavily search cache.
3. `minio` (`minio/minio`): Local S3-compatible object storage for generated PDFs and Markdown artifacts.
4. `backend` (`python:3.12-slim` multi-stage build): FastAPI + Uvicorn ASGI workers, Alembic auto-migration entrypoint.
5. `monitor-worker`: Scheduled regulatory monitor worker (`RegulatoryMonitorWorker`).
6. `frontend` (`node:20-alpine` multi-stage Next.js standalone build): Next.js + Tailwind + shadcn/ui application.
7. Optional `langfuse` self-hosted profile for offline UAE VPC simulation.

---

## 2. Production Kubernetes Architecture (UAE Region Data Residency)

Per PRD §9 (Phase 3), SRD §7.1, and SRD §9.1:
- **Cluster Region:** UAE Central (`me-central-1` or sovereign Dubai VPC).
- **Ingress & TLS:** NGINX / Envoy Ingress enforcing **TLS 1.3** (`ssl-protocols: TLSv1.3`), HSTS, CORS allowlists, and SSE buffer disabling (`proxy_buffering off` / `X-Accel-Buffering: no`).
- **Workloads (`deploy/k8s/`):**
  - `Deployment/dbn-backend`: Multi-AZ pods (min 2 replicas, HPA scaling on CPU/SSE concurrency), readiness probe `GET /ready`, liveness probe `GET /health`.
  - `Deployment/dbn-frontend`: Multi-AZ Next.js standalone pods.
  - `CronJob/dbn-regulatory-monitor`: Executes `RegulatoryMonitorWorker.run_once()` every 6 hours, calling `langfuse.flush()` prior to container exit.
- **Managed Services / Data Residency:**
  - Managed PostgreSQL 16 + `pgvector` with AES-256 KMS encryption and hourly snapshots (`RPO <= 1h`).
  - S3 bucket in `me-central-1` with SSE-KMS and multi-region UAE replication.
  - Self-hosted Langfuse VPC deployment (`https://langfuse.internal.uae.vpc`) so founder/company metadata never leaves UAE jurisdiction.
- **Secrets Management:** External Secrets Operator synced with KMS / Vault (`DATABASE_URL`, `JWT_SECRET_KEY`, `ANTHROPIC_API_KEY` / `OPENAI_API_KEY`, `TAVILY_API_KEY`, `LANGFUSE_*`, `BANKING_*`, `S3_*`). Zero secrets committed to Git.

---

## 3. Environment Configuration Matrix

| Variable | Local Development | Staging / Championship Demo | Production (UAE VPC) |
|---|---|---|---|
| `ENVIRONMENT` | `development` | `staging` | `production` |
| `PYTHON_VERSION` | `3.12` | `3.12` | `3.12` |
| `LANGSMITH_TRACING` | `false` | `false` | `false` |
| `LANGSMITH_OTEL_ENABLED` | `false` | `false` | `false` |
| `LANGFUSE_BASE_URL` | `https://cloud.langfuse.com` | `https://cloud.langfuse.com` | `https://langfuse.internal.uae.vpc` |
| `DATABASE_URL` | `postgresql+psycopg://...@localhost:5432/dbn` | `postgresql+psycopg://...@stage-pg/dbn` | `postgresql+psycopg://...@prod-pg/dbn?sslmode=require` |
| `REDIS_URL` | `redis://localhost:6379/0` | `redis://stage-redis:6379/0` | `rediss://prod-redis:6379/0` |
| `S3_ENDPOINT_URL` | `http://localhost:9000` | AWS S3 `me-central-1` | AWS S3 `me-central-1` |
| `BANKING_SANDBOX_MODE` | `true` | `true` | `false` (only with verified partner mTLS certs) |

---

## 4. CI/CD Quality Gates (GitHub Actions)

Per SRD §9.3, `.github/workflows/ci.yml` enforces these blocking gates on every PR and push to `main`:
1. **Static Analysis & Type Checking:** `ruff check backend/` AND `mypy backend/app/`.
2. **Architectural Boundary Check:** Verify `app/domain/` and `app/application/` obey Clean Architecture inward dependencies.
3. **Backend Unit & Integration Tests:** `pytest backend/tests/` with live PostgreSQL 16 (`pgvector`), Redis, and MinIO service containers (testing real SQL, RLS policies, and `AsyncPostgresSaver` HITL restarts).
4. **Langfuse Evaluation Quality Gate:** Execute benchmark evaluation dataset (`50` scenarios target per SRD §9.3) asserting `>= 95.0%` jurisdiction/citation accuracy and `0` PII leaks.
5. **Frontend Verification:** `npm run lint`, `npm run typecheck`, `npm run test`, and `npm run build` in Next.js frontend.
- **Container Validation, Security Scanning & Production Deploy:** Build all 4 Docker images (`backend`, `frontend`, `agent-worker`, `monitor-worker`), run Trivy container vulnerability scan, validate `docker-compose.yml`, lint Helm chart (`infrastructure/helm/dubai-biznavigator/`), and apply Kubernetes manifests (`infrastructure/kubernetes/`).
- **Companion Operational Guides:**
  - [UAE Data Residency & Third-Party Processors](./UAE_DATA_RESIDENCY_AND_PROCESSORS.md)
  - [Disaster Recovery, Security & Deployment Runbooks](./DISASTER_RECOVERY_AND_RUNBOOKS.md)
