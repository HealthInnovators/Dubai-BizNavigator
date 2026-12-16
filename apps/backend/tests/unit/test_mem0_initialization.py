"""Mem0 lazy initialization tests; service boundaries never contact storage/models."""

from __future__ import annotations

import builtins
import importlib.util
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.config import Settings
from app.memory.mem0_service import Mem0MemoryService, _load_mem0_module


def settings(tmp_path: Path, **kwargs: object) -> Settings:
    return Settings(
        _env_file=None,
        ENVIRONMENT="testing",
        MEM0_HISTORY_DB_PATH=str(tmp_path / "history.db"),
        **kwargs,
    )


@pytest.mark.parametrize("mode", ["disabled", "local_fallback"])
async def test_disabled_skips_import(
    mode: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        "app.memory.mem0_service._load_mem0_module",
        lambda settings: pytest.fail("Unexpected Mem0 import"),
    )
    cfg = settings(
        tmp_path,
        MEM0_ENABLED=mode != "disabled",
        MEM0_PROVIDER="local_fallback" if mode == "local_fallback" else "pgvector_oss",
    )
    svc = Mem0MemoryService(settings=cfg, database=MagicMock())
    assert await svc._get_mem0_client() is None
    assert not svc.is_degraded


def test_application_import_is_lazy(monkeypatch: pytest.MonkeyPatch) -> None:
    import app.memory.mem0_service as original

    original_import = builtins.__import__

    def guarded_import(name: str, *args: Any, **kwargs: Any) -> Any:
        if name == "mem0" or name.startswith("mem0."):
            pytest.fail("Application module eagerly imported the Mem0 SDK")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    # Execute a fresh module body without replacing the application's registered module.
    spec = importlib.util.spec_from_file_location("_mem0_lazy_import_probe", original.__file__)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(importlib.util.module_from_spec(spec))


def test_supported_state_directory(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("MEM0_DIR", raising=False)
    monkeypatch.delenv("MEM0_TELEMETRY", raising=False)
    fake = MagicMock()
    monkeypatch.setattr("app.memory.mem0_service.importlib.import_module", lambda name: fake)
    assert _load_mem0_module(settings(tmp_path)) is fake
    assert Path(os.environ["MEM0_DIR"]) == tmp_path / ".mem0"
    assert os.environ["MEM0_TELEMETRY"] == "false"
    explicit = tmp_path / "explicit-state"
    monkeypatch.setenv("MEM0_DIR", str(explicit))
    _load_mem0_module(settings(tmp_path))
    assert Path(os.environ["MEM0_DIR"]) == explicit


@pytest.mark.parametrize("provider", ["platform", "pgvector_oss"])
async def test_initialization_failure_sanitized(
    provider: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    def denied(settings: Settings) -> None:
        raise PermissionError("SYNTHETIC_MEM0_CREDENTIAL_861")

    monkeypatch.setattr("app.memory.mem0_service._load_mem0_module", denied)
    cfg = settings(
        tmp_path,
        MEM0_PROVIDER=provider,
        OPENAI_API_KEY="synthetic-only",
        MEM0_API_KEY="synthetic-only",
    )
    svc = Mem0MemoryService(settings=cfg, database=MagicMock())
    assert await svc._get_mem0_client() is None
    assert svc.is_degraded
    assert await svc._get_mem0_client() is None
    assert "SYNTHETIC_MEM0_CREDENTIAL_861" not in caplog.text


async def test_platform_missing_key_does_not_select_oss(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        "app.memory.mem0_service._load_mem0_module",
        lambda settings: pytest.fail("Wrong backend initialization"),
    )
    svc = Mem0MemoryService(
        settings=settings(
            tmp_path, MEM0_PROVIDER="platform", MEM0_API_KEY="", OPENAI_API_KEY="synthetic-only"
        ),
        database=MagicMock(),
    )
    assert await svc._get_mem0_client() is None
    assert svc.is_degraded


async def test_oss_uses_supported_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    external = MagicMock()
    factory = AsyncMock(return_value=external)
    module = SimpleNamespace(AsyncMemory=SimpleNamespace(from_config=factory))
    monkeypatch.setattr("app.memory.mem0_service._load_mem0_module", lambda settings: module)
    cfg = settings(tmp_path, OPENAI_API_KEY="synthetic-only")
    svc = Mem0MemoryService(settings=cfg, database=MagicMock())
    assert await svc._get_mem0_client() is external
    assert await svc._get_mem0_client() is external
    factory.assert_awaited_once()
    args = factory.call_args.args[0]
    assert args["history_db_path"] == str(tmp_path / "history.db")
    assert args["vector_store"]["provider"] == "pgvector"


def test_existing_directory_cannot_be_silently_rebound(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("MEM0_DIR", str(tmp_path / "requested"))
    monkeypatch.setitem(
        sys.modules, "mem0.memory.setup", SimpleNamespace(mem0_dir=str(tmp_path / "already-loaded"))
    )
    with pytest.raises(RuntimeError, match="already initialized differently"):
        _load_mem0_module(settings(tmp_path))


def test_tenant_identifiers_remain_distinct() -> None:
    assert Mem0MemoryService.scoped_user_key(
        organization_id="org-a", user_id="user"
    ) != Mem0MemoryService.scoped_user_key(organization_id="org-b", user_id="user")
