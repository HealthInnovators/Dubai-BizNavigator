# Configuration Consistency Report

## 1. Lockfiles & Manifests

| Component | Manifest | Lockfile | Status |
|---|---|---|---|
| Backend | `apps/backend/pyproject.toml` (`requires-python = ">=3.12,<3.14"`) | `apps/backend/uv.lock` | ✅ Present |
| Frontend | `apps/frontend/package.json` (Next.js `^15.3.3`, React `^19.0.0`) | `apps/frontend/package-lock.json` | ✅ Present |
| Marketing | `apps/marketing/package.json` (Next.js `^15.3.3`, React `^19.0.0`) | `apps/marketing/package-lock.json` | ✅ Present |
| Env Templates | `.env.example`, `apps/marketing/.env.example` | — | ✅ Present |

## 2. Identified Configuration Inconsistencies & Observations

1. **Docker Compose `backend` Dockerfile path**: `docker-compose.yml` line 110 references `dockerfile: ../../infrastructure/docker/backend.Dockerfile` relative to `context: ./apps/backend`. This is valid for BuildKit, but requires Docker Compose v2+.
2. **Default Secrets in `config.py`**: `apps/backend/app/core/config.py` defines `JWT_SECRET_KEY = SecretStr("<REDACTED_JWT_SECRET>")` and `DATABASE_URL` with `<REDACTED_DATABASE_CREDENTIAL>`. Production deployments must override these via environment variables.
3. **Makefile vs Marketing**: `Makefile` defines targets for `backend`, `frontend`, `worker`, `lint`, `typecheck`, `test`, `docker-up`, `docker-down`, but does not include `marketing` targets (`apps/marketing/`).
4. **Python Version**: `pyproject.toml` specifies `>=3.12,<3.14`. Local machine has `Python 3.13.1` (within range), while CI uses `3.12` via `uv python install 3.12`.
