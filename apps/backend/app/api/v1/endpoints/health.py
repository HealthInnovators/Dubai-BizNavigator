"""Health and readiness probe endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import AppContainer, get_container
from app.schemas.common import HealthResponse, ReadinessResponse

router = APIRouter(tags=["System Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(
    container: AppContainer = Depends(get_container),
) -> HealthResponse:
    """Liveness check reporting active runtime version and environment."""
    return HealthResponse(
        status="ok",
        app=container.settings.PROJECT_NAME,
        version=container.settings.APP_VERSION,
        environment=container.settings.ENVIRONMENT.value,
    )


@router.get("/ready", response_model=ReadinessResponse)
async def readiness_check(
    container: AppContainer = Depends(get_container),
) -> ReadinessResponse:
    """Readiness probe reporting dependency connectivity status."""
    db_ok = await container.database.ping()
    langfuse_ok = (
        container.observability.auth_check()
        if container.settings.LANGFUSE_ENABLED and container.settings.LANGFUSE_PUBLIC_KEY
        else True
    )
    overall = "ready" if (db_ok and langfuse_ok) else "degraded"
    return ReadinessResponse(
        status=overall,
        environment=container.settings.ENVIRONMENT.value,
        checks={
            "database": db_ok,
            "observability": langfuse_ok,
        },
    )
