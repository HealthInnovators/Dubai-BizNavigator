# Dependency Classification

## 1. Backend (`apps/backend/pyproject.toml`)

| Group | Packages | Local Offline Viability |
|---|---|---|
| **Web / Validation** | `fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `pyjwt[crypto]`, `pwdlib[argon2]`, `structlog` | ✅ Runs offline |
| **Dev / QA** | `ruff`, `mypy`, `pytest`, `pytest-asyncio`, `pytest-cov` | ✅ Runs offline |
| **AI / Orchestration** | `deepagents`, `langgraph`, `langchain`, `langchain-core`, `langchain-anthropic`, `langchain-openai`, `nemoguardrails`, `mem0ai` | ⚠️ Imports offline; live calls require API keys |
| **External Services** | `psycopg[binary,pool]`, `pgvector`, `langgraph-checkpoint-postgres`, `redis`, `boto3`, `tavily-python`, `langfuse` | ❌ Require Postgres/Redis/MinIO or cloud keys |

## 2. Frontend & Marketing (`apps/frontend/`, `apps/marketing/`)

- **Zero external service dependencies** for `lint`, `typecheck`, `test` (`node --test`), and `build` (`next build`).
