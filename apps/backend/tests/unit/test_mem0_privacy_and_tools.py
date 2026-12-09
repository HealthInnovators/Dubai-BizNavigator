"""Unit tests for Mem0 privacy exclusion, relevance classification, config, and tool RBAC."""

from __future__ import annotations

import pytest

from app.agents.contracts import AgentName
from app.core.config import Environment, Settings
from app.core.exceptions import AuthorizationError
from app.database.session import DatabaseManager
from app.memory import (
    Mem0MemoryService,
    MemoryCategory,
    assess_memory_relevance,
    build_mem0_oss_config,
    classify_memory_category,
    is_near_duplicate,
    sanitize_and_screen_memory,
)
from app.tools.memory_tools import assert_memory_tool_allowed, build_agent_memory_tools


def test_mem0_sensitive_data_exclusion_and_chatter_filtering() -> None:
    """Verify passports, Emirates IDs, IBANs, passwords, and chatter are blocked."""
    for sensitive in (
        "Founder passport_number: N12345678 issued in Germany",
        "Applicant Emirates ID 784-1990-1234567-1 submitted",
        "Corporate bank IBAN AE070331234567890123456 details",
        "Portal login password=SuperSecretPassword123!",
        "Attached raw_kyc scan base64 payload",
    ):
        res = sanitize_and_screen_memory(sensitive, reject_sensitive=True)
        assert res.should_persist is False
        assert res.had_sensitive_data is True
        assert res.blocked_sensitive_categories

    chatter = sanitize_and_screen_memory("ok thanks", reject_sensitive=True)
    assert chatter.should_persist is False
    assert assess_memory_relevance("hi") < 0.2

    clean_biz = sanitize_and_screen_memory(
        "SaaS company needs 3 UAE visas and coworking space in Dubai Internet City",
        reject_sensitive=True,
    )
    assert clean_biz.should_persist is True
    assert clean_biz.had_sensitive_data is False


def test_memory_classification_and_deduplication_helpers() -> None:
    """Verify 5 canonical categories and near-duplicate text matching."""
    assert (
        classify_memory_category("Prefer English communication in formal tone")
        == MemoryCategory.USER
    )
    assert (
        classify_memory_category("Company sells B2B cloud software to European SMEs")
        == MemoryCategory.BUSINESS
    )
    assert (
        classify_memory_category(
            "Rejected DMCC due to mandatory annual audit; prefers DIC Free Zone"
        )
        == MemoryCategory.LICENSING
    )
    assert (
        classify_memory_category("UAE Corporate Tax 9% threshold & VAT AED 375k compliance alert")
        == MemoryCategory.COMPLIANCE
    )
    assert (
        classify_memory_category("Preferred corporate bank is Wio Business pending KYB review")
        == MemoryCategory.BANKING
    )

    assert is_near_duplicate(
        "SaaS company prefers Dubai Internet City Free Zone",
        "saas   company prefers dubai internet city free zone",
    )
    assert is_near_duplicate(
        "Startup targets 3 visas with coworking desk in DIC",
        "Startup targets 3 visas with coworking desks in DIC",
        threshold=0.90,
    )


def test_mem0_oss_config_builder() -> None:
    """Verify PGVector Mem0 OSS configuration uses app PostgreSQL DSN cleanly."""
    settings = Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=False)
    cfg = build_mem0_oss_config(settings)
    assert cfg["vector_store"]["provider"] == "pgvector"
    assert cfg["vector_store"]["config"]["collection_name"] == settings.MEM0_COLLECTION_NAME
    assert cfg["vector_store"]["config"]["embedding_model_dims"] == settings.PGVECTOR_DIMENSIONS


def test_agent_memory_tools_rbac_and_read_only_restrictions() -> None:
    """Verify read-only auditor and compliance-auditor cannot mutate memories."""
    assert_memory_tool_allowed(
        agent_name=AgentName.COMPLIANCE_AUDITOR.value,
        user_role="founder",
        operation="search",
    )
    with pytest.raises(AuthorizationError):
        assert_memory_tool_allowed(
            agent_name=AgentName.COMPLIANCE_AUDITOR.value,
            user_role="founder",
            operation="write",
        )
    with pytest.raises(AuthorizationError):
        assert_memory_tool_allowed(
            agent_name=AgentName.LICENSING_STRATEGIST.value,
            user_role="read_only_auditor",
            operation="write",
        )

    settings = Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=False)
    service = Mem0MemoryService(settings=settings, database=DatabaseManager(settings))
    tools = build_agent_memory_tools(
        memory_service=service,
        tenant_id="00000000-0000-0000-0000-000000000001",
        user_id="00000000-0000-0000-0000-000000000002",
        workspace_id=None,
        user_role="founder",
    )
    names = {t.name for t in tools}
    assert names == {
        "search_user_memory",
        "search_business_memory",
        "add_business_memory",
        "update_business_memory",
        "delete_business_memory",
        "retrieve_workspace_context",
    }
