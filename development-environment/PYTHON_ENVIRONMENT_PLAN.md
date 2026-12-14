# Python Environment Plan

## 1. Version Strategy

- `apps/backend/pyproject.toml` requires `>=3.12,<3.14` (CI uses **Python 3.12**).
- **Recommended**: Use `uv` to install **Python 3.12** in `uv`'s isolated toolchain (`uv python install 3.12`) and sync `apps/backend/.venv` using `uv.lock` (`uv sync --directory apps/backend --locked --python 3.12`).
- This **does not** modify global Python (`3.13.1` / `3.9.13`) or system `PATH`.

## 2. Windows-Specific Notes

- `apps/backend/tests/conftest.py` already sets `asyncio.WindowsSelectorEventLoopPolicy()` on `win32` for `psycopg3` async pools.
- `nemoguardrails`, `mem0ai`, `deepagents`, and `langgraph` are pure-Python or wheel-distributed; `uv sync --locked` will resolve them into `apps/backend/.venv`.
- **8 GB RAM Constraint**: Run `ruff`, `mypy`, and `pytest` **sequentially** rather than concurrently.
