"""UAE Regulatory Research Engine, pgvector KB & monitoring alert endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from app.agents.controls import CircuitBreaker
from app.api.deps import AppContainer, get_container, require_permission
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.models.compliance import RegulatoryAlert
from app.regulatory.embeddings import generate_embedding
from app.regulatory.monitoring import RegulatoryMonitoringService, SourceMonitorOutcome
from app.regulatory.research_workflow import (
    StructuredRegulatoryFindings,
    run_regulatory_research_workflow,
)
from app.regulatory.source_registry import OfficialRegulatorySourceRegistry, TrustedSourceEntry
from app.repositories.vector_store import RegulatoryVectorRepository
from app.schemas.regulatory import (
    KnowledgeBaseChunkHit,
    KnowledgeBaseSearchRequest,
    MonitorRunRequest,
    RegisterSourceRequest,
    RegulatoryAlertResponse,
    RegulatoryDocumentVersionResponse,
    RegulatoryResearchRequest,
    ReviewAlertRequest,
    TrustedSourceResponse,
)

router = APIRouter(prefix="/regulatory", tags=["UAE Regulatory Research Engine"])


@router.get("/sources", response_model=list[TrustedSourceResponse])
async def list_official_sources(
    jurisdiction: str | None = Query(default=None),
    category: str | None = Query(default=None),
    sector: str | None = Query(default=None),
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[TrustedSourceResponse]:
    """List configurable trusted official UAE regulatory sources."""
    _ = auth
    registry = OfficialRegulatorySourceRegistry(container.settings)
    entries = registry.list_sources(jurisdiction=jurisdiction, category=category, sector=sector)
    return [TrustedSourceResponse(**e.model_dump()) for e in entries]


@router.post("/sources", response_model=TrustedSourceResponse, status_code=201)
async def register_official_source(
    payload: RegisterSourceRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.COMPLIANCE_REVIEW)),
    container: AppContainer = Depends(get_container),
) -> TrustedSourceResponse:
    """Register or update a trusted official source in `regulatory_sources`."""
    _ = auth
    entry = TrustedSourceEntry(**payload.model_dump())
    registry = OfficialRegulatorySourceRegistry(container.settings)
    registry.register_source(entry)
    monitor = RegulatoryMonitoringService(
        settings=container.settings,
        database=container.database,
        registry=registry,
    )
    await monitor.sync_registry_to_database()
    return TrustedSourceResponse(**entry.model_dump())


@router.post("/research", response_model=StructuredRegulatoryFindings)
async def execute_regulatory_research_endpoint(
    payload: RegulatoryResearchRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKFLOW_EXECUTE)),
    container: AppContainer = Depends(get_container),
) -> StructuredRegulatoryFindings:
    """Run the 10-step official portal + pgvector regulatory research & citation audit."""
    _ = auth
    async with container.database.system_session() as sys_session:
        vec_repo = RegulatoryVectorRepository(sys_session)
        return await run_regulatory_research_workflow(
            question=payload.question,
            sector=payload.sector,
            jurisdictions=payload.jurisdictions,
            uae_local_trade=payload.uae_local_trade,
            settings=container.settings,
            circuit_breaker=CircuitBreaker(name="regulatory_research_api"),
            vector_repo=vec_repo,
        )


@router.post("/kb/search", response_model=list[KnowledgeBaseChunkHit])
async def search_regulatory_knowledge_base(
    payload: KnowledgeBaseSearchRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[KnowledgeBaseChunkHit]:
    """Semantic search over pgvector-indexed official UAE regulatory document chunks."""
    _ = auth
    query_vec = await generate_embedding(
        payload.query,
        settings=container.settings,
        dimensions=container.settings.PGVECTOR_DIMENSIONS,
    )
    async with container.database.system_session() as sys_session:
        repo = RegulatoryVectorRepository(sys_session)
        hits = await repo.semantic_search(
            query_embedding=query_vec,
            jurisdiction=payload.jurisdiction,
            source_authority=payload.source_authority,
            activity=payload.activity,
            current_only=not payload.include_historical,
            limit=payload.limit,
        )
        return [
            KnowledgeBaseChunkHit(
                chunk_id=chunk.id,
                document_version_id=chunk.document_version_id,
                source_authority=chunk.source_authority,
                document_title=chunk.document_title,
                jurisdiction=chunk.jurisdiction,
                version=chunk.version,
                is_current=chunk.is_current,
                official_source_url=chunk.official_source_url,
                publication_date=chunk.publication_date,
                effective_date=chunk.effective_date,
                last_verified_at=chunk.last_verified_at,
                applicable_activities=chunk.applicable_activities,
                similarity_score=round(score, 4),
                content=chunk.content,
            )
            for chunk, score in hits
        ]


@router.get(
    "/kb/documents/{document_id}/versions",
    response_model=list[RegulatoryDocumentVersionResponse],
)
async def list_document_historical_versions(
    document_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[RegulatoryDocumentVersionResponse]:
    """Inspect all current and historical versions preserved for a regulatory document."""
    _ = auth
    async with container.database.system_session() as sys_session:
        repo = RegulatoryVectorRepository(sys_session)
        versions = await repo.list_document_versions(document_id)
        return [
            RegulatoryDocumentVersionResponse(
                id=v.id,
                document_id=v.document_id,
                version_number=v.version_number,
                is_current=v.is_current,
                publication_date=v.publication_date,
                effective_date=v.effective_date,
                content_hash=v.content_hash,
                extracted_claims=v.extracted_claims,
                last_verified_at=v.last_verified_at,
            )
            for v in versions
        ]


@router.post("/monitor/run", response_model=list[SourceMonitorOutcome])
async def run_regulatory_monitor_on_demand(
    payload: MonitorRunRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.COMPLIANCE_REVIEW)),
    container: AppContainer = Depends(get_container),
) -> list[SourceMonitorOutcome]:
    """Trigger regulatory monitoring & alert fanout scoped to the caller's tenant."""
    monitor = RegulatoryMonitoringService(
        settings=container.settings,
        database=container.database,
    )
    if payload.snapshot_override_text and payload.source_keys:
        entry = next(
            (
                s
                for s in monitor.registry.list_sources(official_only=True)
                if s.source_key == payload.source_keys[0]
            ),
            None,
        )
        if entry is not None:
            outcome = await monitor.check_and_ingest_source(
                source_entry=entry,
                tenant_ids=[auth.tenant_id],
                snapshot_text=payload.snapshot_override_text,
                snapshot_title=payload.snapshot_override_title,
            )
            return [outcome]

    return await monitor.run_monitoring_sweep(
        tenant_ids=[auth.tenant_id],
        source_keys=payload.source_keys,
    )


