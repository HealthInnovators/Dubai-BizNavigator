# Step 16 — security regression results

All commands used the existing CPython 3.12.12 virtual environment through uv run --directory apps/backend --locked --no-sync with offline mode enabled. Operations ran sequentially with a 120-second limit per invocation. Automatic pytest plugin loading was disabled and pytest-asyncio explicitly enabled. The shared fixtures construct settings and define a loop policy. The tests use no live services. FastAPI TestClient issued in-process ASGI requests without entering the database lifespan.

| Final command after the uv prefix | Scope | Exit | Duration including launcher |
|---|---|---:|---:|
| python -m py_compile | config.py, main.py, test_config.py, test_cors.py | 0 | 0.21 s |
| ruff check | same four files | 0 | 0.12 s |
| ruff format --check | same four files | 0 | 0.12 s |
| mypy app/core/config.py app/main.py | 2 affected modules | 0 | 7.19 s |
| mypy app | 152 source files | 0 | 8.86 s |

Initial lint found one import-group spacing issue, exit 1. Formatting was applied to the four authorized files, exit 0. Initial scoped mypy found one nullable port conversion, exit 1. Both findings were corrected before the final results above.

| Verbose pytest file | Collected | Passed | Failed | Skipped | Errors | Timeouts | Exit | Pytest duration | With launcher |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tests/unit/test_config.py | 27 | 27 | 0 | 0 | 0 | 0 | 0 | 0.72 s | 4.61 s |
| tests/unit/test_cors.py | 18 | 18 | 0 | 0 | 0 | 0 | 0 | 6.91 s | 8.72 s |

Both files used python -m pytest -vv -o addopts= -p pytest_asyncio.plugin. The 45 distinct cases include three pre-existing configuration cases. The earlier Step 13 run duplicates the config cases and is excluded from totals. Observed warnings concerned the shared event_loop_policy fixture and a FastAPI OpenTelemetry deprecation.

**Executed compatibility checks.** Settings loaded in all four environments. Valid synthetic keys signed and verified application JWTs for all three supported HMAC algorithms. Invalid inputs failed during settings construction. Both DSNs were validated offline, including a password-file configuration. Middleware exercised real preflight decisions, credentialed origin handling and download-header exposure.

**Static compatibility checks.** Compose and CI specify development and testing. Kubernetes and Helm set the environment and reference external secrets. The checked ingress routes API and frontend under the same host. Separate browser origins require explicit configuration. Frontend JSON, multipart upload and SSE fetch use permitted headers and methods. Development service startup, actual upload and event delivery, database login/migrations, deployed secret injection and full browser journeys were outside the offline runs. Earlier Mem0, test timeouts and Langfuse findings remain open.

**Git review.** Final branch dev, HEAD 614d27a, main 184a9c6. Tracked edits are the root ignore file, environment example, config.py, main.py and test_config.py. New code is test_cors.py. Other activity is confined to the listed progress reports. Baseline reports remain present. Index empty, dependency manifests and locks unchanged, git diff --check clean. No commit, push, deployment or history operation.
