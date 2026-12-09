"""Invest in Dubai Portal Connector."""

from app.integrations.connectors.portal_handoff import ManualPortalConnectorBase


class InvestInDubaiConnector(ManualPortalConnectorBase):
    """Independent connector for Invest in Dubai instant & standard setup portal handoff."""

    provider_key = "invest_in_dubai"
    provider_name = "Invest in Dubai (Unified Setup Portal)"
    category = "government_registry"
    portal_url = "https://www.investindubai.gov.ae/"
    docs_url = "https://www.investindubai.gov.ae/en/business-setup-steps"
    supported_ops = [
        "prepare_instant_licence_checklist",
        "prepare_uae_pass_handoff",
        "export_setup_summary",
    ]
    limitations = [
        "Authenticated via UAE PASS user portal sessions; no programmatic B2B submission API exposed publicly.",
    ]
    checklist = [
        "Authenticate with founder UAE PASS credentials on investindubai.gov.ae.",
        "Enter prepared activity codes and trade name choices from BizNavigator export.",
        "Complete electronic Memorandum of Association (e-MOA) signing and payment.",
    ]
