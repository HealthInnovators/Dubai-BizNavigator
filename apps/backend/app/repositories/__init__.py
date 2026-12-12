"""Tenant-scoped repositories package."""

from app.repositories.agent_repo import AgentExecutionRepository
from app.repositories.base import AsyncRepositoryProtocol, TenantRepositoryBase
from app.repositories.domain_repos import (
    BankingRepository,
    ComplianceRepository,
    DocumentRepository,
    LicensingRepository,
    MemoryGovernanceRepository,
)
from app.repositories.identity_repo import IdentityRepository
from app.repositories.vector_store import RegulatoryVectorRepository
from app.repositories.workspace_repo import WorkspaceRepository

__all__ = [
    "AgentExecutionRepository",
    "AsyncRepositoryProtocol",
    "BankingRepository",
    "ComplianceRepository",
    "DocumentRepository",
    "IdentityRepository",
    "LicensingRepository",
    "MemoryGovernanceRepository",
    "RegulatoryVectorRepository",
    "TenantRepositoryBase",
    "WorkspaceRepository",
]
