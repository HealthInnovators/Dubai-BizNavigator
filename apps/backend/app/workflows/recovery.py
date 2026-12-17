"""Read-only recovery decisions; never infer that lease expiry fences graph/external writes."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.models.workflow_job import WorkflowJobModel
from app.repositories.workflow_repo import TERMINAL
from app.schemas.common import JobStatus


def assess_recovery(
    row: WorkflowJobModel,
    now: datetime,
    *,
    graph: dict[str, Any] | None = None,
    reference: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """An assessment is informational, not authority to resume/claim or modify newer state."""
    result: dict[str, Any] = {
        "job_id": row.public_job_id,
        "status": row.status,
        "automatic_resume": False,
        "action": "manual_review",
    }

    def decision(reason: str, action: str = "manual_review") -> dict[str, Any]:
        return {**result, "reason": reason, "action": action}

    def cancellation() -> dict[str, Any]:
        if row.owner_token and row.lease_expires_at and row.lease_expires_at > now:
            return decision("cancellation_acknowledgement_pending", "wait_for_owner")
        return decision("cancellation_owner_uncertain")

    if row.thread_id != f"{row.tenant_id}:{row.session_id}":
        return decision("thread_identity_mismatch")
    if row.workflow_type == "foundation_diagnostic":
        if row.status in TERMINAL:
            return decision("terminal_job", "none")
        if row.cancel_requested:
            return cancellation()
        if row.status == JobStatus.QUEUED:
            if (
                not row.owner_token
                and not row.lease_expires_at
                and not row.checkpoint_id
                and row.event_sequence == 0
                and row.workspace_id
                and row.agent_session_id
                and not row.error_message
            ):
                return decision(
                    "diagnostic_first_execution_candidate", "dispatch_after_current_authorization"
                )
            return decision("queued_references_or_history_require_review")
    else:
        graph, reference = graph or {}, reference or {}
        if (
            not graph
            or graph.get("tenant_id") != str(row.tenant_id)
            or graph.get("session_id") != row.session_id
        ):
            return decision("graph_identity_missing_or_mismatched")
        if row.status == JobStatus.QUEUED:
            return decision("original_setup_input_not_reconstructable")
        if not reference.get("checkpoint_id"):
            return decision("checkpoint_missing")
        if reference.get("checkpoint_id") != row.checkpoint_id:
            return decision("graph_job_checkpoint_divergence")
        if row.status in TERMINAL:
            expected = {"completed": "COMPLETED", "failed": "FAILED", "cancelled": "CANCELLED"}
            if graph.get("phase") != expected[row.status]:
                return decision("terminal_graph_job_divergence")
            return decision("terminal_job", "none")
        if row.cancel_requested:
            return cancellation()
        if row.status == JobStatus.AWAITING_HITL:
            if graph.get("phase") in {"COMPLETED", "FAILED", "CANCELLED"}:
                return decision("pending_gate_terminal_graph_divergence")
            if reference.get("gate") and not row.owner_token:
                return decision("current_pending_human_gate", "explicit_human_decision")
            return decision("pending_gate_missing_or_owned")
    if row.status == JobStatus.RUNNING:
        if row.owner_token and row.lease_expires_at and row.lease_expires_at > now:
            return decision("owner_lease_active", "wait_for_owner")
        return decision("owner_expired_or_missing_effects_uncertain")
    return decision("execution_state_requires_review")
