"""UAE Federal Tax Authority (FTA / EmaraTax) Connector."""

from app.integrations.connectors.portal_handoff import ManualPortalConnectorBase


class UAEFTAConnector(ManualPortalConnectorBase):
    """Independent connector for UAE FTA Corporate Tax & VAT threshold/EmaraTax handoff."""

    provider_key = "uae_fta"
    provider_name = "UAE Federal Tax Authority (EmaraTax)"
    category = "tax_authority"
    portal_url = "https://tax.gov.ae/"
    docs_url = "https://tax.gov.ae/en/services"
    supported_ops = [
        "verify_vat_registration_threshold",
        "verify_corporate_tax_and_qfzp_rules",
        "prepare_emaratax_registration_checklist",
    ]
    limitations = [
        "EmaraTax requires UAE PASS / taxpayer portal login; no unauthenticated public filing API.",
        "Never submits VAT or Corporate Tax returns automatically without authorized human filing.",
    ]
    checklist = [
        "Log into EmaraTax (eservices.tax.gov.ae) via UAE PASS.",
        "Verify VAT (AED 375,000 mandatory / AED 187,500 voluntary) or Corporate Tax TRN dates.",
        "Upload Trade Licence, MOA, Emirates ID/Passport, and IBAN details for TRN issuance.",
    ]
