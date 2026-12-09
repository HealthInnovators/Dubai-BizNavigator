"""Typed exception hierarchy for Dubai BizNavigator backend."""

from __future__ import annotations

from typing import Any


class BizNavigatorError(Exception):
    """Base exception for all structured application errors."""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        message: str,
        *,
        error_code: str | None = None,
        status_code: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if status_code is not None:
            self.status_code = status_code
        self.details: dict[str, Any] = details or {}


class ValidationError(BizNavigatorError):
    """Raised when domain invariants or request schemas fail validation."""

    status_code = 422
    error_code = "VALIDATION_ERROR"


class AuthenticationError(BizNavigatorError):
    """Raised on missing, expired, or invalid authentication credentials."""

    status_code = 401
    error_code = "AUTHENTICATION_ERROR"


class AuthorizationError(BizNavigatorError):
    """Raised when tenant ownership or RBAC checks fail."""

    status_code = 403
    error_code = "AUTHORIZATION_ERROR"


class NotFoundError(BizNavigatorError):
    """Raised when a requested tenant-scoped resource does not exist."""

    status_code = 404
    error_code = "RESOURCE_NOT_FOUND"


class ConflictError(BizNavigatorError):
    """Raised on conflicting state transitions or HITL pre-condition violations."""

    status_code = 409
    error_code = "STATE_CONFLICT"


class GuardrailBlockedError(BizNavigatorError):
    """Raised when input, tool-call, or output guardrails block execution."""

    status_code = 400
    error_code = "GUARDRAIL_POLICY_VIOLATION"


class ExternalServiceError(BizNavigatorError):
    """Raised when an external service (search, bank, LLM, S3) fails."""

    status_code = 502
    error_code = "EXTERNAL_SERVICE_ERROR"
