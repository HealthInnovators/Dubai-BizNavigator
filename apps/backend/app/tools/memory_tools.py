"""Controlled agent tools for tenant-isolated Mem0 semantic memory."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from app.agents.contracts import AgentName
from app.core.exceptions import AuthorizationError
from app.core.rbac import PermissionCode, has_permission
from app.memory.mem0_service import Mem0MemoryService
from app.memory.privacy import MemoryCategory

_READ_ONLY_AGENTS: frozenset[str] = frozenset({AgentName.COMPLIANCE_AUDITOR.value})


def assert_memory_tool_allowed(*, agent_name: str, user_role: str, operation: str) -> None:
    """Enforce agent role and RBAC tenant permissions before any memory tool runs."""
    if operation in {"read", "search"}:
        if not has_permission(user_role, PermissionCode.WORKSPACE_READ):
            raise AuthorizationError(
                f"Role '{user_role}' lacks permission to read semantic memory."
            )
        return

    if agent_name in _READ_ONLY_AGENTS:
        raise AuthorizationError(
            f"Read-only agent '{agent_name}' is not permitted to mutate semantic memory."
        )
    if not has_permission(user_role, PermissionCode.WORKSPACE_WRITE):
        raise AuthorizationError(
            f"Role '{user_role}' lacks permission to write or delete semantic memory."
        )


def build_agent_memory_tools(
    *,
    memory_service: Mem0MemoryService,
    tenant_id: str,
    user_id: str,
    workspace_id: str | None,
    user_role: str,
    agent_name: str = AgentName.ROOT_ORCHESTRATOR.value,
) -> list[Any]:
    """Construct server-bound memory tools (tenant_id/user_id never accepted from LLM args)."""

    @tool("search_user_memory")
    async def search_user_memory(query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Search user communication preferences and consented prior founder choices."""
        assert_memory_tool_allowed(agent_name=agent_name, user_role=user_role, operation="search")
        rows = await memory_service.search_memories(
            tenant_id=tenant_id,
            user_id=user_id,
            query=query,
            workspace_id=workspace_id,
            category=MemoryCategory.USER,
            limit=limit,
        )
        return [r.model_dump(mode="json") for r in rows]

    @tool("search_business_memory")
    async def search_business_memory(
        query: str,
        category: str | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Search tenant-scoped business, licensing, compliance, and banking memories."""
        assert_memory_tool_allowed(agent_name=agent_name, user_role=user_role, operation="search")
        cat_enum = (
            MemoryCategory(category)
            if category and category in MemoryCategory._value2member_map_
            else MemoryCategory.BUSINESS
        )
        rows = await memory_service.search_memories(
            tenant_id=tenant_id,
            user_id=user_id,
            query=query,
            workspace_id=workspace_id,
            category=cat_enum,
            limit=limit,
        )
        return [r.model_dump(mode="json") for r in rows]

    @tool("add_business_memory")
    async def add_business_memory(
        content: str,
        category: str = "business",
    ) -> list[dict[str, Any]]:
        """Add PII-scrubbed, consent-gated business, licensing, compliance, or banking fact."""
        assert_memory_tool_allowed(agent_name=agent_name, user_role=user_role, operation="write")
        cat_enum = (
            MemoryCategory(category)
            if category in MemoryCategory._value2member_map_
            else MemoryCategory.BUSINESS
        )
        rows = await memory_service.add_memory(
            tenant_id=tenant_id,
            user_id=user_id,
            workspace_id=workspace_id,
            messages=[{"role": "assistant", "content": content}],
            category=cat_enum,
            provenance_source=f"agent:{agent_name}",
        )
        return [r.model_dump(mode="json") for r in rows]

    @tool("update_business_memory")
    async def update_business_memory(memory_id: str, new_content: str) -> dict[str, Any]:
        """Update an existing tenant-owned business memory after PII screening."""
        assert_memory_tool_allowed(agent_name=agent_name, user_role=user_role, operation="update")
        updated = await memory_service.update_memory(
            tenant_id=tenant_id,
            user_id=user_id,
            memory_id=memory_id,
            new_content=new_content,
        )
        return updated.model_dump(mode="json")

    @tool("delete_business_memory")
    async def delete_business_memory(
        memory_id: str, reason: str = "agent_cleanup"
    ) -> dict[str, Any]:
        """Delete an outdated or inaccurate tenant-owned memory."""
        assert_memory_tool_allowed(agent_name=agent_name, user_role=user_role, operation="delete")
        deleted = await memory_service.delete_memory(
            tenant_id=tenant_id,
            user_id=user_id,
            memory_id=memory_id,
            reason=reason,
        )
        return {"deleted": deleted, "memory_id": memory_id}

    @tool("retrieve_workspace_context")
    async def retrieve_workspace_context() -> dict[str, Any]:
        """Retrieve categorized cross-session memories and confirmation prompts prior to execution."""
        assert_memory_tool_allowed(agent_name=agent_name, user_role=user_role, operation="read")
        bundle = await memory_service.retrieve_workspace_context(
            tenant_id=tenant_id,
            user_id=user_id,
            workspace_id=workspace_id,
        )
        return bundle.model_dump(mode="json")

    return [
        search_user_memory,
        search_business_memory,
        add_business_memory,
        update_business_memory,
        delete_business_memory,
        retrieve_workspace_context,
    ]
