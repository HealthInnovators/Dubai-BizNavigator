"""DIFC Registrar of Companies & DFSA Boundary Connector."""

from app.integrations.connectors.portal_handoff import ManualPortalConnectorBase


class DIFCConnector(ManualPortalConnectorBase):
    """Independent connector for DIFC setup & DFSA regulated activity handoff."""

    provider_key = "difc"
    provider_name = "Dubai International Financial Centre (DIFC)"
    category = "free_zone_authority"
    portal_url = "https://www.difc.ae/"
    docs_url = "https://www.difc.ae/business/starting-a-business"
    supported_ops = [
        "prepare_difc_portal_application",
        "flag_dfsa_regulated_activity_boundary",
        "export_difc_incorporation_dossier",
    ]
    limitations = [
        "FinTech or regulated financial services require DFSA in-principle authorization.",
        "Submissions occur through the official DIFC Portal without automated public filing API.",
    ]
    checklist = [
        "Determine non-regulated Innovation Licence vs DFSA regulated pathway.",
        "Prepare DIFC office lease confirmation and AML/MLRO officer nominations.",
        "Submit package on DIFC Portal with director/shareholder KYC documents.",
    ]
