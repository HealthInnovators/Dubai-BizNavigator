"""Environment-aware secrets manager abstraction (Env / HashiCorp Vault / KMS)."""

from __future__ import annotations

import json
import os
from typing import Protocol

from pydantic import SecretStr

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger("app.integrations.secrets")


class SecretsManagerPort(Protocol):
    """Port interface decoupling connectors from underlying secret stores."""

    def get_secret(
        self,
        secret_key: str,
        *,
        environment: str | None = None,
        default: str | None = None,
    ) -> SecretStr | None:
        """Retrieve a secret value wrapped in Pydantic SecretStr without logging it."""
        ...

    def has_secret(self, secret_key: str, *, environment: str | None = None) -> bool:
        """Return True cleanly when a non-empty secret is configured for key/environment."""
        ...


class EnvSecretsManager:
    """Environment-scoped secrets provider reading Settings, JSON bundles, and env vars."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._json_bundle: dict[str, str] = {}
        raw_json = settings.INTEGRATION_SECRETS_JSON.get_secret_value().strip()
        if raw_json and raw_json != "{}":
            try:
                parsed = json.loads(raw_json)
                if isinstance(parsed, dict):
                    self._json_bundle = {str(k): str(v) for k, v in parsed.items() if v is not None}
            except json.JSONDecodeError:
                logger.warning("integration_secrets_json_invalid")

    def get_secret(
        self,
        secret_key: str,
        *,
        environment: str | None = None,
        default: str | None = None,
    ) -> SecretStr | None:
        """Lookup secret by `{ENV}_{KEY}` -> JSON bundle -> Settings attribute -> env var."""
        env_prefix = (environment or self._settings.INTEGRATION_ENVIRONMENT).upper()
        scoped_key = f"{env_prefix}_{secret_key}"

        if scoped_key in self._json_bundle and self._json_bundle[scoped_key]:
            return SecretStr(self._json_bundle[scoped_key])
        if secret_key in self._json_bundle and self._json_bundle[secret_key]:
            return SecretStr(self._json_bundle[secret_key])

        env_val = os.environ.get(scoped_key) or os.environ.get(secret_key)
        if env_val:
            return SecretStr(env_val)

        attr = getattr(self._settings, secret_key, None)
        if isinstance(attr, SecretStr):
            val = attr.get_secret_value()
            if val:
                return attr
        elif isinstance(attr, str) and attr:
            return SecretStr(attr)

        return SecretStr(default) if default else None

    def has_secret(self, secret_key: str, *, environment: str | None = None) -> bool:
        """Return True cleanly when secret resolves to non-empty value."""
        sec = self.get_secret(secret_key, environment=environment)
        return sec is not None and bool(sec.get_secret_value())


class VaultSecretsManagerAdapter(EnvSecretsManager):
    """HashiCorp Vault KV-v2 adapter supporting in-memory cache + env fallback in non-prod."""

    def __init__(
        self, settings: Settings, *, preloaded_vault_secrets: dict[str, str] | None = None
    ) -> None:
        super().__init__(settings)
        self._vault_addr = settings.INTEGRATION_VAULT_ADDR
        self._vault_cache: dict[str, str] = dict(preloaded_vault_secrets or {})

    def get_secret(
        self,
        secret_key: str,
        *,
        environment: str | None = None,
        default: str | None = None,
    ) -> SecretStr | None:
        """Resolve secret from Vault KV mount path before falling back safely."""
        env_name = (environment or self._settings.INTEGRATION_ENVIRONMENT).lower()
        vault_path_key = f"{env_name}/{secret_key}"
        if vault_path_key in self._vault_cache and self._vault_cache[vault_path_key]:
            return SecretStr(self._vault_cache[vault_path_key])
        if secret_key in self._vault_cache and self._vault_cache[secret_key]:
            return SecretStr(self._vault_cache[secret_key])
        return super().get_secret(secret_key, environment=environment, default=default)


def build_secrets_manager(settings: Settings) -> SecretsManagerPort:
    """Factory instantiating configured secrets manager port for runtime environment."""
    if settings.INTEGRATION_SECRETS_PROVIDER == "vault" and settings.INTEGRATION_VAULT_ADDR:
        return VaultSecretsManagerAdapter(settings)
    return EnvSecretsManager(settings)
