# Breaking Changes and Migration Guide (`184a9c6` → `18debaf`)

## 1. Breaking Changes

1. **Directory Structure**: `backend/`, `frontend/`, and `marketing-site/` are **deleted**. All code now lives under `apps/backend/`, `apps/frontend/`, and `apps/marketing/`.
2. **API Routes**: Legacy `/v1/*` routes are removed. All endpoints are now under `/api/v1/*` and require JWT authentication (except `/health` and `/api/v1/auth/*`).
3. **Frontend Stack**: Vanilla JS + Vite + `@a2ui/*` is completely replaced by Next.js 15 + React 19 + TypeScript.
4. **Python Version**: `requires-python` bumped from `>=3.11` to `>=3.12,<3.14`.
5. **Package Manager**: Backend uses `uv` (`uv sync --locked`) instead of `pip install -e .`.

## 2. Database Migration Requirements

- **PostgreSQL 16 with `pgvector`** is now required (`pgvector/pgvector:pg16`).
- **Initialization**: Run `python scripts/init_db.py` to create the `dbn_app` non-superuser role (for RLS enforcement) and database.
- **Alembic**: Run `alembic upgrade head` inside `apps/backend/` to apply all **9 migrations** (`f78691db4e0b` through `ef9424246c0e`).

## 3. Configuration & Infrastructure Requirements

- **New Services**: Redis (`REDIS_URL`) and S3/MinIO (`S3_ENDPOINT_URL`, `S3_BUCKET_NAME`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`).
- **New Secrets**: `JWT_SECRET_KEY` (must be overridden from default), `OPENAI_API_KEY` (for `langchain-openai` / `pgvector` embeddings).
- **Startup Commands**:
  - Backend: `uv run --directory apps/backend uvicorn app.main:app --host 0.0.0.0 --port 8000`
  - Frontend: `npm run dev` in `apps/frontend/` (port `3000`, previously `5173`)
  - Marketing: `npm run dev` in `apps/marketing/` (port `3001`)
