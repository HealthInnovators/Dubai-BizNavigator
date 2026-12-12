"""Specialized subagent exports and default contract registry."""

from app.agents.contracts import AgentRegistry
from app.agents.subagents.banking_readiness import (
    build_banking_readiness_subagent,
    execute_banking_readiness,
    get_banking_readiness_contract,
)
from app.agents.subagents.compliance_auditor import (
    build_compliance_auditor_subagent,
    execute_compliance_auditor,
    get_compliance_auditor_contract,
)
from app.agents.subagents.form_automation import (
    build_form_automation_subagent,
    execute_form_automation,
    get_form_automation_contract,
)
from app.agents.subagents.licensing_strategist import (
    build_licensing_strategist_subagent,
    execute_licensing_strategist,
    get_licensing_strategist_contract,
)
from app.agents.subagents.regulatory_researcher import (
    build_regulatory_researcher_subagent,
    execute_regulatory_researcher,
    get_regulatory_researcher_contract,
)


def build_default_agent_registry() -> AgentRegistry:
    """Populate authoritative governance registry for all five specialized subagents."""
    registry = AgentRegistry()
    registry.register(get_licensing_strategist_contract())
    registry.register(get_regulatory_researcher_contract())
    registry.register(get_form_automation_contract())
    registry.register(get_banking_readiness_contract())
    registry.register(get_compliance_auditor_contract())
    return registry


__all__ = [
    "build_banking_readiness_subagent",
    "build_compliance_auditor_subagent",
    "build_default_agent_registry",
    "build_form_automation_subagent",
    "build_licensing_strategist_subagent",
    "build_regulatory_researcher_subagent",
    "execute_banking_readiness",
    "execute_compliance_auditor",
    "execute_form_automation",
    "execute_licensing_strategist",
    "execute_regulatory_researcher",
    "get_banking_readiness_contract",
    "get_compliance_auditor_contract",
    "get_form_automation_contract",
    "get_licensing_strategist_contract",
    "get_regulatory_researcher_contract",
]
