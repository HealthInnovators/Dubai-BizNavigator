"""Scheduled UAE regulatory monitoring, historical KB ingestion, impact detection & alert review."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine

from app.agents.controls import CircuitBreaker
from app.core.config import Settings
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.core.security import compute_content_hash
from app.database.session import DatabaseManager
from app.models.compliance import RegulatoryAlert, RegulatorySource, RegulatoryUpdate
from app.models.identity import AuditLog
from app.models.workspace import JurisdictionPreference, StartupProfile, Workspace
from app.regulatory.embeddings import generate_embeddings_batch
from app.regulatory.source_registry import OfficialRegulatorySourceRegistry, TrustedSourceEntry
from app.regulatory.tavily_engine import (
    ChangeCategory,
    RegulatoryChangeDetectionResult,
    regulatory_change_detection,
    regulatory_document_extraction,
    regulatory_page_fetch,
)
from app.repositories.vector_store import RegulatoryVectorRepository, chunk_regulatory_text

logger = get_logger("biznavigator.regulatory.monitoring")


class SourceMonitorOutcome(BaseModel):
    """Outcome emitted for one monitored official portal source."""

    source_key: str
    authority: str
    source_url: str
    changed: bool
    change_category: str
    significance: str
    new_version: str
    update_id: str | None = None
    impacted_workspace_ids: list[str] = Field(default_factory=list)
    alerts_created: int = 0
    preserves_approved_payloads: bool = True


class RegulatoryMonitoringService:
    """Monitors official UAE portals, versions KB docs cleanly, and creates review-gated alerts."""

    def __init__(
        self,
        *,
        settings: Settings,
        database: DatabaseManager,
        registry: OfficialRegulatorySourceRegistry | None = None,
        circuit_breaker: CircuitBreaker | None = None,
    ) -> None:
        self._settings = settings
        self._db = database
        self._registry = registry or OfficialRegulatorySourceRegistry(settings)
        self._breaker = circuit_breaker or CircuitBreaker(name="regulatory_monitor")

    @property
    def registry(self) -> OfficialRegulatorySourceRegistry:
        """Return active configurable UAE regulatory source registry."""
        return self._registry

    async def sync_registry_to_database(self) -> list[RegulatorySource]:
        """Ensure every trusted source in registry is reflected in `regulatory_sources`."""
        synced: list[RegulatorySource] = []
        async with self._db.system_session() as session:
            for entry in self._registry.list_sources(official_only=False):
                stmt = select(RegulatorySource).where(
                    RegulatorySource.source_key == entry.source_key
                )
                row = (await session.execute(stmt)).scalar_one_or_none()
                if row is None:
                    row = RegulatorySource(
                        source_key=entry.source_key,
                        authority=entry.authority,
                        jurisdiction=entry.jurisdiction,
                        official_url=entry.base_url,
                        is_official=entry.is_official,
                        monitoring_enabled=entry.monitoring_enabled,
                        applicable_activities=entry.applicable_sectors,
                        category_tags=entry.category_tags,
                        trust_tier="official_authority"
                        if entry.is_official
                        else "third_party_discovery_only",
                    )
                    session.add(row)
                else:
                    row.authority = entry.authority
                    row.jurisdiction = entry.jurisdiction
                    row.official_url = entry.base_url
                    row.is_official = entry.is_official
                    row.monitoring_enabled = entry.monitoring_enabled
                    row.applicable_activities = entry.applicable_sectors
                    row.category_tags = entry.category_tags
                synced.append(row)
            await session.flush()
        return synced

    async def check_and_ingest_source(
        self,
        *,
        source_entry: TrustedSourceEntry,
        tenant_ids: list[uuid.UUID],
        snapshot_text: str | None = None,
        snapshot_title: str | None = None,
        snapshot_url: str | None = None,
        publication_date: date | None = None,
        effective_date: date | None = None,
    ) -> SourceMonitorOutcome:
        """Inspect one official portal, detect changes, preserve KB versions, & alert tenants."""
        target_url = snapshot_url or source_entry.base_url
        if snapshot_text is None:
            fetched = await regulatory_page_fetch(
                url=target_url,
                settings=self._settings,
                circuit_breaker=self._breaker,
                registry=self._registry,
            )
            content = str(fetched.get("content", "") or source_entry.scope_note).strip()
            title = str(fetched.get("title", "") or f"{source_entry.authority} Regulatory Notice")
            target_url = str(fetched.get("url", target_url))
            eff_str = fetched.get("effective_date")
            pub_str = fetched.get("publication_date")
        else:
            content = snapshot_text.strip()
            title = snapshot_title or f"{source_entry.authority} Regulatory Update"
            eff_str = effective_date.isoformat() if effective_date else None
            pub_str = publication_date.isoformat() if publication_date else None

        extracted = regulatory_document_extraction(
            raw_text=content,
            source_url=target_url,
            title=title,
            authority=source_entry.authority,
            jurisdiction=source_entry.jurisdiction,
            publication_date=pub_str,
            effective_date=eff_str,
            registry=self._registry,
        )

        # Look up prior baseline hash and historical extracted text in global system session
        async with self._db.system_session() as sys_session:
            src_stmt = select(RegulatorySource).where(
                RegulatorySource.source_key == source_entry.source_key
            )
            src_row = (await sys_session.execute(src_stmt)).scalar_one_or_none()
            if src_row is None:
                src_row = RegulatorySource(
                    source_key=source_entry.source_key,
                    authority=source_entry.authority,
                    jurisdiction=source_entry.jurisdiction,
                    official_url=target_url,
                    is_official=source_entry.is_official,
                    monitoring_enabled=source_entry.monitoring_enabled,
                    applicable_activities=source_entry.applicable_sectors,
                    category_tags=source_entry.category_tags,
                )
                sys_session.add(src_row)
                await sys_session.flush()

            prev_hash = src_row.last_content_hash
            prev_text: str | None = None
            prev_upd_stmt = (
                select(RegulatoryUpdate)
                .where(RegulatoryUpdate.source_id == src_row.id)
                .order_by(RegulatoryUpdate.created_at.desc())
                .limit(1)
            )
            prev_upd = (await sys_session.execute(prev_upd_stmt)).scalar_one_or_none()
            if prev_upd is not None:
                prev_text = prev_upd.summary

            diff: RegulatoryChangeDetectionResult = regulatory_change_detection(
                source_key=source_entry.source_key,
                authority=source_entry.authority,
                source_url=target_url,
                new_text=content,
                previous_hash=prev_hash,
                previous_text=prev_text,
                effective_date=extracted.effective_date,
            )

            now = datetime.now(UTC)
            src_row.last_checked_at = now
            src_row.last_content_hash = compute_content_hash(content)

            chunks = chunk_regulatory_text(content) or [content]
            vectors = await generate_embeddings_batch(
                chunks,
                settings=self._settings,
                dimensions=self._settings.PGVECTOR_DIMENSIONS,
            )
            parsed_eff = (
                date.fromisoformat(extracted.effective_date)
                if extracted.effective_date
                else effective_date
            )
            parsed_pub = (
                date.fromisoformat(extracted.publication_date)
                if extracted.publication_date
                else publication_date
            )

            vec_repo = RegulatoryVectorRepository(sys_session)
            doc, ver_row, version_changed = await vec_repo.index_document_version(
                source_key=source_entry.source_key,
                authority=source_entry.authority,
                title=title,
                source_url=target_url,
                jurisdiction=source_entry.jurisdiction,
                document_type=extracted.trust_status.value,
                extracted_text=content,
                chunk_embeddings=list(zip(chunks, vectors, strict=True)),
                publication_date=parsed_pub,
                effective_date=parsed_eff,
                applicable_activities=source_entry.applicable_sectors,
                extracted_claims={
                    "fees_aed": extracted.extracted_fees_aed,
                    "activity_codes": extracted.activity_codes,
                    "key_requirements": extracted.key_requirements,
                    "deadlines_mentioned": extracted.deadlines_mentioned,
                    "tax_or_vat_rules": extracted.tax_or_vat_rules,
                    "ubo_or_aml_rules": extracted.ubo_or_aml_rules,
                },
            )

            update_id: uuid.UUID | None = None
            if diff.changed or version_changed:
                upd = RegulatoryUpdate(
                    source_id=src_row.id,
                    authority=source_entry.authority,
                    title=title,
                    summary=diff.summary,
                    effective_date=parsed_eff,
                    source_url=target_url,
                    content_hash=diff.new_hash,
                    change_category=diff.change_category.value,
                    significance=diff.significance,
                    previous_version=prev_upd.new_version if prev_upd else None,
                    new_version=ver_row.version_number,
                    impacted_jurisdictions=[source_entry.jurisdiction],
                    impacted_activities=source_entry.applicable_sectors,
                )
                sys_session.add(upd)
                await sys_session.flush()
                update_id = upd.id

        # Fan out tenant-scoped alerts strictly respecting RLS — NEVER mutating approved payloads
        impacted_ws_ids: list[str] = []
        alerts_created = 0
        if diff.changed and diff.change_category != ChangeCategory.NEW_DOCUMENT:
            impacted_ws_ids, alerts_created = await self._fanout_impacted_workspace_alerts(
                tenant_ids=tenant_ids,
                source_entry=source_entry,
                target_url=target_url,
                parsed_eff=parsed_eff,
                diff=diff,
                update_id=update_id,
            )

        return SourceMonitorOutcome(
            source_key=source_entry.source_key,
            authority=source_entry.authority,
            source_url=target_url,
            changed=diff.changed,
            change_category=diff.change_category.value,
            significance=diff.significance,
            new_version=ver_row.version_number,
            update_id=str(update_id) if update_id else None,
            impacted_workspace_ids=impacted_ws_ids,
            alerts_created=alerts_created,
            preserves_approved_payloads=True,
        )

    async def _fanout_impacted_workspace_alerts(
        self,
        *,
        tenant_ids: list[uuid.UUID],
        source_entry: TrustedSourceEntry,
        target_url: str,
        parsed_eff: date | None,
        diff: RegulatoryChangeDetectionResult,
        update_id: uuid.UUID | None,
    ) -> tuple[list[str], int]:
        """Identify affected workspaces per tenant under strict RLS without altering approved payloads."""
        impacted_ids: list[str] = []
        alerts_count = 0
        is_federal = "federal" in source_entry.jurisdiction.lower()
        jur_low = source_entry.jurisdiction.lower()
        auth_low = source_entry.authority.lower()

        for tid in tenant_ids:
            async with self._db.worker_tenant_session(tid) as t_session:
                ws_rows = (
                    (await t_session.execute(select(Workspace).where(Workspace.tenant_id == tid)))
                    .scalars()
                    .all()
                )
                if not ws_rows:
                    continue

                pref_rows = (
                    (
                        await t_session.execute(
                            select(JurisdictionPreference).where(
                                JurisdictionPreference.tenant_id == tid
                            )
                        )
                    )
                    .scalars()
                    .all()
                )
                prof_rows = (
                    (
                        await t_session.execute(
                            select(StartupProfile).where(StartupProfile.tenant_id == tid)
                        )
                    )
                    .scalars()
                    .all()
                )

                pref_by_ws = {p.workspace_id: p for p in pref_rows}
                prof_by_ws = {p.workspace_id: p for p in prof_rows}

                for ws in ws_rows:
                    pref = pref_by_ws.get(ws.id)
                    prof = prof_by_ws.get(ws.id)
                    pref_auth = (pref.preferred_authority or "").lower() if pref else ""
                    sector = prof.industry_sector.lower() if prof else ""
                    matches_jurisdiction = (
                        is_federal
                        or not pref_auth
                        or pref_auth in auth_low
                        or auth_low in pref_auth
                        or pref_auth in jur_low
                    )
                    matches_activity = (
                        not source_entry.applicable_sectors
                        or "general" in source_entry.applicable_sectors
                        or any(
                            sec in sector or sector in sec
                            for sec in source_entry.applicable_sectors
                        )
                    )
                    if matches_jurisdiction or matches_activity:
                        alert = RegulatoryAlert(
                            tenant_id=tid,
                            workspace_id=ws.id,
                            update_id=update_id,
                            authority=source_entry.authority,
                            change_summary=diff.summary,
                            effective_date=parsed_eff,
                            source_url=target_url,
                            change_category=diff.change_category.value,
                            significance=diff.significance,
                            review_required=diff.requires_human_review,
                            review_status="pending_review"
                            if diff.requires_human_review
                            else "informational",
                            preserves_approved_payloads=True,
                        )
                        t_session.add(alert)
                        impacted_ids.append(str(ws.id))
                        alerts_count += 1
                await t_session.flush()
        return impacted_ids, alerts_count

    async def discover_all_tenant_ids(self) -> list[uuid.UUID]:
        """Used only by background worker daemon to obtain tenant UUIDs to iterate under worker RLS."""
        eng = create_async_engine(self._settings.MIGRATION_DATABASE_URL)
        try:
            async with eng.connect() as conn:
                res = await conn.execute(
                    select(uuid.UUID).select_from(
                        __import__("sqlalchemy").table(
                            "organizations", __import__("sqlalchemy").column("id")
                        )
                    )
                )
                return [row[0] for row in res.all() if isinstance(row[0], uuid.UUID)]
        finally:
            await eng.dispose()

    async def run_monitoring_sweep(
        self,
        *,
        tenant_ids: list[uuid.UUID] | None = None,
        source_keys: list[str] | None = None,
    ) -> list[SourceMonitorOutcome]:
        """Run scheduled monitoring across active official sources."""
        await self.sync_registry_to_database()
        tids = tenant_ids if tenant_ids is not None else await self.discover_all_tenant_ids()
        targets = [
            src
            for src in self._registry.list_sources(official_only=True)
            if src.monitoring_enabled and (not source_keys or src.source_key in source_keys)
        ]
        outcomes: list[SourceMonitorOutcome] = []
        for entry in targets:
            try:
                outcome = await self.check_and_ingest_source(
                    source_entry=entry,
                    tenant_ids=tids,
                )
                outcomes.append(outcome)
            except Exception as exc:
                logger.warning(
                    "regulatory_source_monitor_failed",
                    source_key=entry.source_key,
                    error=type(exc).__name__,
                )
        return outcomes

    async def review_alert(
        self,
        *,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        alert_id: uuid.UUID,
        decision: str,
        notes: str = "",
    ) -> RegulatoryAlert:
        """Human/compliance review step for significant regulatory alerts; never auto-alters payloads."""
        async with self._db.tenant_session(tenant_id) as session:
            stmt = select(RegulatoryAlert).where(
                RegulatoryAlert.tenant_id == tenant_id,
                RegulatoryAlert.id == alert_id,
            )
            alert = (await session.execute(stmt)).scalar_one_or_none()
            if alert is None:
                raise NotFoundError("Regulatory alert not found in active tenant scope.")
            now = datetime.now(UTC)
            alert.review_status = decision
            alert.reviewed_by_user_id = user_id
            alert.reviewed_at = now
            alert.acknowledged_at = now
            alert.review_notes = notes[:2000]
            alert.preserves_approved_payloads = True

            audit = AuditLog(
                tenant_id=tenant_id,
                actor_user_id=user_id,
                workspace_id=alert.workspace_id,
                action="regulatory_alert_reviewed",
                resource_type="regulatory_alert",
                resource_id=str(alert.id),
                details_redacted={
                    "authority": alert.authority,
                    "change_category": alert.change_category,
                    "review_status": decision,
                    "preserves_approved_payloads": True,
                },
                notes=notes[:500] or f"Regulatory alert marked {decision} after human review.",
            )
            session.add(audit)
            await session.flush()
            return alert
