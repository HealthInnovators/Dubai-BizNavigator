# Local Configuration Plan

## 1. Environment Variables (Names Only — No Secrets)

| Profile | Required Env Vars |
|---|---|
| **Offline Backend (Plan A)** | `ENVIRONMENT=testing`, `LANGSMITH_TRACING=false`, `LANGSMITH_OTEL_ENABLED=false`, `LANGFUSE_ENABLED=false` |
| **Frontend (Plan B)** | `NEXT_PUBLIC_API_BASE_URL` (defaults to `http://localhost:8000`) |
| **Marketing (Plan C)** | None required for build/test; optional lead/contact webhook vars |
| **DB Integration (Plan D)** | `POSTGRES_ADMIN_URL`, `MIGRATION_DATABASE_URL`, `DATABASE_URL` (`dbn_app` role), `REDIS_URL` |
| **Full-Stack (Plan E)** | All above + `S3_ENDPOINT_URL`, `S3_BUCKET_NAME`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, `JWT_SECRET_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `TAVILY_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` |

> **Note**: Do not modify `.env.example` or commit `.env` files.
