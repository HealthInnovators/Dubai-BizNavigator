# Installation Commands (Pending User Approval)

## Plan A — Offline Backend Development (Recommended Baseline)
- **Software**: `uv 0.9.18` (installed), Python `3.12` (managed by `uv`)
- **Est. Resources**: ~1.5 GB disk, < 1 GB RAM
- **Commands**:
```powershell
uv python install 3.12
uv sync --directory apps/backend --locked --python 3.12
```
- **Rollback**: Delete `apps/backend/.venv`.

## Plan B — Frontend Development
- **Software**: Node.js `v25.2.1`, npm `11.21.1` (installed)
- **Est. Resources**: ~500 MB disk, ~1.5 GB RAM during `next build`
- **Commands**:
```powershell
npm --prefix apps/frontend ci
```
- **Rollback**: Delete `apps/frontend/node_modules`.

## Plan C — Marketing Website Development
- **Software**: Node.js `v25.2.1`, npm `11.21.1` (installed)
- **Est. Resources**: ~500 MB disk, ~1.5 GB RAM during `next build`
- **Commands**:
```powershell
npm --prefix apps/marketing ci
```
- **Rollback**: Delete `apps/marketing/node_modules`.

## Plan D — Database Integration Testing (Blocked Locally)
- **Requires**: Docker Desktop + WSL2 (or native PostgreSQL 16 + `pgvector` + Redis 7).
- **Commands** (once Docker is available):
```powershell
docker compose up -d postgres redis minio
uv run --directory apps/backend python ../../scripts/init_db.py
uv run --directory apps/backend alembic upgrade head
```

## Plan E — Full-Stack Development
- Combines Plans A + B + C + D (`docker compose up --build -d`). **Not recommended on 8 GB RAM** alongside IDE + browser.
