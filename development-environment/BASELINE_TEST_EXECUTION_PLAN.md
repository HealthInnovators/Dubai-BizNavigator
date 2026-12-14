# Baseline Test Execution Plan (Sequential for 8 GB RAM)

Execute these commands **one at a time** after dependency installation:

### 1. Backend Quality & Offline Tests
```powershell
uv run --directory apps/backend python -m compileall -q app tests
uv run --directory apps/backend ruff check app tests evals scripts
uv run --directory apps/backend ruff format --check app tests evals scripts
uv run --directory apps/backend mypy app
uv run --directory apps/backend pytest tests/unit -v
uv run --directory apps/backend python evals/run_langfuse_evals.py --dry-run
```

### 2. Frontend Quality, Tests & Build
```powershell
npm --prefix apps/frontend run lint
npm --prefix apps/frontend run typecheck
npm --prefix apps/frontend test
npm --prefix apps/frontend run build
```

### 3. Marketing Quality, Tests & Build
```powershell
npm --prefix apps/marketing run lint
npm --prefix apps/marketing run typecheck
npm --prefix apps/marketing test
npm --prefix apps/marketing run build
```
