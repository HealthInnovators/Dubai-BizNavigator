# Step 05 — Dependency & Import Verification

- **Python**: `3.12.12` (`apps/backend/.venv/Scripts/python.exe`)
- **Result**: **29 / 30** packages imported cleanly; **1** blocked by sandbox filesystem restriction (`mem0ai 2.2.1` attempted to create `%USERPROFILE%\.mem0` at import time → `[WinError 5] Access is denied`).

| Package | Version | Import Status |
|---|---|---|
| `fastapi` | `0.144.0` | ✅ OK |
| `uvicorn` | `0.56.0` | ✅ OK |
| `pydantic` | `2.14.4` | ✅ OK |
| `sqlalchemy` | `2.1.10` | ✅ OK |
| `alembic` | `1.20.1` | ✅ OK |
| `psycopg` | `3.3.10` | ✅ OK |
| `pgvector` | `0.5.1` | ✅ OK |
| `redis` | `8.2.0` | ✅ OK |
| `boto3` | `1.44.20` | ✅ OK |
| `httpx` | `0.29.0` | ✅ OK |
| `deepagents` | `0.7.46` | ✅ OK |
| `langchain` | `1.5.2` | ✅ OK |
| `langgraph` | `1.2.25` | ✅ OK |
| `langgraph-checkpoint-postgres` | `3.2.1` | ✅ OK |
| `langchain-openai` | `1.8.8` | ✅ OK |
| `langchain-anthropic` | `1.9.0` | ✅ OK |
| `langfuse` | `5.3.0` | ✅ OK |
| `mem0ai` | `2.2.1` | ⚠️ Blocked in sandbox (`[WinError 5] Access is denied: %USERPROFILE%\.mem0`) |
| `nemoguardrails` | `0.25.0` | ✅ OK |
| `tavily-python` | `0.8.5` | ✅ OK |
| `pyjwt` | `2.15.1` | ✅ OK |
| `pwdlib` | `0.4.2` | ✅ OK |
| `structlog` | `25.5.0` | ✅ OK |
| `pypdf` | `7.3.1` | ✅ OK |
| `python-docx` | `1.2.0` | ✅ OK |
| `pytest` | `9.2.0` | ✅ OK |
| `pytest-asyncio` | `1.5.0` | ✅ OK |
| `pytest-cov` | `7.1.0` | ✅ OK |
| `ruff` | `0.17.6` | ✅ OK |
| `mypy` | `1.20.2` | ✅ OK |
