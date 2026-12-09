"""Configurable official UAE regulatory source registry and URL verification policy."""

from __future__ import annotations

import json
from enum import StrEnum
from urllib.parse import urlparse

from pydantic import BaseModel, Field

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger("biznavigator.regulatory.source_registry")


class SourceTrustStatus(StrEnum):
    """Trust tier for URLs encountered during discovery and retrieval."""

    OFFICIAL_AUTHORITY = "official_authority"
    THIRD_PARTY_DISCOVERY_ONLY = "third_party_discovery_only"
    REJECTED_UNSAFE_OR_INVALID = "rejected_unsafe_or_invalid"


class TrustedSourceEntry(BaseModel):
    """Single trusted official regulatory authority source entry."""

    source_key: str
    authority: str
    jurisdiction: str
    base_url: str
    domain: str
    category_tags: list[str] = Field(default_factory=list)
    applicable_sectors: list[str] = Field(default_factory=list)
    scope_note: str = ""
    monitoring_enabled: bool = True
    is_official: bool = True
    priority: int = 10


DEFAULT_OFFICIAL_UAE_SOURCES: tuple[TrustedSourceEntry, ...] = (
    TrustedSourceEntry(
        source_key="invest_in_dubai_portal",
        authority="Invest in Dubai",
        jurisdiction="Dubai Mainland (DET)",
        base_url="https://www.investindubai.gov.ae/",
        domain="investindubai.gov.ae",
        category_tags=["licensing", "activity_codes", "fees", "mainland"],
        applicable_sectors=["commercial", "saas", "ecommerce", "consultancy", "retail", "general"],
        scope_note="Unified Dubai Mainland initial approval, trade name, and ISIC4 activity portal.",
        priority=100,
    ),
    TrustedSourceEntry(
        source_key="dubai_det_portal",
        authority="Dubai DET",
        jurisdiction="Dubai Mainland (DET)",
        base_url="https://www.dubaidet.gov.ae/",
        domain="dubaidet.gov.ae",
        category_tags=["licensing", "activity_codes", "fees", "mainland", "instant_licence"],
        applicable_sectors=["commercial", "saas", "ecommerce", "retail", "general"],
        scope_note="Department of Economy and Tourism official Mainland commercial licensing rules.",
        priority=100,
    ),
    TrustedSourceEntry(
        source_key="dmcc_free_zone",
        authority="DMCC",
        jurisdiction="DMCC Free Zone",
        base_url="https://www.dmcc.ae/",
        domain="dmcc.ae",
        category_tags=["licensing", "fees", "freezone", "audit", "crypto", "commodities"],
        applicable_sectors=["commodities", "trading", "crypto", "saas", "tech", "consultancy"],
        scope_note="Relevant to DMCC Free Zone licensing, flexi-desk tiers, and annual audit rules.",
        priority=90,
    ),
    TrustedSourceEntry(
        source_key="difc_authority",
        authority="DIFC",
        jurisdiction="DIFC Free Zone",
        base_url="https://www.difc.ae/",
        domain="difc.ae",
        category_tags=["licensing", "fees", "freezone", "fintech", "innovation_licence", "aml_kyc"],
        applicable_sectors=["fintech", "financial_services", "holding", "ai", "tech_innovation"],
        scope_note="Common-law financial centre; mandatory DFSA focus for regulated financial activities.",
        priority=90,
    ),
    TrustedSourceEntry(
        source_key="adgm_authority",
        authority="ADGM",
        jurisdiction="ADGM (Abu Dhabi Benchmark)",
        base_url="https://www.adgm.com/",
        domain="adgm.com",
        category_tags=["licensing", "fees", "freezone", "fintech", "spv"],
        applicable_sectors=["fintech", "spv", "holding", "financial_services"],
        scope_note="Abu Dhabi common-law free zone included strictly for FinTech/SPV comparison.",
        priority=70,
    ),
    TrustedSourceEntry(
        source_key="dda_dic_tech_framework",
        authority="Dubai Internet City / DDA",
        jurisdiction="Dubai Internet City (DDA)",
        base_url="https://dda.gov.ae/",
        domain="dda.gov.ae",
        category_tags=["licensing", "fees", "freezone", "activity_codes"],
        applicable_sectors=["saas", "software", "ai", "cloud", "tech", "digital_media"],
        scope_note="Dubai Development Authority framework governing Dubai Internet City & tech clusters.",
        priority=95,
    ),
    TrustedSourceEntry(
        source_key="dic_cluster_portal",
        authority="Dubai Internet City",
        jurisdiction="Dubai Internet City (DDA)",
        base_url="https://dic.ae/",
        domain="dic.ae",
        category_tags=["licensing", "freezone", "tech"],
        applicable_sectors=["saas", "software", "ai", "cloud", "tech"],
        scope_note="Cluster portal for software & technology Free Zone LLC formation.",
        priority=85,
    ),
    TrustedSourceEntry(
        source_key="uae_fta_tax_portal",
        authority="UAE Federal Tax Authority",
        jurisdiction="UAE Federal",
        base_url="https://tax.gov.ae/",
        domain="tax.gov.ae",
        category_tags=["tax", "vat", "deadlines", "qfzp", "small_business_relief"],
        applicable_sectors=["general", "saas", "ecommerce", "fintech", "trading", "consultancy"],
        scope_note="Authoritative Federal source for UAE Corporate Tax (9%/0% QFZP) & VAT (5%).",
        priority=100,
    ),
    TrustedSourceEntry(
        source_key="uae_ministry_of_economy",
        authority="UAE Ministry of Economy",
        jurisdiction="UAE Federal",
        base_url="https://www.moec.gov.ae/",
        domain="moec.gov.ae",
        category_tags=["ubo", "aml_kyc", "commercial_companies", "deadlines"],
        applicable_sectors=["general", "saas", "ecommerce", "fintech", "trading", "consultancy"],
        scope_note="Federal UBO (Cabinet Resolution 109/2023), Commercial Companies Law, and DNFBP AML.",
        priority=100,
    ),
    TrustedSourceEntry(
        source_key="uae_government_portal",
        authority="UAE Official Government Portal",
        jurisdiction="UAE Federal",
        base_url="https://u.ae/",
        domain="u.ae",
        category_tags=["licensing", "visas", "employment", "compliance", "deadlines"],
        applicable_sectors=["general"],
        scope_note="Official UAE federal government portal for commercial licences, establishment cards, and visas.",
        priority=95,
    ),
    TrustedSourceEntry(
        source_key="cbuae_central_bank",
        authority="Central Bank of the UAE",
        jurisdiction="UAE Federal",
        base_url="https://www.centralbank.ae/",
        domain="centralbank.ae",
        category_tags=["aml_kyc", "fintech", "banking", "licensing"],
        applicable_sectors=["fintech", "payments", "banking", "stored_value"],
        scope_note="Relevant only when activities require CBUAE payment/financial approvals.",
        priority=85,
    ),
    TrustedSourceEntry(
        source_key="dubai_vara",
        authority="Dubai VARA",
        jurisdiction="Dubai Virtual Assets",
        base_url="https://www.vara.ae/",
        domain="vara.ae",
        category_tags=["licensing", "aml_kyc", "virtual_assets"],
        applicable_sectors=["crypto", "virtual_assets", "blockchain", "web3"],
        scope_note="Mandatory regulator in Dubai (ex-DIFC) for Virtual Asset Service Providers.",
        priority=85,
    ),
    TrustedSourceEntry(
        source_key="dubai_chamber_digital",
        authority="Dubai Chamber of Digital Economy",
        jurisdiction="Dubai",
        base_url="https://www.dubaichamberdigital.com/",
        domain="dubaichamberdigital.com",
        category_tags=["licensing", "tech", "growth"],
        applicable_sectors=["saas", "ai", "tech", "ecommerce"],
        scope_note="Official chamber guidance for digital economy & startup ecosystem.",
        priority=75,
    ),
    TrustedSourceEntry(
        source_key="ifza_dubai",
        authority="IFZA Dubai",
        jurisdiction="IFZA Free Zone",
        base_url="https://www.ifza.com/",
        domain="ifza.com",
        category_tags=["licensing", "fees", "freezone"],
        applicable_sectors=["saas", "consultancy", "ecommerce", "holding"],
        scope_note="Cost-efficient Dubai Free Zone option via Dubai Silicon Oasis framework.",
        priority=75,
    ),
    TrustedSourceEntry(
        source_key="dubai_commercity",
        authority="Dubai CommerCity",
        jurisdiction="Dubai CommerCity Free Zone",
        base_url="https://www.dubaicommercity.ae/",
        domain="dubaicommercity.ae",
        category_tags=["licensing", "freezone", "ecommerce"],
        applicable_sectors=["ecommerce", "logistics", "retail_tech"],
        scope_note="Dedicated Free Zone tailored for regional e-commerce operations.",
        priority=75,
    ),
)


