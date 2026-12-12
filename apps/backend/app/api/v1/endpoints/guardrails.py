"""Guardrails policy inspection & validation endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from app.agents.contracts import AgentName
from app.api.deps import AppContainer, get_container, require_permission
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.guardrails.nemo_adapter import NemoGuardrailsAdapter
from app.guardrails.port import GuardrailVerdict

router = APIRouter(prefix="/guardrails", tags=["AI Security & Guardrails"])


class GuardrailEvaluateInputRequest(BaseModel):
    """Evaluate untrusted user input against NeMo & deterministic security rails."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., max_length=20_000)


class GuardrailEvaluateOutputRequest(BaseModel):
    """Evaluate generated agent output against compliance, citation & PII leakage rails."""

    model_config = ConfigDict(extra="forbid")

    agent_name: str = AgentName.LICENSING_STRATEGIST.value
    output_text: str = Field(..., max_length=50_000)
    require_citations: bool = False
    append_disclaimer: bool = True


@router.get("/policies")
async def get_guardrail_policies(
    auth: AuthContext = Depends(require_permission(PermissionCode.ORG_READ)),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Return active declarative guardrails configuration metadata."""
    _ = auth
    if isinstance(container.guardrails, NemoGuardrailsAdapter):
        return {
            "provider": "nvidia_nemo_guardrails",
            "nemo_engine_active": container.guardrails.nemo_engine is not None,
            "policies": container.guardrails.policies,
        }
    return {"provider": type(container.guardrails).__name__, "policies": {}}


@router.post("/evaluate-input", response_model=GuardrailVerdict)
async def evaluate_input_rail(
    payload: GuardrailEvaluateInputRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> GuardrailVerdict:
    """Evaluate user input against prompt-injection, cross-tenant, and PII masking rails."""
    return await container.guardrails.validate_input(
        payload.text,
        context={"tenant_id": str(auth.tenant_id), "user_id": str(auth.user_id)},
    )


@router.post("/evaluate-output", response_model=GuardrailVerdict)
async def evaluate_output_rail(
    payload: GuardrailEvaluateOutputRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> GuardrailVerdict:
    """Evaluate generated response against legal claims, official citations & PII leakage."""
    return await container.guardrails.validate_output(
        payload.agent_name,
        payload.output_text,
        context={
            "tenant_id": str(auth.tenant_id),
            "user_id": str(auth.user_id),
            "require_citations": payload.require_citations,
            "append_disclaimer": payload.append_disclaimer,
        },
    )
