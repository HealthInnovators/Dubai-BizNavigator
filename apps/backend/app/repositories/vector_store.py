"""pgvector semantic repository for official UAE regulatory documents & historical versions."""

from __future__ import annotations

import math
import uuid
from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import compute_content_hash
from app.models.compliance import (
    RegulatoryDocument,
    RegulatoryDocumentChunk,
    RegulatoryDocumentVersion,
)


def chunk_regulatory_text(text_body: str, *, max_chars: int = 900, overlap: int = 120) -> list[str]:
    """Split long official regulatory text into overlapping semantic chunks."""
    cleaned = " ".join((text_body or "").split())
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    step = max(200, max_chars - overlap)
    while start < len(cleaned):
        chunk = cleaned[start : start + max_chars].strip()
        if chunk:
            chunks.append(chunk)
        if start + max_chars >= len(cleaned):
            break
        start += step
    return chunks


class RegulatoryVectorRepository:
    """Stores and retrieves versioned regulatory documents & semantic vector chunks."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def has_pgvector_extension(self) -> bool:
        """Return True if PostgreSQL `vector` extension is active in the database."""
        stmt = text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
        res = await self._session.execute(stmt)
        enabled = res.scalar_one_or_none() is not None
        from app.database.base import Base, EmbeddingVector

        chunk_tbl = Base.metadata.tables.get("regulatory_document_chunks")
        if chunk_tbl is not None and isinstance(chunk_tbl.c.embedding.type, EmbeddingVector):
            chunk_tbl.c.embedding.type.use_pgvector = enabled
        return enabled

    async def index_chunk(
        self,
        *,
        source_authority: str,
        jurisdiction: str,
        document_type: str,
        official_source_url: str,
        content: str,
        embedding: list[float],
        publication_date: date | None = None,
        effective_date: date | None = None,
        version: str = "1.0",
        chunk_index: int = 0,
        document_version_id: uuid.UUID | None = None,
        document_title: str = "",
        applicable_activities: list[str] | None = None,
        is_current: bool = True,
    ) -> RegulatoryDocumentChunk:
        """Persist an indexed official document chunk and vector embedding."""
        await self.has_pgvector_extension()
        now = datetime.now(UTC)
        chunk = RegulatoryDocumentChunk(
            document_version_id=document_version_id,
            source_authority=source_authority,
            document_title=document_title,
            jurisdiction=jurisdiction,
            document_type=document_type,
            applicable_activities=list(applicable_activities or []),
            publication_date=publication_date,
            effective_date=effective_date,
            retrieval_timestamp=now,
            last_verified_at=now,
            version=version,
            is_current=is_current,
            official_source_url=official_source_url,
            chunk_index=chunk_index,
            content=content,
            embedding=embedding,
        )
        self._session.add(chunk)
        await self._session.flush()
        return chunk

    async def index_document_version(
        self,
        *,
        source_key: str,
        authority: str,
        title: str,
        source_url: str,
        jurisdiction: str,
        document_type: str,
        extracted_text: str,
        chunk_embeddings: list[tuple[str, list[float]]],
        publication_date: date | None = None,
        effective_date: date | None = None,
        applicable_activities: list[str] | None = None,
        extracted_claims: dict[str, Any] | None = None,
        version_override: str | None = None,
    ) -> tuple[RegulatoryDocument, RegulatoryDocumentVersion, bool]:
        """Persist a new historical version without destroying earlier regulatory versions.

        Returns `(document, version_row, version_changed)`.
        """
        now = datetime.now(UTC)
        content_hash = compute_content_hash(extracted_text)
        activities = list(applicable_activities or [])

        stmt = select(RegulatoryDocument).where(RegulatoryDocument.source_url == source_url)
        doc = (await self._session.execute(stmt)).scalar_one_or_none()

        if doc is None:
            version_str = version_override or "1.0"
            doc = RegulatoryDocument(
                source_key=source_key,
                authority=authority,
                title=title,
                source_url=source_url,
                jurisdiction=jurisdiction,
                document_type=document_type,
                applicable_activities=activities,
                current_version=version_str,
                last_verified_at=now,
            )
            self._session.add(doc)
            await self._session.flush()
            version_changed = True
        else:
            curr_stmt = select(RegulatoryDocumentVersion).where(
                RegulatoryDocumentVersion.document_id == doc.id,
                RegulatoryDocumentVersion.is_current.is_(True),
            )
            curr_ver = (await self._session.execute(curr_stmt)).scalar_one_or_none()
            if curr_ver is not None and curr_ver.content_hash == content_hash:
                # Re-verified identical text — refresh timestamps only, preserve existing version
                doc.last_verified_at = now
                curr_ver.last_verified_at = now
                await self._session.execute(
                    update(RegulatoryDocumentChunk)
                    .where(RegulatoryDocumentChunk.document_version_id == curr_ver.id)
                    .values(last_verified_at=now)
                )
                await self._session.flush()
                return doc, curr_ver, False

            # Mark prior version & its chunks as historical (preserve rows forever)
            await self._session.execute(
                update(RegulatoryDocumentVersion)
                .where(
                    RegulatoryDocumentVersion.document_id == doc.id,
                    RegulatoryDocumentVersion.is_current.is_(True),
                )
                .values(is_current=False)
            )
            if curr_ver is not None:
                await self._session.execute(
                    update(RegulatoryDocumentChunk)
                    .where(RegulatoryDocumentChunk.document_version_id == curr_ver.id)
                    .values(is_current=False)
                )

            version_str = version_override or _bump_minor_version(doc.current_version)
            doc.title = title
            doc.applicable_activities = activities or doc.applicable_activities
            doc.current_version = version_str
            doc.last_verified_at = now
            version_changed = True

        version_row = RegulatoryDocumentVersion(
            document_id=doc.id,
            version_number=version_str,
            is_current=True,
            publication_date=publication_date,
            effective_date=effective_date,
            content_hash=content_hash,
            extracted_text=extracted_text,
            extracted_claims=dict(extracted_claims or {}),
            last_verified_at=now,
        )
        self._session.add(version_row)
        await self._session.flush()

        for idx, (chunk_text, vector) in enumerate(chunk_embeddings):
            await self.index_chunk(
                document_version_id=version_row.id,
                source_authority=authority,
                document_title=title,
                jurisdiction=jurisdiction,
                document_type=document_type,
                applicable_activities=activities,
                official_source_url=source_url,
                content=chunk_text,
                embedding=vector,
                publication_date=publication_date,
                effective_date=effective_date,
                version=version_str,
                chunk_index=idx,
                is_current=True,
            )

        await self._session.flush()
        return doc, version_row, version_changed

    async def list_document_versions(
        self, document_id: uuid.UUID
    ) -> Sequence[RegulatoryDocumentVersion]:
        """Return all current and historical versions for a canonical document."""
        stmt = (
            select(RegulatoryDocumentVersion)
            .where(RegulatoryDocumentVersion.document_id == document_id)
            .order_by(RegulatoryDocumentVersion.created_at.desc())
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def semantic_search(
        self,
        *,
        query_embedding: list[float],
        jurisdiction: str | None = None,
        source_authority: str | None = None,
        activity: str | None = None,
        current_only: bool = True,
        limit: int = 5,
    ) -> list[tuple[RegulatoryDocumentChunk, float]]:
        """Retrieve top-k chunks ordered by cosine similarity using pgvector when available."""
        activity_low = (activity or "").lower().strip()

        def _matches_activity(chunk: RegulatoryDocumentChunk) -> bool:
            if not activity_low:
                return True
            if not chunk.applicable_activities:
                return True
            return any(
                activity_low in act.lower() or act.lower() in activity_low
                for act in chunk.applicable_activities
            )

        if await self.has_pgvector_extension():
            distance_expr = RegulatoryDocumentChunk.embedding.cosine_distance(query_embedding)
            vec_stmt = select(RegulatoryDocumentChunk, (1.0 - distance_expr).label("similarity"))
            if current_only:
                vec_stmt = vec_stmt.where(RegulatoryDocumentChunk.is_current.is_(True))
            if jurisdiction is not None:
                vec_stmt = vec_stmt.where(RegulatoryDocumentChunk.jurisdiction == jurisdiction)
            if source_authority is not None:
                vec_stmt = vec_stmt.where(
                    RegulatoryDocumentChunk.source_authority == source_authority
                )
            res = await self._session.execute(
                vec_stmt.order_by(distance_expr.asc()).limit(limit * 3)
            )
            filtered = [(row[0], float(row[1])) for row in res.all() if _matches_activity(row[0])]
            return filtered[:limit]

        stmt = select(RegulatoryDocumentChunk)
        if current_only:
            stmt = stmt.where(RegulatoryDocumentChunk.is_current.is_(True))
        if jurisdiction is not None:
            stmt = stmt.where(RegulatoryDocumentChunk.jurisdiction == jurisdiction)
        if source_authority is not None:
            stmt = stmt.where(RegulatoryDocumentChunk.source_authority == source_authority)

        candidates: Sequence[RegulatoryDocumentChunk] = (
            (await self._session.execute(stmt)).scalars().all()
        )
        scored = [
            (chunk, _cosine_similarity(query_embedding, chunk.embedding))
            for chunk in candidates
            if _matches_activity(chunk)
        ]
        scored.sort(key=lambda pair: (round(pair[1], 6), pair[0].created_at), reverse=True)
        return scored[:limit]


def _bump_minor_version(version_str: str) -> str:
    parts = (version_str or "1.0").split(".")
    if len(parts) == 2 and all(p.isdigit() for p in parts):
        return f"{parts[0]}.{int(parts[1]) + 1}"
    return f"{version_str}.1"


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)
