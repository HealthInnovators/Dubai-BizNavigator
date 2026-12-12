"""Sample B2B SaaS Tech Startup Multi-Agent Demonstration Runner.

Usage (from repo root):
    uv run --directory apps/backend python ../../scripts/demo_tech_startup_workflow.py

Uses clearly labeled sample startup data and sample regulatory reference entries
(does not fabricate live regulatory rulings or submit live government applications).
"""

from __future__ import annotations

import asyncio
import json

from app.agents.orchestrator import DubaiBizNavigatorOrchestrator
from app.core.config import Environment, Settings
from app.observability.langfuse_client import LangfuseObservabilityService


async def main() -> None:
    """Run sample tech startup setup workflow and print structured recommendation summary."""
    settings = Settings(ENVIRONMENT=Environment.DEVELOPMENT, LANGFUSE_ENABLED=False, LOG_JSON=False)
    observability = LangfuseObservabilityService(settings=settings)
    orchestrator = DubaiBizNavigatorOrchestrator(
        settings=settings,
        observability=observability,
    )
    summary = await orchestrator.run_tech_startup_demo()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
