# Recommended Next Steps

1. **Choose Local Execution Profile**:
   - If Docker Desktop can be installed: run `docker compose up --build -d` for the full stack.
   - If Docker is unavailable: use the **Mock-Based / Lightweight** profile (`uv sync --directory apps/backend --locked` + `pytest tests/unit`, `ruff check`, `mypy app`, and `npm test` in `apps/frontend` and `apps/marketing`).
2. **Run Offline Verification Suite** (once approved):
   - Backend: `uv run --directory apps/backend ruff check app tests`, `mypy app`, `pytest tests/unit`
   - Frontend: `npm --prefix apps/frontend run typecheck`, `npm --prefix apps/frontend test`
   - Marketing: `npm --prefix apps/marketing run typecheck`, `npm --prefix apps/marketing test`
3. **Track Remaining Hardening Items**:
   - Tighten CORS `allow_methods` / `allow_headers` in `apps/backend/app/main.py`.
   - Enforce non-default `JWT_SECRET_KEY` and DB credentials in non-development environments.
   - Mark `audit-reports/` as historical baseline for `184a9c6`.
