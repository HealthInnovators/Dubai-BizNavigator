"""Scoped process isolation for sequential offline evaluations, never deployment tracing."""

from __future__ import annotations

import os
import socket
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from unittest.mock import patch

from pydantic import SecretStr

from app.core.config import Environment, Settings


class OfflineEvaluationError(RuntimeError):
    """An unexpected external operation was attempted during sample evaluation."""


def isolated_settings(settings: Settings | None) -> Settings:
    overrides = {
        "ENVIRONMENT": Environment.TESTING,
        "LANGFUSE_ENABLED": False,
        "MEM0_ENABLED": False,
        "ANTHROPIC_API_KEY": SecretStr(""),
        "OPENAI_API_KEY": SecretStr(""),
        "TAVILY_API_KEY": SecretStr(""),
        "MEM0_API_KEY": SecretStr(""),
        "LANGFUSE_PUBLIC_KEY": "",
        "LANGFUSE_SECRET_KEY": SecretStr(""),
        "LOG_JSON": False,
    }
    if settings is None:
        return Settings(_env_file=None, **overrides)
    return settings.model_copy(update=overrides)


@contextmanager
def offline_evaluation() -> Iterator[list[str]]:
    """Block outbound IP connections/DNS; preserve the already-running asyncio loop."""
    attempts: list[str] = []
    internal = threading.local()
    original_connect = socket.socket.connect
    original_socketpair = socket.socketpair

    def socketpair(*args: Any, **kwargs: Any) -> Any:
        internal.socketpair = True
        try:
            return original_socketpair(*args, **kwargs)
        finally:
            internal.socketpair = False

    def connect(connection: socket.socket, address: Any) -> None:
        if getattr(internal, "socketpair", False):
            original_connect(connection, address)
            return
        reject()

    def reject(*args: object, **kwargs: object) -> None:
        attempts.append("outbound_operation")
        raise OfflineEvaluationError("External operations are prohibited during offline evaluation")

    with (
        patch.dict(os.environ, {"NEMO_GUARDRAILS_NO_USAGE_STATS": "1"}),
        patch.object(socket, "socketpair", socketpair),
        patch.object(socket.socket, "connect", connect),
        patch.object(socket.socket, "connect_ex", connect),
        patch.object(socket.socket, "sendto", reject),
        patch.object(socket, "create_connection", reject),
        patch.object(socket, "getaddrinfo", reject),
    ):
        yield attempts
