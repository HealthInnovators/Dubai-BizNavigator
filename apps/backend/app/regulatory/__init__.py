"""UAE Regulatory Research Engine package."""

from app.regulatory.embeddings import generate_embedding, generate_embeddings_batch
from app.regulatory.source_registry import (
    OfficialRegulatorySourceRegistry,
    SourceTrustStatus,
    TrustedSourceEntry,
    is_official_uae_url,
)

__all__ = [
    "OfficialRegulatorySourceRegistry",
    "SourceTrustStatus",
    "TrustedSourceEntry",
    "generate_embedding",
    "generate_embeddings_batch",
    "is_official_uae_url",
]
