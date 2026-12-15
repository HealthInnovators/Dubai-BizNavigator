# Step 10 — Langfuse Dry-Run Evaluation Results

- **Script**: `apps/backend/evals/run_langfuse_evals.py --dry-run`
- **Dataset**: `apps/backend/evals/dataset_dubai_setup.json`
- **Exit Code**: `1` (`EVAL_EXIT=1`)
- **Offline Safety**: `dry_run=True` sets `LANGFUSE_ENABLED=False` in `Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=not dry_run)`.
- **Limitation**: Dry-run mode does not validate live LLM accuracy or live Langfuse telemetry.
