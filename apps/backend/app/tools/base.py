"""Declarative tool definition and permission validation primitives."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ToolDefinition(BaseModel):
    """Metadata describing an agent-callable tool and its risk classification."""

    name: str = Field(..., min_length=2)
    description: str
    is_write_operation: bool = False
    requires_hitl: bool = False
    allowed_domains: list[str] = Field(default_factory=list)


class ToolPermissionPolicy(BaseModel):
    """Explicit allowlist policy governing tool execution per agent."""

    agent_name: str
    allowed_tool_names: frozenset[str] = Field(default_factory=frozenset)

    def is_tool_allowed(self, tool_name: str) -> bool:
        """Return True strictly when `tool_name` is explicitly allowlisted."""
        return tool_name in self.allowed_tool_names
