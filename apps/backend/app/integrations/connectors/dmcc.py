"""DMCC Free Zone Authority Connector."""

from app.integrations.connectors.portal_handoff import ManualPortalConnectorBase


class DMCCConnector(ManualPortalConnectorBase):
    """Independent connector for Dubai Multi Commodities Centre (DMCC) setup handoff."""

    provider_key = "dmcc"
    provider_name = "DMCC (Dubai Multi Commodities Centre)"
    category = "free_zone_authority"
    portal_url = "https://www.dmcc.ae/"
    docs_url = "https://www.dmcc.ae/free-zone/setting-up-a-company"
    supported_ops = [
        "validate_dmcc_activity_requirements",
        "prepare_dmcc_application_pack",
        "export_ubo_and_kyc_pack",
    ]
    limitations = [
        "Applications submitted via DMCC Member Portal with KYC compliance officer verification.",
    ]
    checklist = [
        "Confirm share capital and DMCC office lease / Flexi-Desk package.",
        "Upload notarized corporate docs / certified passports inside DMCC Member Portal.",
        "Complete UBO declaration and pay portal invoice directly.",
    ]
