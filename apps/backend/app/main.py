"""Dubai BizNavigator FastAPI application entrypoint."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.deps import AppContainer, build_container, get_container
from app.api.v1.router import api_v1_router
from app.core.auth_rate_limit import AuthRateLimiter
from app.core.config import Environment, Settings, get_settings
from app.core.exceptions import BizNavigatorError
from app.core.logging import configure_logging, get_logger
from app.observability.middleware import observability_request_middleware
from app.observability.redaction import mask_telemetry_payload
from app.schemas.common import ErrorDetail, ErrorEnvelope, HealthResponse

logger = get_logger("biznavigator.main")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Initialize DB, PostgreSQL LangGraph checkpointer, and drain gracefully on exit."""
    settings: Settings = app.state.settings
    container: AppContainer = build_container(settings)
    app.state.container = container

    try:
        ready = False
        if await container.database.ping():
            try:
                saver = await container.checkpointer_manager.startup()
                container.execution_engine.set_checkpointer(saver)
                ready = True
                logger.info("postgres_checkpointer_ready")
            except Exception as exc:
                logger.warning("postgres_checkpointer_init_failed", error=type(exc).__name__)
        if not ready and settings.ENVIRONMENT in {Environment.STAGING, Environment.PRODUCTION}:
            raise RuntimeError("Durable workflow checkpoints are required for deployment startup.")
        if not ready:
            logger.warning("workflow_checkpointer_degraded", environment=settings.ENVIRONMENT.value)
        logger.info(
            "application_startup",
            environment=settings.ENVIRONMENT.value,
            version=settings.APP_VERSION,
            langsmith_tracing=settings.LANGSMITH_TRACING,
            langsmith_otel=settings.LANGSMITH_OTEL_ENABLED,
        )
        yield
    finally:
        logger.info("application_shutdown_initiated")
        try:
            await container.execution_engine.shutdown()
        finally:
            try:
                await container.checkpointer_manager.shutdown()
            finally:
                try:
                    limiter = getattr(container, "auth_rate_limiter", None)
                    if isinstance(limiter, AuthRateLimiter):
                        await limiter.close()
                finally:
                    await container.database.dispose()
        logger.info("application_shutdown_complete")


def create_app(app_settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = app_settings or get_settings()
    configure_logging(log_level=settings.LOG_LEVEL, json_logs=settings.LOG_JSON)

    application = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.APP_VERSION,
        description="Dubai BizNavigator Modular Monolith REST & SSE API",
        lifespan=lifespan,
    )
    application.state.settings = settings

    if settings.BACKEND_CORS_ORIGINS:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=settings.BACKEND_CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=[
                "Accept",
                "Authorization",
                "Content-Type",
                "Last-Event-ID",
                "X-Trace-ID",
            ],
            expose_headers=["Content-Disposition", "X-Workflow-Status"],
        )

    application.middleware("http")(observability_request_middleware)

    @application.exception_handler(RequestValidationError)
    async def handle_request_validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "REQUEST_VALIDATION", "message": "Invalid request fields."}},
        )

    @application.exception_handler(BizNavigatorError)
    async def handle_domain_error(request: Request, exc: BizNavigatorError) -> JSONResponse:
        trace_id = getattr(request.state, "trace_id", None)
        envelope = ErrorEnvelope(
            error=ErrorDetail(
                code=exc.error_code,
                message=str(mask_telemetry_payload(exc.message)),
                trace_id=trace_id,
                details=mask_telemetry_payload(exc.details),
            )
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=envelope.model_dump(mode="json"),
        )

    @application.get("/health", response_model=HealthResponse, tags=["System Health"])
    async def top_level_health(request: Request) -> HealthResponse:
        container = get_container(request)
        return HealthResponse(
            status="ok",
            app=container.settings.PROJECT_NAME,
            version=container.settings.APP_VERSION,
            environment=container.settings.ENVIRONMENT.value,
        )

    application.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)
    return application


app = create_app()
