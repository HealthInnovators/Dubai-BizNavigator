"""Pydantic schemas for UAE Regulatory Research Engine endpoints."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TrustedSourceResponse(BaseModel):
    """Configured official UAE regulatory portal source."""

    source_key: str
    authority: str
    jurisdiction: str
    base_url: str
    domain: str
    category_tags: list[str]
    applicable_sectors: list[str]
    scope_note: str
    monitoring_enabled: bool
    is_official: bool
    priority: int


class RegisterSourceRequest(BaseModel):
    """Register or update an official UAE regulatory portal in the configurable registry."""

    model_config = ConfigDict(extra="forbid")

    source_key: str = Field(..., min_length=3, max_length=255)
    authority: str = Field(..., min_length=2, max_length=120)
    jurisdiction: str = Field(..., min_length=2, max_length=64)
    base_url: str = Field(..., min_length=8, max_length=512)
    domain: str = Field(..., min_length=3, max_length=255)
    category_tags: list[str] = Field(default_factory=list)
    applicable_sectors: list[str] = Field(default_factory=list)
    scope_note: str = ""
    monitoring_enabled: bool = True
    is_official: bool = True
    priority: int = Field(default=80, ge=1, le=200)


class RegulatoryResearchRequest(BaseModel):
    """Execute 10-step UAE regulatory research and source-verification workflow."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(..., min_length=4, max_length=2000)
    sector: str = Field(default="B2B SaaS", max_length=120)
    jurisdictions: list[str] = Field(default_factory=list)
    uae_local_trade: bool = False


class KnowledgeBaseSearchRequest(BaseModel):
    """Semantic search over versioned pgvector regulatory chunks."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=2, max_length=1000)
    jurisdiction: str | None = None
    source_authority: str | None = None
    activity: str | None = None
    include_historical: bool = False
    limit: int = Field(default=5, ge=1, le=20)


class KnowledgeBaseChunkHit(BaseModel):
    """Single pgvector search result chunk with full citation metadata."""

    chunk_id: uuid.UUID
    document_version_id: uuid.UUID | None
    source_authority: str
    document_title: str
    jurisdiction: str
    version: str
    is_current: bool
    official_source_url: str
    publication_date: date | None
    effective_date: date | None
    last_verified_at: datetime | None
    applicable_activities: list[str]
    similarity_score: float
    content: str


class RegulatoryDocumentVersionResponse(BaseModel):
    """Historical document version preserved cleanly in the regulatory KB."""

    id: uuid.UUID
    document_id: uuid.UUID
    version_number: str
    is_current: bool
    publication_date: date | None
    effective_date: date | None
    content_hash: str
    extracted_claims: dict[str, Any]
    last_verified_at: datetime


class MonitorRunRequest(BaseModel):
    """Trigger an on-demand regulatory monitoring sweep over trusted portals."""

    model_config = ConfigDict(extra="forbid")

    source_keys: list[str] | None = None
    snapshot_override_text: str | None = None
    snapshot_override_title: str | None = None


class RegulatoryAlertResponse(BaseModel):
    """Tenant- and workspace-scoped regulatory change alert."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    update_id: uuid.UUID | None
    authority: str
    change_summary: str
    effective_date: date | None
    source_url: str
    change_category: str
    significance: str
    review_required: bool
    review_status: str
    reviewed_by_user_id: uuid.UUID | None
    reviewed_at: datetime | None
    preserves_approved_payloads: bool
    created_at: datetime


class ReviewAlertRequest(BaseModel):
    """Compliance or founder review decision for a significant regulatory alert."""

    model_config = ConfigDict(extra="forbid")

    decision: Literal["reviewed", "applied_after_review", "dismissed"]
    notes: str = Field(default="", max_length=2000)
