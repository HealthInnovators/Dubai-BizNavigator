.PHONY: bootstrap backend frontend worker lint format typecheck test docker-up docker-down lock

bootstrap:
	uv sync --directory apps/backend --python 3.12
	cd apps/frontend && npm install

lock:
	uv lock --directory apps/backend --python 3.12

backend:
	uv run --directory apps/backend uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

worker:
	uv run --directory apps/backend python -m app.workers.runner

frontend:
	cd apps/frontend && npm run dev

lint:
	uv run --directory apps/backend ruff check app tests
	uv run --directory apps/backend ruff format --check app tests
	cd apps/frontend && npm run lint
	cd apps/frontend && npm run format:check

format:
	uv run --directory apps/backend ruff format app tests
	cd apps/frontend && npm run format

typecheck:
	uv run --directory apps/backend mypy app
	cd apps/frontend && npm run typecheck

test:
	uv run --directory apps/backend pytest

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down
