# Step 07 — Ruff Analysis

- **Ruff Version**: `0.17.6`
- **Lint Command**: `uv run --directory apps/backend --locked --no-sync ruff check app tests evals scripts`
  - **Result**: `All checks passed!` (Exit code `0`, **0** violations)
- **Format Command**: `uv run --directory apps/backend --locked --no-sync ruff format --check app tests evals scripts`
  - **Result**: `197 files already formatted` (Exit code `0`, **0** formatting violations)
