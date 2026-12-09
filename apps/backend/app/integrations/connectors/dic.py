"""Dubai Internet City (DDA) Connector."""

from app.integrations.connectors.portal_handoff import ManualPortalConnectorBase


class DubaiInternetCityConnector(ManualPortalConnectorBase):
    """Independent connector for Dubai Internet City / DDA ax5 portal handoff."""

    provider_key = "dubai_internet_city"
    provider_name = "Dubai Internet City (DIC / DDA)"
    category = "free_zone_authority"
    portal_url = "https://dic.ae/"
    docs_url = "https://dda.gov.ae/services/"
    supported_ops = [
        "validate_tech_activity_eligibility",
        "prepare_axs_portal_dossier",
        "export_fz_llc_pack",
    ]
    limitations = [
        "Requires Dubai Development Authority (DDA) / axs portal submission by authorized applicant.",
    ]
    checklist = [
        "Confirm tech/software/SaaS segment and Innovation Hub / Flexi-Desk selection.",
        "Submit exported registration dossier inside DDA axs portal.",
        "Complete KYC verification and sign digital incorporation resolutions.",
    ]
