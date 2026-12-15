# Step 11 — Consolidated Backend Baseline Failure Analysis

## 1. Static Checks (All Passed)
- **Syntax (`compileall`)**: 0 errors across `app/`, `tests/`, `evals/`, `scripts/`.
- **Ruff Lint & Format**: 0 violations (`197 files already formatted`).
- **Mypy Strict (`mypy app`)**: 0 errors across 152 source files.
- **Dependency Consistency (`uv pip check`)**: 182 packages compatible.

## 2. Runtime & Environment Findings
1. **Sandbox `mem0ai` Import Block**: `mem0ai 2.2.1` attempts to create `%USERPROFILE%\.mem0` at import time (`[WinError 5] Access is denied` in sandbox).
2. **Unit Test Timeouts (7 / 13)**: Heavy LangChain/LangGraph/DeepAgents/NeMo imports exceed 45s per file on 8 GB RAM.
3. **Langfuse Dry-Run Exit 1**: `evals/run_langfuse_evals.py --dry-run` exited with code `1`.
4. **Carried-Forward Source Defects**:
   - `apps/backend/app/core/config.py`: Default `JWT_SECRET_KEY` and `DATABASE_URL` dev credentials without production startup guard.
   - `apps/backend/app/main.py`: Broad CORS (`allow_methods=["*"]`, `allow_headers=["*"]`).
   - `apps/backend/app/workflows/engine.py`: Process-local `self._jobs` and `self._tasks` dicts.
   - `apps/backend/app/integrations/email.py`: Logging-only email delivery.
