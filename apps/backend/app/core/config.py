"""Centralized configuration management powered by Pydantic Settings v2.

Supports `development`, `testing`, `staging`, and `production` environments.
Enforces `LANGSMITH_TRACING="false"` and `LANGSMITH_OTEL_ENABLED="false"` so
Langfuse SDK v3+/v5+ owns OpenTelemetry export without TracerProvider conflicts.
"""

from __future__ import annotations

import os
from enum import StrEnum
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_JWT_SECRET_KEY = "change-me-in-env-use-32-plus-char-random-secret"  # noqa: S105


class Environment(StrEnum):
    """Supported runtime deployment environments."""

    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Application settings loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application & Server
    PROJECT_NAME: str = "Dubai BizNavigator"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: Environment = Environment.DEVELOPMENT
    DEBUG: bool = False
    HOST: str = "0.0.0.0"  # noqa: S104 - intentional container bind address
    PORT: int = Field(default=8000, ge=1, le=65535)
    API_V1_PREFIX: str = "/api/v1"
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    LOG_JSON: bool = True

    BACKEND_CORS_ORIGINS: list[str] = Field(
        default=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )

    # Security & JWT Auth
    JWT_SECRET_KEY: SecretStr = Field(
        default=SecretStr(DEFAULT_JWT_SECRET_KEY)
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, ge=1, le=1440)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=90)
    EMAIL_VERIFICATION_REQUIRED: bool = False
    EMAIL_VERIFICATION_EXPIRE_HOURS: int = Field(default=24, ge=1, le=168)
    PASSWORD_RESET_EXPIRE_MINUTES: int = Field(default=30, ge=5, le=240)
    INVITATION_EXPIRE_DAYS: int = Field(default=7, ge=1, le=30)
    EXPOSE_AUTH_DEBUG_TOKENS: bool = False
    OIDC_PROVIDERS_JSON: str = "[]"

    # PostgreSQL + pgvector + Checkpointer
    # Runtime URL should use non-superuser role (`dbn_app`) so PostgreSQL RLS is enforced.
    DATABASE_URL: str = (
        "postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator"
    )
    MIGRATION_DATABASE_URL: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator"
    )
    DB_POOL_SIZE: int = Field(default=10, ge=1, le=100)
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0, le=100)
    DB_ECHO: bool = False
    PGVECTOR_DIMENSIONS: int = Field(default=1536, ge=64, le=4096)

    # Redis (Rate limiting, Replay guard, Cache)
    REDIS_URL: str = "redis://localhost:6379/0"
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = Field(default=60, ge=1)

    # S3-Compatible Object Storage (MinIO locally / S3 me-central-1 in production)
    S3_ENDPOINT_URL: str | None = "http://localhost:9000"
    S3_REGION: str = "me-central-1"
    S3_BUCKET_NAME: str = "dbn-artifacts-dev"
    S3_ACCESS_KEY_ID: str = ""
    S3_SECRET_ACCESS_KEY: SecretStr = Field(default=SecretStr(""))
    S3_USE_SSL: bool = False
    S3_SSE_ALGORITHM: str = "AES256"
    S3_SIGNED_URL_EXPIRES_SECONDS: int = Field(default=120, ge=15, le=900)
    DEFAULT_DATA_RETENTION_DAYS: int = Field(default=365, ge=30, le=3650)

    # Langfuse Observability (Zero OTLP conflict)
    LANGFUSE_ENABLED: bool = True
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: SecretStr = Field(default=SecretStr(""))
    LANGFUSE_BASE_URL: str = "https://cloud.langfuse.com"

    # LangSmith / Competing OTLP strictly disabled
    LANGSMITH_TRACING: Literal["false"] = "false"
    LANGSMITH_OTEL_ENABLED: Literal["false"] = "false"

    # LLM Provider Configuration
    LLM_PROVIDER: Literal["anthropic", "openai", "openai_compatible"] = "anthropic"
    LLM_MODEL: str = "claude-sonnet-4-6"
    ANTHROPIC_API_KEY: SecretStr = Field(default=SecretStr(""))
    OPENAI_API_KEY: SecretStr = Field(default=SecretStr(""))
    OPENAI_BASE_URL: str | None = None

    # Agent Execution Bounds
    AGENT_MAX_RECURSION_LIMIT: int = Field(default=35, ge=5, le=100)
    AGENT_WORKFLOW_TIMEOUT_SECONDS: float = Field(default=90.0, gt=0.0)

    # Guardrails & Memory
    GUARDRAILS_ENABLED: bool = True
    GUARDRAILS_CONFIG_DIR: str = "config/guardrails"
    MEM0_ENABLED: bool = True
    MEM0_PROVIDER: Literal["pgvector_oss", "platform", "local_fallback"] = "pgvector_oss"
    MEM0_API_KEY: SecretStr = Field(default=SecretStr(""))
    MEM0_COLLECTION_NAME: str = "dbn_tenant_memories"
    MEM0_HISTORY_DB_PATH: str = "./.mem0_history.db"
    MEM0_RETENTION_DAYS_DEFAULT: int = Field(default=365, ge=1, le=3650)
    MEM0_SIMILARITY_THRESHOLD: float = Field(default=0.2, ge=0.0, le=1.0)

    # External Integrations (Tavily, UAE Regulatory Research, & Corporate Banking)
    TAVILY_API_KEY: SecretStr = Field(default=SecretStr(""))
    REGULATORY_SOURCE_REGISTRY_JSON: str = "[]"
    REGULATORY_ALLOW_THIRD_PARTY_DISCOVERY: bool = True
    REGULATORY_MONITOR_INTERVAL_MINUTES: int = Field(default=360, ge=5, le=10080)
    REGULATORY_FETCH_TIMEOUT_SECONDS: float = Field(default=15.0, gt=1.0, le=60.0)
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    BANKING_SANDBOX_MODE: bool = True
    BANKING_API_BASE_URL: str = "https://sandbox.banking.example.invalid/v1"
    BANKING_API_KEY: SecretStr = Field(default=SecretStr(""))
    BANKING_WEBHOOK_SECRET: SecretStr = Field(default=SecretStr(""))

    # Phase 14 — External API & Integration Framework (Secrets, OAuth2, mTLS, Environments)
    INTEGRATION_ENVIRONMENT: Literal["development", "sandbox", "staging", "production"] = "sandbox"
    INTEGRATION_SECRETS_PROVIDER: Literal["env", "vault"] = "env"
    INTEGRATION_VAULT_ADDR: str = ""
    INTEGRATION_VAULT_TOKEN: SecretStr = Field(default=SecretStr(""))
    INTEGRATION_SECRETS_JSON: SecretStr = Field(default=SecretStr("{}"))
    INTEGRATION_RATE_LIMIT_PER_MIN: int = Field(default=60, ge=1, le=6000)
    INTEGRATION_TIMEOUT_SECONDS: float = Field(default=15.0, gt=0.5, le=120.0)
    BANKING_OAUTH_TOKEN_URL: str = "https://sandbox.banking.example.invalid/oauth2/token"  # noqa: S105
    BANKING_CLIENT_ID: str = ""
    BANKING_CLIENT_SECRET: SecretStr = Field(default=SecretStr(""))
    BANKING_MTLS_CERT_PATH: str = ""
    BANKING_MTLS_KEY_PATH: str = ""
    BANKING_MTLS_CA_PATH: str = ""
    EMAIL_PROVIDER: Literal["in_memory", "sendgrid", "smtp"] = "in_memory"
    SENDGRID_API_KEY: SecretStr = Field(default=SecretStr(""))

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                import json

                parsed = json.loads(raw)
                return [str(item).strip() for item in parsed if str(item).strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        return value

    def model_post_init(self, __context: object) -> None:
        """Enforce non-negotiable telemetry flags and safe environment defaults."""
        super().model_post_init(__context)
        if self.ENVIRONMENT not in {Environment.DEVELOPMENT, Environment.TESTING}:
            jwt_secret = self.JWT_SECRET_KEY.get_secret_value()
            if (
                not jwt_secret.strip()
                or jwt_secret == DEFAULT_JWT_SECRET_KEY
                or len(jwt_secret) < 32
            ):
                raise ValueError(
                    "JWT_SECRET_KEY must be overridden from the default and be at least "
                    "32 characters outside development/testing environments."
                )
        os.environ["LANGSMITH_TRACING"] = "false"
        os.environ["LANGSMITH_OTEL_ENABLED"] = "false"

    @property
    def is_production(self) -> bool:
        """Return True when running in production environment."""
        return self.ENVIRONMENT == Environment.PRODUCTION

    @property
    def is_testing(self) -> bool:
        """Return True when running automated tests."""
        return self.ENVIRONMENT == Environment.TESTING

    @property
    def psycopg_dsn(self) -> str:
        """Convert SQLAlchemy psycopg DSN into standard libpq connection string."""
        return self.DATABASE_URL.replace("postgresql+psycopg://", "postgresql://")


@lru_cache
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()
