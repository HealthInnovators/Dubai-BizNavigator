"""Tenant-isolated Mem0 semantic memory abstractions, privacy filters, and governance."""

from app.memory.mem0_service import Mem0MemoryService, build_mem0_oss_config
from app.memory.port import MemoryContextBundle, MemoryPort, MemoryRecord, MemorySearchResult
from app.memory.privacy import (
    MemoryCategory,
    PrivacySanitizationResult,
    assess_memory_relevance,
    classify_memory_category,
    compute_content_hash,
    detect_excluded_sensitive_categories,
    is_near_duplicate,
    sanitize_and_screen_memory,
)

__all__ = [
    "Mem0MemoryService",
    "MemoryCategory",
    "MemoryContextBundle",
    "MemoryPort",
    "MemoryRecord",
    "MemorySearchResult",
    "PrivacySanitizationResult",
    "assess_memory_relevance",
    "build_mem0_oss_config",
    "classify_memory_category",
    "compute_content_hash",
    "detect_excluded_sensitive_categories",
    "is_near_duplicate",
    "sanitize_and_screen_memory",
]
