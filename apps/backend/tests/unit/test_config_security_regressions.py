"""Synthetic, offline regressions for the three Step 16A blockers."""

from __future__ import annotations

import logging
import traceback
from collections.abc import Iterator
from pathlib import Path

import jwt
import pytest
from pydantic import SecretStr, ValidationError
from pydantic_settings import SettingsError
from sqlalchemy.dialects.postgresql.psycopg import PGDialect_psycopg
from sqlalchemy.engine import make_url

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError
from app.core.security import create_access_token, decode_access_token

MARKER = "SYNTHETIC_16BC_SECRET_917ac"
URL = "postgresql+psycopg://role@db.invalid/app?passfile=/run/synthetic-passfile"


@pytest.fixture(autouse=True)
def isolated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    monkeypatch.chdir(str(tmp_path))
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "synthetic-HMAC-" + "k" * 64)
    monkeypatch.setenv("DATABASE_URL", URL)
    monkeypatch.setenv("MIGRATION_DATABASE_URL", URL)
    monkeypatch.delenv("BACKEND_CORS_ORIGINS", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def assert_safe(exc: ValidationError) -> None:
    for representation in (
        str(exc),
        repr(exc),
        str(exc.errors()),
        exc.json(),
        "".join(traceback.format_exception(exc)),
    ):
        assert MARKER not in representation
    assert exc.__context__ is None
    assert exc.__cause__ is None
    assert all(item["input"] is None and "ctx" not in item for item in exc.errors())


@pytest.mark.parametrize("boundary", ["direct", "factory", "model_validate"])
@pytest.mark.parametrize(
    "scenario", ["cors", "nested", "json", "database", "jwt", "multiple", "early"]
)
def test_safe_boundaries(
    boundary: str, scenario: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    values: dict[str, object] = {
        "cors": {"BACKEND_CORS_ORIGINS": [f"https://role:{MARKER}@host.invalid"]},
        "nested": {"BACKEND_CORS_ORIGINS": [{"password": MARKER}]},
        "json": {"BACKEND_CORS_ORIGINS": '["' + MARKER},
        "database": {"DATABASE_URL": f"postgresql+psycopg://role:{MARKER}@host.invalid:/app"},
        "jwt": {"JWT_SECRET_KEY": MARKER},
        "multiple": {
            "PORT": MARKER,
            "BACKEND_CORS_ORIGINS": [f"https://u:{MARKER}@x.invalid"],
            "JWT_SECRET_KEY": MARKER,
        },
        "early": {"ENVIRONMENT": MARKER, "DATABASE_URL": MARKER},
    }[scenario]
    with pytest.raises(ValidationError) as caught:
        try:
            if boundary == "direct":
                Settings(**values)
            elif boundary == "factory":
                import json

                for field, value in values.items():
                    monkeypatch.setenv(
                        field, json.dumps(value) if isinstance(value, list) else str(value)
                    )
                get_settings()
            else:
                Settings.model_validate(values)
        except ValidationError as exc:
            logging.getLogger("synthetic.startup").exception(
                "Configuration rejected: %s", exc.errors()
            )
            raise
    assert_safe(caught.value)
    assert MARKER not in caplog.text
    assert any(field in str(caught.value) for field in values)
    if scenario == "multiple":
        assert {"PORT", "BACKEND_CORS_ORIGINS"} <= {e["loc"][0] for e in caught.value.errors()}


def test_settings_source_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_source(*args: object, **kwargs: object) -> dict[str, object]:
        raise SettingsError(MARKER) from ValueError(MARKER)

    monkeypatch.setattr(Settings, "_settings_build_values", broken_source)
    with pytest.raises(ValidationError, match="settings_source") as caught:
        Settings()
    assert_safe(caught.value)


def test_invalid_dotenv_encoding(tmp_path: Path) -> None:
    dotenv = tmp_path / "synthetic.env"
    dotenv.write_bytes(f"JWT_SECRET_KEY={MARKER}".encode() + b"\xff")
    with pytest.raises(ValidationError, match="settings_source") as caught:
        Settings(_env_file=dotenv)
    assert_safe(caught.value)


def test_actual_startup_failure(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    from app.main import create_app

    get_settings.cache_clear()  # Importing main creates its module-level ASGI app.
    monkeypatch.setenv("BACKEND_CORS_ORIGINS", f"https://u:{MARKER}@x.invalid")
    with pytest.raises(ValidationError) as caught:
        try:
            create_app()
        except ValidationError:
            logging.getLogger("synthetic.startup").exception("Startup rejected")
            raise
    assert_safe(caught.value)
    assert MARKER not in caplog.text


@pytest.mark.parametrize("field", ["DATABASE_URL", "MIGRATION_DATABASE_URL"])
@pytest.mark.parametrize(
    "suffix", [":/app", ":bad/app", ":0/app", ":-1/app", ":65536/app", "/", ""]
)
def test_database_rejects_invalid(field: str, suffix: str) -> None:
    with pytest.raises(ValidationError) as caught:
        Settings(**{field: f"postgresql+psycopg://role:{MARKER}@db.invalid{suffix}"})
    assert field in str(caught.value)
    assert_safe(caught.value)


@pytest.mark.parametrize("field", ["DATABASE_URL", "MIGRATION_DATABASE_URL"])
@pytest.mark.parametrize(
    "url",
    [
        URL,
        "postgresql+psycopg://role@db.invalid:5432/app",
        "postgresql+psycopg://role@db.invalid/app",
        "postgresql+psycopg://role@[2001:db8::1]:5432/app",
        "postgresql+psycopg://role:synthetic%40password%3Avalue@db.invalid/app",
    ],
)
def test_database_accepted_by_actual_dialect(field: str, url: str) -> None:
    cfg = Settings(**{field: url})
    parsed = make_url(getattr(cfg, field))
    args, kwargs = PGDialect_psycopg().create_connect_args(parsed)
    assert isinstance(args, (tuple, list))
    assert kwargs["dbname"] == "app"


@pytest.mark.parametrize("field", ["DATABASE_URL", "MIGRATION_DATABASE_URL"])
@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://role@/app",
        "postgresql+psycopg://db.invalid/app",
        "postgresql://role@db.invalid/app",
        "postgresql+asyncpg://role@db.invalid/app",
        "sqlite:///app",
        "postgresql+psycopg://role:post%67res@db.invalid/app",
    ],
)
def test_database_architecture_policy(field: str, url: str) -> None:
    with pytest.raises(ValidationError):
        Settings(**{field: url})


@pytest.mark.parametrize(("algorithm", "size"), [("HS256", 32), ("HS384", 48), ("HS512", 64)])
@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_hmac_boundaries(algorithm: str, size: int, offset: int) -> None:
    key = "s" * (size + offset)
    if offset < 0:
        with pytest.raises(ValidationError, match="sufficient length"):
            Settings(JWT_ALGORITHM=algorithm, JWT_SECRET_KEY=SecretStr(key))
        return
    cfg = Settings(JWT_ALGORITHM=algorithm, JWT_SECRET_KEY=SecretStr(key))
    token = create_access_token(
        subject="synthetic", tenant_id="tenant", role="founder", jti="jti", settings=cfg
    )
    assert decode_access_token(token, cfg).sub == "synthetic"
    other = Settings(JWT_ALGORITHM=algorithm, JWT_SECRET_KEY=SecretStr("t" * (size + offset)))
    with pytest.raises(AuthenticationError):
        decode_access_token(token, other)


@pytest.mark.parametrize("algorithm", ["HS256", "HS384", "HS512"])
@pytest.mark.parametrize("format", ["CERTIFICATE", "PUBLIC KEY", "RSA PRIVATE KEY", "ssh-rsa"])
def test_asymmetric_material_rejected(algorithm: str, format: str) -> None:
    key = (
        "ssh-rsa " + MARKER + "x" * 128
        if format == "ssh-rsa"
        else f"-----BEGIN {format}-----\n{MARKER}{'x' * 128}\n-----END {format}-----"
    )
    with pytest.raises(jwt.InvalidKeyError):
        jwt.get_algorithm_by_name(algorithm).prepare_key(key)
    with pytest.raises(ValidationError, match="compatible") as caught:
        Settings(JWT_ALGORITHM=algorithm, JWT_SECRET_KEY=SecretStr(key))
    assert_safe(caught.value)


@pytest.mark.parametrize("algorithm", ["none", "RS256", "unrecognized"])
def test_algorithm_allowlist(algorithm: str) -> None:
    with pytest.raises(ValidationError, match="JWT_ALGORITHM"):
        Settings(JWT_ALGORITHM=algorithm)


@pytest.mark.parametrize("environment", ["development", "testing"])
def test_local_compatibility(environment: str) -> None:
    cfg = Settings(ENVIRONMENT=environment)
    assert cfg.ENVIRONMENT == environment
    assert cfg.BACKEND_CORS_ORIGINS == ["http://localhost:3000", "http://127.0.0.1:3000"]
