"""Shared zero-scraping base for UAE government & free-zone manual portal connectors."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.integrations.framework import BaseExternalConnector, ConnectorResilienceConfig
from app.integrations.metadata import ManualPortalWorkflowGuide, ProviderAvailabilityRecord
from app.integrations.secrets import SecretsManagerPort


class AuthorityPortalRequest(BaseModel):
    """Structured preparation/handoff request for UAE government & free-zone portals."""

    workspace_id: str = Field(..., min_length=1)
    operation: str = Field(default="prepare_portal_handoff")
    company_name: str = Field(default="")
    licence_track: str = Field(default="Commercial")
    payload_preview: dict[str, Any] = Field(default_factory=dict)


class AuthorityPortalResponse(BaseModel):
    """Honest manual workflow handoff response when no public submission API exists."""

    provider_key: str
    status: str = "manual_workflow_required"
    api_submission_executed: bool = False
    scraping_bypassed_or_used: bool = False
    guide: ManualPortalWorkflowGuide


class ManualPortalConnectorBase(
    BaseExternalConnector[AuthorityPortalRequest, AuthorityPortalResponse]
):
    """Shared connector returning verified manual portal workflows without scraping."""

    request_model = AuthorityPortalRequest
    response_model = AuthorityPortalResponse

    category: str
    portal_url: str
    docs_url: str
    supported_ops: list[str]
    limitations: list[str]
    checklist: list[str]

    def __init__(
        self,
        *,
        secrets: SecretsManagerPort,
        environment: str = "sandbox",
        config: ConnectorResilienceConfig | None = None,
    ) -> None:
        super().__init__(secrets=secrets, environment=environment, config=config)

    def availability_metadata(self) -> ProviderAvailabilityRecord:
        return ProviderAvailabilityRecord(
            provider_key=self.provider_key,
            provider_name=self.provider_name,
            category=self.category,
            environment=self.environment,
            integration_status="manual_workflow_only",
            api_availability="no_public_api_manual_portal",
            api_documentation_url=self.docs_url,
            authentication_type="manual_portal_session",
            sandbox_availability=False,
            production_availability=False,
            supported_operations=self.supported_ops,
            last_successful_test=self.last_successful_test,
            known_limitations=self.limitations,
            circuit_state=self._breaker.state,
            last_error_classification=self.last_error_classification,
        )

    def manual_workflow_guide(
        self, request: AuthorityPortalRequest | None = None
    ) -> ManualPortalWorkflowGuide:
        return ManualPortalWorkflowGuide(
            provider_key=self.provider_key,
            provider_name=self.provider_name,
            portal_url=self.portal_url,
            reason_api_unavailable=(
                f"{self.provider_name} does not provide an unauthorized public submission API; "
                "automated scraping or access bypass is strictly prohibited."
            ),
            scraping_prohibited=True,
            preparation_mode="manual_portal_handoff",
            checklist_steps=self.checklist,
            export_formats=["docx", "pdf", "markdown"],
            prepared_payload_preview=request.payload_preview if request else {},
        )

    async def _dispatch(
        self,
        request: AuthorityPortalRequest,
        *,
        headers: dict[str, str],
        idempotency_key: str,
    ) -> AuthorityPortalResponse:
        _ = headers, idempotency_key
        return AuthorityPortalResponse(
            provider_key=self.provider_key,
            guide=self.manual_workflow_guide(request),
        )

    async def _probe_health(self) -> tuple[bool, str]:
        # Manual-workflow portals succeed cleanly by confirming official URL & guide readiness
        return (
            bool(self.portal_url.startswith("https://")),
            f"Official portal handoff configured at {self.portal_url} (manual portal mode; no scraping)",
        )
