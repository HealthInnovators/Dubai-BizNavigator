"""Unit tests verifying EmbeddingVector exposes pgvector cosine_distance comparator."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from app.models.compliance import RegulatoryDocumentChunk


def test_embedding_vector_supports_cosine_distance_expression() -> None:
    """EmbeddingVector must delegate comparator_factory to pgvector Vector."""
    query_vec = [0.0] * 1536
    dist_expr = RegulatoryDocumentChunk.embedding.cosine_distance(query_vec)
    stmt = select(RegulatoryDocumentChunk).order_by(dist_expr.asc())
    compiled = str(stmt.compile(dialect=postgresql.dialect()))
    assert "<=>" in compiled
