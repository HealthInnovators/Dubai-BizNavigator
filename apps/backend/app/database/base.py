"""SQLAlchemy 2 declarative base, tenant mixins, and pgvector column type."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, Float, ForeignKey, MetaData, Uuid, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator, TypeEngine

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Canonical SQLAlchemy 2 declarative base."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class TimestampMixin:
    """Reusable ORM mixin for global/catalog tables."""

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
    )


class TenantScopedMixin(TimestampMixin):
    """Mandatory mixin enforcing tenant_id FK to organizations.id for RLS isolation."""

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )


# Backwards alias kept for cleanly migrated Phase 1 references
TimestampTenantMixin = TenantScopedMixin


class EmbeddingVector(TypeDecorator[list[float]]):
    """pgvector column type (vector(dim)) with array fallback when extension is unavailable."""

    impl = ARRAY(Float)
    cache_ok = False

    def __init__(self, dimensions: int = 1536, *, use_pgvector: bool = True) -> None:
        super().__init__()
        self.dimensions = dimensions
        self.use_pgvector = use_pgvector

    @property
    def comparator_factory(self) -> Any:  # type: ignore[override]
        """Delegate SQLAlchemy column comparators (e.g. cosine_distance) to pgvector Vector."""
        return Vector.comparator_factory

    def load_dialect_impl(self, dialect: Dialect) -> TypeEngine[Any]:
        if dialect.name == "postgresql" and self.use_pgvector:
            return dialect.type_descriptor(Vector(self.dimensions))
        return dialect.type_descriptor(ARRAY(Float))
