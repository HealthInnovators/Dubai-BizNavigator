# Local Environment Assessment

> **Check Date**: 2026-12-12 (Read-only inspection)

## 1. Tooling & Resource Availability

| Tool / Resource | Status | Version / Details |
|---|---|---|
| **PowerShell** | ✅ Available | `5.1.26100.9818` |
| **Git** | ✅ Available | `2.53.0.windows.2` |
| **Python** | ✅ Available | `3.13.1` (compatible with `>=3.12,<3.14`) |
| **uv** | ✅ Available | `0.9.18` |
| **Node.js** | ✅ Available | `v25.2.1` |
| **npm** | ✅ Available | `11.21.1` |
| **Docker / Compose** | ❌ **Not Installed** | `docker` command not found |
| **WSL** | ❌ **Blocked / Denied** | `Wsl/E_ACCESSDENIED` in current environment |
| **RAM / Disk (CIM)** | ⚠️ **Unverified** | `Get-CimInstance` blocked by sandbox |
| **Application Ports** | ✅ Clear | `3000, 3001, 5432, 6379, 8000, 9000` all free |

## 2. Feasibility & Recommended Environment Profiles

Because **Docker** and **WSL** are unavailable in this environment, the full `docker-compose.yml` stack (PostgreSQL + pgvector, Redis, MinIO, Langfuse) cannot be started locally without installing Docker Desktop or native services.

1. **Full Local Development Environment**: Requires installing Docker Desktop (with WSL2) to run `docker compose up --build -d` (Postgres/pgvector, Redis, MinIO, Backend, Frontend, Workers).
2. **Lightweight Local Development Environment**: Run `apps/backend` via `uv run` and `apps/frontend` via `npm run dev`, pointing `DATABASE_URL` and `REDIS_URL` to external/cloud dev instances (e.g., Neon/Supabase pgvector + Upstash Redis).
3. **Mock-Based Development & Testing Environment**: Run offline unit tests (`pytest tests/unit`, `npm test` in `apps/frontend` and `apps/marketing`), `ruff check`, and `mypy app` directly using `uv` and `npm` without external services.
