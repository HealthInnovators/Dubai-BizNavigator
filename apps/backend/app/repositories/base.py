"""Base repository protocol and tenant-scoped SQLAlchemy 2 helpers."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Any, Protocol, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import TenantScopedMixin

ModelT = TypeVar("ModelT", bound=TenantScopedMixin)


class AsyncRepositoryProtocol(Protocol[ModelT]):
    """Generic async repository contract for SQLAlchemy 2 adapters."""

    async def get(self, *, tenant_id: uuid.UUID, record_id: uuid.UUID) -> ModelT | None:
        """Fetch a record strictly scoped to `tenant_id`."""
        ...

    async def save(self, record: ModelT) -> ModelT:
        """Persist a record inside the active tenant transaction."""
        ...


class TenantRepositoryBase[BoundedModelT: TenantScopedMixin]:
    """Base repository combining SQLAlchemy tenant_id filtering with PostgreSQL RLS."""

    model: type[BoundedModelT]

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def add(self, entity: BoundedModelT) -> BoundedModelT:
        """Stage a tenant-owned entity in the current transaction and flush."""
        if entity.tenant_id != self._tenant_id:
            entity.tenant_id = self._tenant_id
        self._session.add(entity)
        await self._session.flush()
        return entity

    async def get_by_id(self, record_id: uuid.UUID) -> BoundedModelT | None:
        """Fetch record by primary key scoped strictly to active tenant."""
        stmt = select(self.model).where(
            self.model.id == record_id,
            self.model.tenant_id == self._tenant_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_all(self, *, limit: int = 100, offset: int = 0) -> Sequence[BoundedModelT]:
        """List records owned by the active tenant."""
        stmt = (
            select(self.model)
            .where(self.model.tenant_id == self._tenant_id)
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def delete_by_id(self, record_id: uuid.UUID) -> bool:
        """Delete a tenant-owned record if found."""
        entity: Any = await self.get_by_id(record_id)
        if entity is None:
            return False
        await self._session.delete(entity)
        await self._session.flush()
        return True
