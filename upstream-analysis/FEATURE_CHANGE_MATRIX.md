# Feature Change Matrix (`184a9c6` → `18debaf`)

| Feature | Original (`184a9c6`) | Upstream (`18debaf`) | Change Type |
|---|---|---|---|
| **User Authentication (JWT + Argon2)** | Absent | Implemented (`/api/v1/auth`, login/register/verify/reset) | **Added** |
| **RBAC & Organization Management** | Absent | Implemented (`/api/v1/organizations`, invitations, roles) | **Added** |
| **PostgreSQL Persistence & RLS** | In-memory dicts | SQLAlchemy 2.0 + Alembic (9 migrations) + RLS | **Replaced** |
| **Durable LangGraph Checkpointer** | `MemorySaver()` | `AsyncPostgresSaver` (`langgraph-checkpoint-postgres`) | **Upgraded** |
| **Mem0 Long-Term Memory** | Absent | `mem0ai` + governance & retention migration | **Added** |
| **NeMo Guardrails & PII Detector** | Absent | `nemoguardrails` + policy configs + adversarial tests | **Added** |
| **A2UI Declarative Surface Rendering** | `@a2ui/web_core`, `a2ui-core` | Removed; replaced by Next.js 15 React 19 UI | **Removed / Replaced** |
| **5-Subagent Swarm** | `DeepAgentsOrchestrator` | Retained & modularized in `apps/backend/app/agents/` | **Retained / Expanded** |
| **Regulatory Research & RAG** | Tavily search only | `pgvector` embeddings + UAE regulatory engine | **Expanded** |
| **Corporate Banking** | Sandbox adapter + webhook | Full `banking/` module + DB schema + endpoints | **Expanded** |
| **Compliance Engine** | Subagent prompt only | Full `compliance/` module + DB schema + endpoints | **Expanded** |
| **Object Storage (S3 / MinIO)** | Absent | `boto3` + signed URLs + AES256 SSE config | **Added** |
| **Rate Limiting & Replay Guard** | Absent | Redis-backed (`REDIS_URL`, `RATE_LIMIT_REQUESTS_PER_MINUTE`) | **Added** |
| **Marketing Website** | Static Vite + Vanilla JS | Next.js 15 + SEO + `/api/leads` & `/api/contact` | **Replaced** |
| **Langfuse Evals** | 10-case dataset | 56-scenario evaluation suite (`test_langfuse_evaluation_50_plus.py`) | **Expanded** |
| **CI/CD Quality Gates** | 2 jobs | 8-stage gated pipeline with Trivy & RLS tests | **Expanded** |