@router.get("/alerts", response_model=list[RegulatoryAlertResponse])
async def list_tenant_regulatory_alerts(
    workspace_id: uuid.UUID | None = Query(default=None),
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[RegulatoryAlertResponse]:
    """List tenant-scoped workspace regulatory change alerts under PostgreSQL RLS."""
    async with container.database.tenant_session(auth.tenant_id) as session:
        stmt = select(RegulatoryAlert).where(RegulatoryAlert.tenant_id == auth.tenant_id)
        if workspace_id is not None:
            stmt = stmt.where(RegulatoryAlert.workspace_id == workspace_id)
        rows = (
            (await session.execute(stmt.order_by(RegulatoryAlert.created_at.desc())))
            .scalars()
            .all()
        )
        return [
            RegulatoryAlertResponse(
                id=a.id,
                workspace_id=a.workspace_id,
                update_id=a.update_id,
                authority=a.authority,
                change_summary=a.change_summary,
                effective_date=a.effective_date,
                source_url=a.source_url,
                change_category=a.change_category,
                significance=a.significance,
                review_required=a.review_required,
                review_status=a.review_status,
                reviewed_by_user_id=a.reviewed_by_user_id,
                reviewed_at=a.reviewed_at,
                preserves_approved_payloads=a.preserves_approved_payloads,
                created_at=a.created_at,
            )
            for a in rows
        ]


@router.post("/alerts/{alert_id}/review", response_model=RegulatoryAlertResponse)
async def review_regulatory_alert_endpoint(
    alert_id: uuid.UUID,
    payload: ReviewAlertRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.COMPLIANCE_REVIEW)),
    container: AppContainer = Depends(get_container),
) -> RegulatoryAlertResponse:
    """Mark a significant regulatory alert reviewed without silently altering approved payloads."""
    monitor = RegulatoryMonitoringService(
        settings=container.settings,
        database=container.database,
    )
    alert = await monitor.review_alert(
        tenant_id=auth.tenant_id,
        user_id=auth.user_id,
        alert_id=alert_id,
        decision=payload.decision,
        notes=payload.notes,
    )
    return RegulatoryAlertResponse(
        id=alert.id,
        workspace_id=alert.workspace_id,
        update_id=alert.update_id,
        authority=alert.authority,
        change_summary=alert.change_summary,
        effective_date=alert.effective_date,
        source_url=alert.source_url,
        change_category=alert.change_category,
        significance=alert.significance,
        review_required=alert.review_required,
        review_status=alert.review_status,
        reviewed_by_user_id=alert.reviewed_by_user_id,
        reviewed_at=alert.reviewed_at,
        preserves_approved_payloads=alert.preserves_approved_payloads,
        created_at=alert.created_at,
    )
