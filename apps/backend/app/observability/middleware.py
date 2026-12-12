"""FastAPI request tracing middleware exporting redacted spans & X-Trace-ID headers."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from app.observability.redaction import mask_telemetry_payload


async def observability_request_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Wrap incoming HTTP requests with allowlisted Langfuse span metadata."""
    container = getattr(request.app.state, "container", None)
    trace_id = request.headers.get("X-Trace-ID") or f"trace_{uuid.uuid4().hex[:16]}"
    request.state.trace_id = trace_id

    if container is None:
        resp = await call_next(request)
        resp.headers["X-Trace-ID"] = trace_id
        return resp

    obs = container.observability
    route_label = f"http.{request.method}.{request.url.path}"
    with obs.observe_component(
        name=route_label,
        as_type="span",
        metadata={
            "trace_id": trace_id,
            "environment": container.settings.ENVIRONMENT.value,
            "application_version": container.settings.APP_VERSION,
        },
    ) as span_ctx:
        try:
            response = await call_next(request)
            span_ctx["status_code"] = response.status_code
            response.headers["X-Trace-ID"] = trace_id
            return response
        except Exception as exc:
            span_ctx["error"] = mask_telemetry_payload(exc)
            raise
