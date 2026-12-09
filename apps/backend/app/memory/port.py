"""Abstract port and typed schemas for tenant-isolated Mem0 long-term memory."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.memory.privacy import MemoryCategory


class MemoryRecord(BaseModel):
    """PII-scrubbed, provenance-tracked tenant memory entry."""

    memory_id: str
    tenant_id: str
    user_id: str
    workspace_id: str | None = None
    category: MemoryCategory = MemoryCategory.BUSINESS
    content: str
    relevance_score: float = Field(default=1.0, ge=0.0, le=1.0)
    provenance_source: str = "workflow_extraction"
    consent_granted: bool = True
    expires_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemorySearchResult(BaseModel):
    """Search response wrapper exposing degradation & provenance state."""

    records: list[MemoryRecord] = Field(default_factory=list)
    degraded_mode: bool = False
    backend_used: str = "mem0"
    filtered_expired_count: int = 0


class MemoryContextBundle(BaseModel):
    """Pre-execution context bundle fetched for orchestrator confirmation."""

    user_memories: list[MemoryRecord] = Field(default_factory=list)
    business_memories: list[MemoryRecord] = Field(default_factory=list)
    licensing_memories: list[MemoryRecord] = Field(default_factory=list)
    compliance_memories: list[MemoryRecord] = Field(default_factory=list)
    banking_memories: list[MemoryRecord] = Field(default_factory=list)
    confirmation_prompts: list[str] = Field(default_factory=list)
    degraded_mode: bool = False


class MemoryPort(ABC):
    """Port guaranteeing strict tenant scoping, consent checks, and pre-write PII filtering."""

    @abstractmethod
    async def add_memory(
        self,
        *,
        tenant_id: str,
        user_id: str,
        workspace_id: str | None,
        messages: list[dict[str, str]],
        category: MemoryCategory | None = None,
        metadata: dict[str, Any] | None = None,
        provenance_source: str = "workflow_extraction",
        retention_days: int | None = None,
    ) -> list[MemoryRecord]:
        """Classify, screen for PII, deduplicate, and persist memory scoped to tenant."""
        ...

    @abstractmethod
    async def search_memories(
        self,
        *,
        tenant_id: str,
        user_id: str,
        query: str,
        workspace_id: str | None = None,
        category: MemoryCategory | None = None,
        limit: int = 5,
    ) -> list[MemoryRecord]:
        """Query semantic memories filtered strictly to active tenant & user scope."""
        ...

    @abstractmethod
    async def update_memory(
        self,
        *,
        tenant_id: str,
        user_id: str,
        memory_id: str,
        new_content: str,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecord:
        """Update an existing tenant-owned memory with PII validation and provenance."""
        ...

    @abstractmethod
    async def delete_memory(
        self,
        *,
        tenant_id: str,
        user_id: str,
        memory_id: str,
        reason: str = "user_requested_deletion",
    ) -> bool:
        """Delete a single tenant-owned memory record cleanly."""
        ...

    @abstractmethod
    async def delete_user_memories(
        self,
        *,
        tenant_id: str,
        user_id: str,
        reason: str = "user_erasure_request",
    ) -> int:
        """Erase all memories belonging to `user_id` inside `tenant_id`."""
        ...
