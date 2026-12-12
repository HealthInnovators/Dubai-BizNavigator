"""Aggregate version 1 FastAPI router."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    banking,
    compliance,
    guardrails,
    health,
    integrations,
    licensing,
    memory,
    observability,
    organizations,
    registration,
    regulatory,
    stream,
    workflows,
    workspaces,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(organizations.router)
api_v1_router.include_router(workspaces.router)
api_v1_router.include_router(memory.router)
api_v1_router.include_router(guardrails.router)
api_v1_router.include_router(observability.router)
api_v1_router.include_router(regulatory.router)
api_v1_router.include_router(licensing.router)
api_v1_router.include_router(registration.router)
api_v1_router.include_router(banking.router)
api_v1_router.include_router(compliance.router)
api_v1_router.include_router(integrations.router)
api_v1_router.include_router(workflows.router)
api_v1_router.include_router(stream.router)
