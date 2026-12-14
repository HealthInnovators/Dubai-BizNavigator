# Environment Setup Summary

## Recommended Smallest Viable Environment

**Plan A (Offline Backend) + Plan B (Frontend) + Plan C (Marketing)**, executed **sequentially**:
- Uses already-installed `uv 0.9.18` and `Node.js v25.2.1` / `npm 11.21.1`.
- Installs Python 3.12 **isolated inside `uv`** without touching global Python (`3.13.1` / `3.9.13`) or `PATH`.
- Requires **zero Docker, zero WSL, zero PostgreSQL/Redis, and zero paid AI API keys**.
- Enables full offline verification: `compileall`, `ruff`, `mypy --strict`, `pytest tests/unit`, `run_langfuse_evals.py --dry-run`, plus `lint`, `typecheck`, `node --test`, and `next build` for both Next.js apps.

## Blocked Until Docker/PostgreSQL Is Available
- `apps/backend/tests/integration/` (RLS, Alembic migrations, `pgvector`, Redis, MinIO).
