#!/usr/bin/env bash
set -euo pipefail

echo "Bootstrapping Dubai BizNavigator development environment..."
uv sync --directory apps/backend --python 3.12
(cd apps/frontend && npm install)
echo "Foundation setup complete."
