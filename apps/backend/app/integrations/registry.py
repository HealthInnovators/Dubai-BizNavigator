"""Central Integration Registry & Health Monitor managing all 10 external providers."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.integrations.connectors import (
    BankingPartnerOAuth2MTLSConnector,
    DIFCConnector,
    DMCCConnector,
    DocumentStorageConnector,
    DubaiDETConnector,
    DubaiInternetCityConnector,
    EmailNotificationConnector,
    InvestInDubaiConnector,
    RegulatoryResearchConnector,
    UAEFTAConnector,
)
from app.integrations.email import InMemoryLoggingEmailDelivery
from app.integrations.framework import BaseExternalConnector
from app.integrations.metadata import (
    IntegrationHealthSnapshot,
    ManualPortalWorkflowGuide,
    ProviderAvailabilityRecord,
)
from app.integrations.secrets import SecretsManagerPort, build_secrets_manager
from app.integrations.storage import S3ObjectStorageService
from app.models.integrations import ExternalIntegrationRecord, IntegrationHealthLog


class IntegrationRegistry:
    """Manages independent connectors, environment configs, availability & health probes."""

    def __init__(
        self,
        *,
        settings: Settings,
        secrets: SecretsManagerPort | None = None,
        storage: S3ObjectStorageService | None = None,
        email_delivery: InMemoryLoggingEmailDelivery | None = None,
    ) -> None:
        self.settings = settings
        self.secrets = secrets or build_secrets_manager(settings)
        self._storage = storage or S3ObjectStorageService(settings)
        self._email_delivery = email_delivery or InMemoryLoggingEmailDelivery(
            capture_messages=settings.is_testing
        )
        env = settings.INTEGRATION_ENVIRONMENT

        connectors: list[BaseExternalConnector[Any, Any]] = [
            DubaiDETConnector(secrets=self.secrets, environment=env),
            InvestInDubaiConnector(secrets=self.secrets, environment=env),
            DMCCConnector(secrets=self.secrets, environment=env),
            DIFCConnector(secrets=self.secrets, environment=env),
            DubaiInternetCityConnector(secrets=self.secrets, environment=env),
            UAEFTAConnector(secrets=self.secrets, environment=env),
            RegulatoryResearchConnector(settings=settings, secrets=self.secrets),
            BankingPartnerOAuth2MTLSConnector(settings=settings, secrets=self.secrets),
            EmailNotificationConnector(
                settings=settings, secrets=self.secrets, delivery=self._email_delivery
            ),
            DocumentStorageConnector(
                settings=settings, secrets=self.secrets, storage=self._storage
            ),
        ]
        self._connectors: dict[str, BaseExternalConnector[Any, Any]] = {
            c.provider_key: c for c in connectors
        }

    def register_connector(self, connector: BaseExternalConnector[Any, Any]) -> None:
        """Allow registering or overriding an external connector cleanly."""
        self._connectors[connector.provider_key] = connector

    def get_connector(self, provider_key: str) -> BaseExternalConnector[Any, Any]:
        """Resolve registered connector or raise 404 NotFoundError."""
        conn = self._connectors.get(provider_key)
        if conn is None:
            raise NotFoundError(f"External integration '{provider_key}' is not registered.")
        return conn

    def list_availability(self) -> list[ProviderAvailabilityRecord]:
        """Return availability metadata for all registered providers."""
        return [conn.availability_metadata() for conn in self._connectors.values()]

    def get_manual_guide(self, provider_key: str) -> ManualPortalWorkflowGuide | None:
        """Return honest manual portal guide when provider lacks a live submission API."""
        return self.get_connector(provider_key).manual_workflow_guide()

    async def sync_registry_to_db(self, session: AsyncSession) -> list[ExternalIntegrationRecord]:
        """Upsert current provider availability state into `external_integrations`."""
        synced: list[ExternalIntegrationRecord] = []
        for meta in self.list_availability():
            stmt = select(ExternalIntegrationRecord).where(
                ExternalIntegrationRecord.provider_key == meta.provider_key
            )
            row = (await session.execute(stmt)).scalar_one_or_none()
            if row is None:
                row = ExternalIntegrationRecord(
                    provider_key=meta.provider_key,
                    provider_name=meta.provider_name,
                    category=meta.category,
                    environment=meta.environment,
                    integration_status=meta.integration_status,
                    api_availability=meta.api_availability,
                    api_documentation_url=meta.api_documentation_url,
                    authentication_type=meta.authentication_type,
                    sandbox_available=meta.sandbox_availability,
                    production_available=meta.production_availability,
                    supported_operations=meta.supported_operations,
                    known_limitations=meta.known_limitations,
                    circuit_state=meta.circuit_state,
                    last_successful_test_at=meta.last_successful_test,
                    last_error_classification=meta.last_error_classification,
                )
                session.add(row)
            else:
                row.provider_name = meta.provider_name
                row.category = meta.category
                row.environment = meta.environment
                row.integration_status = meta.integration_status
                row.api_availability = meta.api_availability
                row.api_documentation_url = meta.api_documentation_url
                row.authentication_type = meta.authentication_type
                row.sandbox_available = meta.sandbox_availability
                row.production_available = meta.production_availability
                row.supported_operations = meta.supported_operations
                row.known_limitations = meta.known_limitations
                row.circuit_state = meta.circuit_state
                if meta.last_successful_test is not None:
                    row.last_successful_test_at = meta.last_successful_test
                row.last_error_classification = meta.last_error_classification
            synced.append(row)
        await session.flush()
        return synced

    async def run_health_check(
        self, provider_key: str, *, session: AsyncSession | None = None
    ) -> IntegrationHealthSnapshot:
        """Probe provider health and persist health log & `last_successful_test_at` when DB passed."""
        conn = self.get_connector(provider_key)
        snapshot = await conn.check_health()

        if session is not None:
            await self.sync_registry_to_db(session)
            row = (
                await session.execute(
                    select(ExternalIntegrationRecord).where(
                        ExternalIntegrationRecord.provider_key == provider_key
                    )
                )
            ).scalar_one()
            row.last_checked_at = snapshot.checked_at
            row.circuit_state = snapshot.circuit_state
            row.last_error_classification = snapshot.error_category
            if snapshot.healthy:
                row.last_successful_test_at = snapshot.checked_at

            log_row = IntegrationHealthLog(
                integration_id=row.id,
                provider_key=provider_key,
                environment=snapshot.environment,
                healthy=snapshot.healthy,
                latency_ms=snapshot.latency_ms,
                circuit_state=snapshot.circuit_state,
                error_category=snapshot.error_category,
                details=snapshot.details,
            )
            session.add(log_row)
            await session.flush()

        return snapshot

    async def run_all_health_checks(
        self, *, session: AsyncSession | None = None
    ) -> list[IntegrationHealthSnapshot]:
        """Run health checks sequentially across every registered connector cleanly."""
        snapshots: list[IntegrationHealthSnapshot] = []
        for provider_key in list(self._connectors.keys()):
            snap = await self.run_health_check(provider_key, session=session)
            snapshots.append(snap)
        return snapshots
