"""Dubai Department of Economy and Tourism (DET) Connector."""

from app.integrations.connectors.portal_handoff import ManualPortalConnectorBase


class DubaiDETConnector(ManualPortalConnectorBase):
    """Independent connector for Dubai Mainland (DET) licensing prep & portal handoff."""

    provider_key = "dubai_det"
    provider_name = "Dubai Department of Economy & Tourism (DET)"
    category = "government_registry"
    portal_url = "https://www.dubaidet.gov.ae/"
    docs_url = "https://www.dubaidet.gov.ae/en/services"
    supported_ops = [
        "prepare_trade_name_reservation",
        "prepare_initial_approval_dossier",
        "prepare_moa_parameters",
        "export_registration_package",
    ]
    limitations = [
        "No unauthenticated public submission API for automated trade licence issuance.",
        "Founders complete final submission and fee payment via DET / Invest in Dubai portal.",
    ]
    checklist = [
        "Verify 3 trade name candidates against DET naming guidelines.",
        "Download Gate 2 HITL-approved DOCX/PDF registration dossier.",
        "Sign in with UAE PASS on the official Dubai DET / Invest in Dubai portal.",
        "Upload passport copies, Ejari / Lease (if Normal Licence), and settle fees directly.",
    ]