class OfficialRegulatorySourceRegistry:
    """Configurable registry managing trusted UAE regulatory sources and verification rules."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._sources: dict[str, TrustedSourceEntry] = {
            entry.source_key: entry for entry in DEFAULT_OFFICIAL_UAE_SOURCES
        }
        if settings is not None:
            self._load_configured_sources(settings.REGULATORY_SOURCE_REGISTRY_JSON)

    def _load_configured_sources(self, raw_json: str) -> None:
        raw = (raw_json or "").strip()
        if not raw or raw == "[]":
            return
        try:
            items = json.loads(raw)
        except json.JSONDecodeError:
            return
        if not isinstance(items, list):
            return
        for item in items:
            if not isinstance(item, dict):
                continue
            try:
                entry = TrustedSourceEntry.model_validate(item)
            except Exception as exc:
                logger.warning("invalid_configured_regulatory_source", error=type(exc).__name__)
                continue
            self._sources[entry.source_key] = entry

    def register_source(self, entry: TrustedSourceEntry) -> TrustedSourceEntry:
        """Register or update a trusted official source entry at runtime."""
        self._sources[entry.source_key] = entry
        return entry

    def list_sources(
        self,
        *,
        jurisdiction: str | None = None,
        category: str | None = None,
        sector: str | None = None,
        official_only: bool = True,
    ) -> list[TrustedSourceEntry]:
        """Filter registry sources relevant to jurisdiction, category, and sector."""
        results: list[TrustedSourceEntry] = []
        j_low = (jurisdiction or "").lower().strip()
        c_low = (category or "").lower().strip()
        s_low = (sector or "").lower().strip()

        for src in self._sources.values():
            if official_only and not src.is_official:
                continue
            if j_low and (
                j_low not in src.jurisdiction.lower()
                and j_low not in src.authority.lower()
                and "federal" not in src.jurisdiction.lower()
            ):
                continue
            if c_low and c_low not in {t.lower() for t in src.category_tags}:
                continue
            if s_low:
                sector_tokens = set(s_low.replace("-", " ").split())
                applicable = {t.lower() for t in src.applicable_sectors}
                if "general" not in applicable and not any(
                    tok in tag or tag in tok for tok in sector_tokens for tag in applicable
                ):
                    continue
            results.append(src)

        results.sort(key=lambda s: s.priority, reverse=True)
        return results

    def get_allowed_domains(self) -> list[str]:
        """Return deduplicated allowlisted official domains."""
        return sorted({src.domain.lower() for src in self._sources.values() if src.is_official})

    def match_source_for_url(self, url: str) -> TrustedSourceEntry | None:
        """Resolve an official URL back to its governing registry entry."""
        try:
            parsed = urlparse(url.strip())
        except ValueError:
            return None
        if parsed.scheme.lower() != "https" or not parsed.hostname:
            return None
        host = parsed.hostname.lower()
        for src in self._sources.values():
            if not src.is_official:
                continue
            dom = src.domain.lower()
            if host == dom or host.endswith(f".{dom}"):
                return src
        return None

    def classify_source_url(self, url: str) -> tuple[SourceTrustStatus, TrustedSourceEntry | None]:
        """Classify URL as authoritative official source, third-party discovery, or rejected."""
        try:
            parsed = urlparse(url.strip())
        except ValueError:
            return SourceTrustStatus.REJECTED_UNSAFE_OR_INVALID, None
        if parsed.scheme.lower() not in {"https", "http"} or not parsed.hostname:
            return SourceTrustStatus.REJECTED_UNSAFE_OR_INVALID, None
        if parsed.scheme.lower() != "https":
            return SourceTrustStatus.REJECTED_UNSAFE_OR_INVALID, None
        matched = self.match_source_for_url(url)
        if matched is not None:
            return SourceTrustStatus.OFFICIAL_AUTHORITY, matched
        return SourceTrustStatus.THIRD_PARTY_DISCOVERY_ONLY, None


OFFICIAL_UAE_DOMAINS: tuple[str, ...] = tuple(
    sorted({entry.domain for entry in DEFAULT_OFFICIAL_UAE_SOURCES})
)


def is_official_uae_url(url: str) -> bool:
    """Validate URL uses HTTPS and belongs strictly to an allowlisted official UAE portal."""
    return OfficialRegulatorySourceRegistry().match_source_for_url(url) is not None
