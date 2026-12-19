"""Tavily regulatory search, page extraction, citation verification, and change detection."""

from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from pydantic import BaseModel, Field

from app.agents.contracts import RegulatoryCitation
from app.agents.controls import CircuitBreaker, execute_with_controls
from app.core.config import Settings
from app.core.logging import get_logger
from app.core.security import compute_content_hash
from app.regulatory.source_registry import (
    OfficialRegulatorySourceRegistry,
    SourceTrustStatus,
)

logger = get_logger("biznavigator.regulatory.tavily")

# Official UAE catalog entries transparently labeled [SAMPLE REFERENCE] when live Tavily is unconfigured
SAMPLE_REGULATORY_CATALOG: list[dict[str, Any]] = [
    {
        "source_key": "dubai_det_portal",
        "authority": "Dubai DET",
        "jurisdiction": "Dubai Mainland (DET)",
        "title": "Dubai Department of Economy & Tourism — Business Setup & Instant Licence",
        "url": "https://www.dubaidet.gov.ae/en/services-and-licenses/business-setup",
        "publication_date": "2025-01-15",
        "effective_date": "2025-01-15",
        "summary": (
            "[SAMPLE REFERENCE] Mainland LLCs under DET permit 100% foreign ownership across most "
            "commercial and professional activities and direct onshore UAE trade and government tenders. "
            "Typical activity codes include 6201001 (Computer Programming Activities) and AED 15,000-28,000 licensing band."
        ),
        "keywords": ("mainland", "det", "instant", "saas", "ecommerce", "retail", "local", "6201"),
        "categories": ("licensing", "activity_codes", "fees"),
    },
    {
        "source_key": "invest_in_dubai_portal",
        "authority": "Invest in Dubai",
        "jurisdiction": "Dubai Mainland (DET)",
        "title": "Invest in Dubai Unified Digital Licensing Portal",
        "url": "https://www.investindubai.gov.ae/en/business-setup",
        "publication_date": "2025-02-01",
        "effective_date": "2025-02-01",
        "summary": (
            "[SAMPLE REFERENCE] Official single-window portal for Mainland trade name reservation, "
            "initial approval, and activity classification (ISIC4 alignment, e.g. ISIC 6201 / 6202)."
        ),
        "keywords": ("mainland", "det", "invest", "activity", "trade", "licence", "isic"),
        "categories": ("licensing", "activity_codes"),
    },
    {
        "source_key": "dda_dic_tech_framework",
        "authority": "Dubai Internet City / DDA",
        "jurisdiction": "Dubai Internet City (DDA)",
        "title": "Dubai Internet City / Dubai Development Authority Tech Licensing Framework",
        "url": "https://dda.gov.ae/services/business-setup/",
        "publication_date": "2025-01-10",
        "effective_date": "2025-01-10",
        "summary": (
            "[SAMPLE REFERENCE] Dubai Internet City (regulated via DDA) provides FZ-LLC structures "
            "tailored for B2B SaaS, software engineering, and international technology exporters. "
            "Standard indicative flexi/coworking setup cost starts near AED 25,000."
        ),
        "keywords": (
            "saas",
            "software",
            "tech",
            "ai",
            "cloud",
            "dic",
            "internet",
            "freezone",
            "dda",
        ),
        "categories": ("licensing", "fees"),
    },
    {
        "source_key": "dmcc_free_zone",
        "authority": "DMCC",
        "jurisdiction": "DMCC Free Zone",
        "title": "DMCC Business Setup, Flexi-Desk & Commodities / Tech Licensing",
        "url": "https://www.dmcc.ae/business/setting-up-a-company-in-dmcc",
        "publication_date": "2025-01-20",
        "effective_date": "2025-01-20",
        "summary": (
            "[SAMPLE REFERENCE] DMCC offers internationally recognized Free Zone licensing with annual "
            "audited financial statements required and visa allocations linked to workspace tier "
            "(indicative package AED 32,000-45,000)."
        ),
        "keywords": ("dmcc", "commodities", "trading", "crypto", "saas", "freezone", "export"),
        "categories": ("licensing", "fees"),
    },
    {
        "source_key": "difc_authority",
        "authority": "DIFC",
        "jurisdiction": "DIFC Free Zone",
        "title": "DIFC Registrar of Companies & DFSA Innovation Licence Overview",
        "url": "https://www.difc.ae/business/starting-a-business",
        "publication_date": "2025-01-18",
        "effective_date": "2025-01-18",
        "summary": (
            "[SAMPLE REFERENCE] Common-law financial centre Free Zone suited for FinTech, regulated "
            "financial services (DFSA), and holding structures. Regulated firms face DFSA AML/KYC obligations."
        ),
        "keywords": ("difc", "fintech", "dfsa", "holding", "regulated", "freezone", "payments"),
        "categories": ("licensing", "aml_kyc"),
    },
    {
        "source_key": "adgm_authority",
        "authority": "ADGM",
        "jurisdiction": "ADGM (Abu Dhabi Benchmark)",
        "title": "ADGM Registration Authority — Commercial & Tech Startup Licensing Comparison",
        "url": "https://www.adgm.com/setting-up",
        "publication_date": "2025-01-12",
        "effective_date": "2025-01-12",
        "summary": (
            "[SAMPLE REFERENCE] Abu Dhabi Global Market common-law benchmark included strictly for FinTech / "
            "holding-SPV comparisons alongside DIFC."
        ),
        "keywords": ("adgm", "fintech", "spv", "holding", "comparison"),
        "categories": ("licensing",),
    },
    {
        "source_key": "uae_fta_tax_portal",
        "authority": "UAE Federal Tax Authority",
        "jurisdiction": "UAE Federal",
        "title": "UAE Federal Tax Authority — Corporate Tax (9% / 0% QFZP) & VAT (5%) Guide",
        "url": "https://tax.gov.ae/en/taxes/corporate.tax",
        "publication_date": "2024-11-01",
        "effective_date": "2025-01-01",
        "summary": (
            "[SAMPLE REFERENCE] UAE Corporate Tax applies at 9% above AED 375,000 taxable income "
            "(subject to Qualifying Free Zone Person rules and Small Business Relief thresholds). "
            "Mandatory VAT registration threshold is AED 375,000 (voluntary AED 187,500). "
            "Corporate Tax return deadline is within 9 months from tax period end."
        ),
        "keywords": (
            "tax",
            "vat",
            "corporate",
            "qfzp",
            "compliance",
            "saas",
            "mainland",
            "freezone",
        ),
        "categories": ("tax", "vat", "deadlines"),
    },
    {
        "source_key": "uae_ministry_of_economy",
        "authority": "UAE Ministry of Economy",
        "jurisdiction": "UAE Federal",
        "title": "Ministry of Economy — Ultimate Beneficial Owner (UBO) & AML Compliance",
        "url": "https://www.moec.gov.ae/en/ultimate-beneficial-owner",
        "publication_date": "2024-10-01",
        "effective_date": "2024-10-01",
        "summary": (
            "[SAMPLE REFERENCE] Cabinet Resolution No. 109 of 2023 requires declaring Ultimate "
            "Beneficial Owners (>=25% ownership/control) within 60 days of licensing and maintaining "
            "partner/shareholder registers; goAML registration applies to DNFBPs."
        ),
        "keywords": ("ubo", "aml", "compliance", "shareholder", "founder", "dnfbp"),
        "categories": ("ubo", "aml_kyc", "deadlines"),
    },
    {
        "source_key": "uae_government_portal",
        "authority": "UAE Official Government Portal",
        "jurisdiction": "UAE Federal",
        "title": "UAE Official Government Portal — Starting a Business & Investor Visas",
        "url": "https://u.ae/en/information-and-services/business/starting-a-business",
        "publication_date": "2025-01-05",
        "effective_date": "2025-01-05",
        "summary": (
            "[SAMPLE REFERENCE] Federal business formation lifecycle covering initial approval, trade name "
            "reservation, MoA notarisation, Establishment Card, and UAE investor/employment visa sponsorship."
        ),
        "keywords": ("visa", "establishment", "moa", "federal", "business", "setup"),
        "categories": ("licensing", "deadlines"),
    },
]

_DATE_ISO_RE = re.compile(r"\b(20[2-3]\d-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01]))\b")
_AED_AMOUNT_RE = re.compile(r"\bAED\s*([0-9][0-9,]*(?:\.[0-9]+)?)\b", re.IGNORECASE)
_ACTIVITY_CODE_RE = re.compile(
    r"\b(?:ISIC4?\s*|Activity\s*(?:Code)?\s*[:#-]?\s*)(\d{4,7})\b", re.IGNORECASE
)
_HTML_TAG_RE = re.compile(r"<[^>]+>")


class ChangeCategory(StrEnum):
    """Supported Phase 8 regulatory change categories."""

    NO_CHANGE = "no_change"
    NEW_DOCUMENT = "new_document"
    LICENSING_REQUIREMENT = "licensing_requirement"
    FEE_CHANGE = "fee_change"
    ACTIVITY_CODE_CHANGE = "activity_code_change"
    TAX_CHANGE = "tax_change"
    VAT_CHANGE = "vat_change"
    UBO_CHANGE = "ubo_change"
    AML_KYC_CHANGE = "aml_kyc_change"
    NEW_DEADLINE = "new_deadline"


class ExtractedRegulatoryDocument(BaseModel):
    """Structured output returned by `regulatory_document_extraction`."""

    authority: str
    jurisdiction: str
    title: str
    source_url: str
    publication_date: str | None = None
    effective_date: str | None = None
    applicable_activities: list[str] = Field(default_factory=list)
    extracted_fees_aed: list[float] = Field(default_factory=list)
    activity_codes: list[str] = Field(default_factory=list)
    key_requirements: list[str] = Field(default_factory=list)
    deadlines_mentioned: list[str] = Field(default_factory=list)
    tax_or_vat_rules: list[str] = Field(default_factory=list)
    ubo_or_aml_rules: list[str] = Field(default_factory=list)
    supporting_excerpt: str = ""
    raw_text: str = ""
    trust_status: SourceTrustStatus = SourceTrustStatus.OFFICIAL_AUTHORITY
    is_sample_data: bool = False


class DiscoveryResult(BaseModel):
    """Third-party discovery reference strictly disallowed from substantiating legal claims."""

    title: str
    url: str
    snippet: str
    can_substantiate: bool = False
    trust_status: SourceTrustStatus = SourceTrustStatus.THIRD_PARTY_DISCOVERY_ONLY


class VerificationReport(BaseModel):
    """Result of strict Phase 8 citation & claim verification."""

    verified_citations: list[RegulatoryCitation] = Field(default_factory=list)
    unverified_claims: list[dict[str, Any]] = Field(default_factory=list)
    rejected_urls: list[str] = Field(default_factory=list)
    third_party_discovery_urls: list[str] = Field(default_factory=list)
    verification_passed: bool = True


class RegulatoryChangeDetectionResult(BaseModel):
    """Structured diff emitted by `regulatory_change_detection`."""

    source_key: str
    authority: str
    source_url: str
    changed: bool
    change_category: ChangeCategory = ChangeCategory.NO_CHANGE
    significance: str = "minor"
    requires_human_review: bool = False
    auto_modify_approved_payloads: bool = False
    previous_hash: str | None = None
    new_hash: str
    summary: str
    effective_date: str | None = None
    changed_fields: list[str] = Field(default_factory=list)


async def regulatory_search(
    *,
    query: str,
    jurisdictions: list[str],
    settings: Settings,
    circuit_breaker: CircuitBreaker,
    registry: OfficialRegulatorySourceRegistry | None = None,
    include_third_party_discovery: bool = False,
    timeout_seconds: float = 15.0,
    max_retries: int = 1,
    max_results: int = 8,
) -> tuple[list[RegulatoryCitation], list[DiscoveryResult], list[str], str]:
    """Execute Tavily domain-restricted official search (with honest sample reference fallback)."""
    reg = registry or OfficialRegulatorySourceRegistry(settings)
    allowed_domains = reg.get_allowed_domains()
    api_key = settings.TAVILY_API_KEY.get_secret_value().strip()
    retrieval_date = datetime.now(UTC).date().isoformat()

    if api_key:
        from tavily import AsyncTavilyClient

        async def _call_tavily() -> dict[str, Any]:
            client = AsyncTavilyClient(api_key=api_key)
            search_kwargs: dict[str, Any] = {
                "query": f"{query} {' '.join(jurisdictions)} UAE regulations",
                "search_depth": "advanced",
                "max_results": max_results,
            }
            if not include_third_party_discovery:
                search_kwargs["include_domains"] = allowed_domains
                search_kwargs["include_domains_mode"] = "restrict"
            res: dict[str, Any] = await client.search(**search_kwargs)
            return res

        payload = await execute_with_controls(
            _call_tavily,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            circuit_breaker=circuit_breaker,
            operation_name="tavily_regulatory_search",
        )
        citations: list[RegulatoryCitation] = []
        discovery: list[DiscoveryResult] = []
        rejected: list[str] = []

        for item in payload.get("results", []):
            url = str(item.get("url", "")).strip()
            snippet = str(item.get("content", "")).strip()
            title = str(item.get("title", "Official Regulation")).strip()
            trust, entry = reg.classify_source_url(url)
            if trust == SourceTrustStatus.OFFICIAL_AUTHORITY and entry is not None:
                citations.append(
                    RegulatoryCitation(
                        authority=entry.authority,
                        jurisdiction=entry.jurisdiction,
                        title=title,
                        url=url,
                        publication_date=item.get("published_date"),
                        effective_date=item.get("published_date"),
                        retrieval_date=retrieval_date,
                        summary=snippet[:500],
                        supporting_excerpt=snippet[:300],
                        evidence_reference=f"{entry.source_key}:{urlparse(url).path or '/'}",
                        trust_status=SourceTrustStatus.OFFICIAL_AUTHORITY.value,
                        verified=bool(title and snippet),
                        is_whitelisted_domain=True,
                        is_sample_data=False,
                    )
                )
            elif trust == SourceTrustStatus.THIRD_PARTY_DISCOVERY_ONLY:
                if include_third_party_discovery:
                    discovery.append(
                        DiscoveryResult(
                            title=title,
                            url=url,
                            snippet=snippet[:300],
                            can_substantiate=False,
                        )
                    )
                else:
                    rejected.append(url)
            elif url:
                rejected.append(url)

        return citations, discovery, rejected, "live_search"

    # Unconfigured Tavily key -> score curated official reference catalog cleanly
    q_tokens = {
        tok.lower() for tok in f"{query} {' '.join(jurisdictions)}".replace("/", " ").split() if tok
    }
    scored: list[tuple[int, dict[str, Any]]] = []
    for entry_dict in SAMPLE_REGULATORY_CATALOG:
        hits = sum(1 for kw in entry_dict["keywords"] if any(kw in t or t in kw for t in q_tokens))
        jur_hits = sum(2 for j in jurisdictions if j.lower() in entry_dict["jurisdiction"].lower())
        scored.append((hits + jur_hits, entry_dict))
    scored.sort(key=lambda pair: pair[0], reverse=True)

    sample_citations: list[RegulatoryCitation] = []
    for _, item in scored[:max_results]:
        trust, src = reg.classify_source_url(item["url"])
        if trust == SourceTrustStatus.OFFICIAL_AUTHORITY and src is not None:
            summary_txt = str(item["summary"]).strip()
            sample_citations.append(
                RegulatoryCitation(
                    authority=item["authority"],
                    jurisdiction=item["jurisdiction"],
                    title=item["title"],
                    url=item["url"],
                    publication_date=item["publication_date"],
                    effective_date=item["effective_date"],
                    retrieval_date=retrieval_date,
                    summary=summary_txt,
                    supporting_excerpt=summary_txt[:260],
                    evidence_reference=f"{item['source_key']}:{urlparse(item['url']).path or '/'}",
                    trust_status=SourceTrustStatus.OFFICIAL_AUTHORITY.value,
                    verified=True,
                    is_whitelisted_domain=True,
                    is_sample_data=True,
                )
            )
    return sample_citations, [], [], "sample_reference"


_MAX_REDIRECT_HOPS = 3


def _host_matches_domain(hostname: str, domain: str) -> bool:
    host_l = hostname.lower().rstrip(".")
    dom_l = domain.lower().rstrip(".")
    return bool(host_l and dom_l) and (host_l == dom_l or host_l.endswith(f".{dom_l}"))


def _is_ip_literal(hostname: str) -> bool:
    candidate = hostname.strip().strip("[]")
    if not candidate:
        return False
    try:
        ipaddress.ip_address(candidate)
    except ValueError:
        return False
    return True


def _is_forbidden_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        if _is_forbidden_ip(ip_obj.ipv4_mapped):
            return True
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


async def _validate_fetch_target(
    target_url: str,
    registry: OfficialRegulatorySourceRegistry,
    *,
    check_dns: bool,
) -> None:
    parsed = urlparse(target_url.strip())
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise ValueError("Only HTTPS URLs with a valid hostname are allowed.")
    if parsed.username or parsed.password:
        raise ValueError("Credentials in regulatory URLs are forbidden.")
    host = parsed.hostname.lower().rstrip(".")
    if _is_ip_literal(host):
        raise ValueError("IP literal hosts are forbidden.")
    allowed_domains = registry.get_allowed_domains()
    if not any(_host_matches_domain(host, dom) for dom in allowed_domains):
        raise ValueError("Hostname does not match official UAE domain allowlist.")
    trust, _ = registry.classify_source_url(target_url)
    if trust != SourceTrustStatus.OFFICIAL_AUTHORITY:
        raise ValueError("URL failed official UAE authority classification.")
    if check_dns:
        port = parsed.port or 443
        addrinfos = await asyncio.to_thread(
            socket.getaddrinfo,
            host,
            port,
            type=socket.SOCK_STREAM,
        )
        if not addrinfos:
            raise ValueError("Hostname failed DNS resolution.")
        for _, _, _, _, sockaddr in addrinfos:
            ip_raw = str(sockaddr[0]).split("%", 1)[0]
            ip_obj = ipaddress.ip_address(ip_raw)
            if _is_forbidden_ip(ip_obj):
                raise ValueError("Resolved IP address is private, loopback, or link-local.")


async def regulatory_page_fetch(
    *,
    url: str,
    settings: Settings,
    circuit_breaker: CircuitBreaker,
    registry: OfficialRegulatorySourceRegistry | None = None,
    timeout_seconds: float | None = None,
) -> dict[str, Any]:
    """Fetch full content ONLY from verified official HTTPS UAE regulatory URLs."""
    reg = registry or OfficialRegulatorySourceRegistry(settings)
    trust, entry = reg.classify_source_url(url)
    if (
        trust != SourceTrustStatus.OFFICIAL_AUTHORITY
        or entry is None
        or _is_ip_literal((urlparse(url.strip()).hostname or "").strip())
    ):
        return {
            "fetched": False,
            "url": url,
            "trust_status": trust.value,
            "error": "Blocked page fetch: only allowlisted official HTTPS UAE sources may be fetched.",
            "content": "",
            "is_sample_data": False,
        }

    timeout = timeout_seconds or settings.REGULATORY_FETCH_TIMEOUT_SECONDS
    api_key = settings.TAVILY_API_KEY.get_secret_value().strip()
    if api_key:
        from tavily import AsyncTavilyClient

        async def _tavily_extract() -> dict[str, Any]:
            client = AsyncTavilyClient(api_key=api_key)
            res: dict[str, Any] = await client.extract(
                urls=[url],
                extract_depth="advanced",
                format="markdown",
                timeout=timeout,
            )
            return res

        try:
            ext_payload = await execute_with_controls(
                _tavily_extract,
                timeout_seconds=timeout,
                max_retries=1,
                circuit_breaker=circuit_breaker,
                operation_name="tavily_regulatory_page_fetch",
            )
            results = ext_payload.get("results", [])
            if results:
                first = results[0]
                return {
                    "fetched": True,
                    "url": str(first.get("url", url)),
                    "authority": entry.authority,
                    "jurisdiction": entry.jurisdiction,
                    "title": str(first.get("title", entry.authority)),
                    "content": str(first.get("raw_content", "") or first.get("content", "")),
                    "trust_status": trust.value,
                    "is_sample_data": False,
                }
        except Exception as exc:
            logger.warning("tavily_extract_fallback", url=url, error=type(exc).__name__)

    # If live fetch is unavailable (offline/testing or no key), return matching official catalog entry if known
    for item in SAMPLE_REGULATORY_CATALOG:
        item_url = str(item["url"])
        item_host = (urlparse(item_url).hostname or "").lower()
        if item_url == url or _host_matches_domain(item_host, entry.domain):
            return {
                "fetched": True,
                "url": item["url"],
                "authority": item["authority"],
                "jurisdiction": item["jurisdiction"],
                "title": item["title"],
                "content": item["summary"],
                "publication_date": item["publication_date"],
                "effective_date": item["effective_date"],
                "trust_status": trust.value,
                "is_sample_data": True,
            }

    # Live HTTP GET fallback only in non-testing environments
    if not settings.is_testing:

        async def _http_get() -> str:
            current_url = url
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
                for hop in range(_MAX_REDIRECT_HOPS + 1):
                    await _validate_fetch_target(current_url, reg, check_dns=True)
                    resp = await client.get(current_url)
                    if resp.is_redirect:
                        if hop >= _MAX_REDIRECT_HOPS:
                            raise ValueError("Exceeded maximum redirect hops (3).")
                        location = resp.headers.get("location", "").strip()
                        if not location:
                            raise ValueError("Redirect response missing Location header.")
                        current_url = urljoin(str(resp.url), location)
                        continue
                    resp.raise_for_status()
                    return _HTML_TAG_RE.sub(" ", resp.text)
            raise ValueError("Exceeded maximum redirect hops (3).")

        try:
            clean_text = await execute_with_controls(
                _http_get,
                timeout_seconds=timeout,
                max_retries=0,
                circuit_breaker=circuit_breaker,
                operation_name="http_official_page_fetch",
            )
            return {
                "fetched": True,
                "url": url,
                "authority": entry.authority,
                "jurisdiction": entry.jurisdiction,
                "title": entry.authority,
                "content": " ".join(clean_text.split())[:12000],
                "trust_status": trust.value,
                "is_sample_data": False,
            }
        except Exception as exc:
            return {
                "fetched": False,
                "url": url,
                "authority": entry.authority,
                "jurisdiction": entry.jurisdiction,
                "trust_status": trust.value,
                "error": f"Fetch failed safely: {type(exc).__name__}",
                "content": "",
                "is_sample_data": False,
            }

    return {
        "fetched": True,
        "url": url,
        "authority": entry.authority,
        "jurisdiction": entry.jurisdiction,
        "title": f"{entry.authority} Official Portal",
        "content": entry.scope_note,
        "trust_status": trust.value,
        "is_sample_data": True,
    }


def regulatory_document_extraction(
    *,
    raw_text: str,
    source_url: str,
    title: str,
    authority: str | None = None,
    jurisdiction: str | None = None,
    publication_date: str | None = None,
    effective_date: str | None = None,
    is_sample_data: bool = False,
    registry: OfficialRegulatorySourceRegistry | None = None,
) -> ExtractedRegulatoryDocument:
    """Extract dates, fees, activity codes, deadlines, and compliance claims cleanly."""
    reg = registry or OfficialRegulatorySourceRegistry()
    trust, entry = reg.classify_source_url(source_url)
    resolved_authority = authority or (entry.authority if entry else "Unverified Source")
    resolved_jur = jurisdiction or (entry.jurisdiction if entry else "Unknown")

    dates_found = _DATE_ISO_RE.findall(raw_text or "")
    pub_date = publication_date or (dates_found[0] if dates_found else None)
    eff_date = effective_date or (dates_found[-1] if dates_found else pub_date)

    fee_matches = _AED_AMOUNT_RE.findall(raw_text or "")
    fees: list[float] = []
    for raw_num in fee_matches:
        try:
            fees.append(float(raw_num.replace(",", "")))
        except ValueError:
            continue

    codes = list(
        dict.fromkeys(
            c
            for c in _ACTIVITY_CODE_RE.findall(raw_text or "")
            if c not in {"2023", "2024", "2025", "2026"}
        )
    )

    sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+", " ".join((raw_text or "").split()))
        if s.strip()
    ]
    key_reqs: list[str] = []
    deadlines: list[str] = []
    tax_rules: list[str] = []
    ubo_aml_rules: list[str] = []

    for sent in sentences:
        low = sent.lower()
        if any(k in low for k in ("tax", "vat", "qfzp", "small business relief")):
            tax_rules.append(sent)
        if any(k in low for k in ("ubo", "beneficial owner", "aml", "kyc", "goaml", "dnfbp")):
            ubo_aml_rules.append(sent)
        if any(k in low for k in ("deadline", "within", "months", "days", "annual")):
            deadlines.append(sent)
        if any(
            k in low
            for k in (
                "require",
                "mandatory",
                "permit",
                "approval",
                "licence",
                "license",
                "ownership",
                "audit",
            )
        ):
            key_reqs.append(sent)

    activities: list[str] = list(entry.applicable_sectors) if entry else []
    excerpt = " ".join(sentences[:2])[:320] if sentences else (raw_text or "")[:320]

    return ExtractedRegulatoryDocument(
        authority=resolved_authority,
        jurisdiction=resolved_jur,
        title=title,
        source_url=source_url,
        publication_date=pub_date,
        effective_date=eff_date,
        applicable_activities=activities,
        extracted_fees_aed=fees,
        activity_codes=codes,
        key_requirements=key_reqs[:8],
        deadlines_mentioned=deadlines[:5],
        tax_or_vat_rules=tax_rules[:5],
        ubo_or_aml_rules=ubo_aml_rules[:5],
        supporting_excerpt=excerpt,
        raw_text=raw_text,
        trust_status=trust,
        is_sample_data=is_sample_data,
    )


def regulatory_source_verification(
    *,
    citations: list[RegulatoryCitation],
    claims: list[dict[str, Any]] | None = None,
    registry: OfficialRegulatorySourceRegistry | None = None,
) -> VerificationReport:
    """Verify official domain status & Phase 8 mandatory citation fields; exclude unverified claims."""
    reg = registry or OfficialRegulatorySourceRegistry()
    verified: list[RegulatoryCitation] = []
    unverified_claims: list[dict[str, Any]] = []
    rejected_urls: list[str] = []
    third_party_urls: list[str] = []
    verified_url_set: set[str] = set()

    for cit in citations:
        trust, entry = reg.classify_source_url(cit.url)
        excerpt = (cit.supporting_excerpt or cit.summary or "").strip()
        has_required_fields = bool(
            cit.title.strip() and cit.authority.strip() and cit.retrieval_date.strip() and excerpt
        )
        if (
            trust == SourceTrustStatus.OFFICIAL_AUTHORITY
            and entry is not None
            and has_required_fields
        ):
            updated = cit.model_copy(
                update={
                    "authority": entry.authority
                    if cit.authority == "UAE Authority"
                    else cit.authority,
                    "supporting_excerpt": excerpt,
                    "evidence_reference": cit.evidence_reference or f"{entry.source_key}",
                    "trust_status": SourceTrustStatus.OFFICIAL_AUTHORITY.value,
                    "verified": True,
                    "is_whitelisted_domain": True,
                }
            )
            verified.append(updated)
            verified_url_set.add(updated.url)
        elif trust == SourceTrustStatus.THIRD_PARTY_DISCOVERY_ONLY:
            third_party_urls.append(cit.url)
            unverified_claims.append(
                {
                    "claim": cit.summary or cit.title,
                    "source_url": cit.url,
                    "status": "unverified",
                    "excluded_from_recommendations": True,
                    "reason": "Third-party source may be used for discovery only, never to substantiate regulatory claims.",
                }
            )
        else:
            rejected_urls.append(cit.url)
            unverified_claims.append(
                {
                    "claim": cit.summary or cit.title,
                    "source_url": cit.url,
                    "status": "unverified",
                    "excluded_from_recommendations": True,
                    "reason": "Invalid URL, untrusted domain, or missing mandatory citation fields.",
                }
            )

    for claim in claims or []:
        c_url = str(claim.get("source_url", "")).strip()
        c_excerpt = str(claim.get("supporting_excerpt", "")).strip()
        c_text = str(claim.get("claim", "")).strip()
        trust, _ = reg.classify_source_url(c_url)
        if (
            trust != SourceTrustStatus.OFFICIAL_AUTHORITY
            or not c_excerpt
            or (c_url not in verified_url_set and not claim.get("source_title"))
        ):
            unverified_claims.append(
                {
                    "claim": c_text or "Unspecified regulatory claim",
                    "source_url": c_url or None,
                    "status": "unverified",
                    "excluded_from_recommendations": True,
                    "reason": "Claim lacks verified official UAE authority URL or supporting excerpt.",
                }
            )

    return VerificationReport(
        verified_citations=verified,
        unverified_claims=unverified_claims,
        rejected_urls=list(dict.fromkeys(rejected_urls)),
        third_party_discovery_urls=list(dict.fromkeys(third_party_urls)),
        verification_passed=bool(verified) and not rejected_urls,
    )


def regulatory_change_detection(
    *,
    source_key: str,
    authority: str,
    source_url: str,
    new_text: str,
    previous_hash: str | None = None,
    previous_text: str | None = None,
    effective_date: str | None = None,
) -> RegulatoryChangeDetectionResult:
    """Compare snapshot hashes and classify regulatory changes across statutory domains."""
    new_hash = compute_content_hash(new_text)
    if previous_hash is not None and previous_hash == new_hash:
        return RegulatoryChangeDetectionResult(
            source_key=source_key,
            authority=authority,
            source_url=source_url,
            changed=False,
            change_category=ChangeCategory.NO_CHANGE,
            significance="none",
            requires_human_review=False,
            auto_modify_approved_payloads=False,
            previous_hash=previous_hash,
            new_hash=new_hash,
            summary="No content change detected since last verification.",
            effective_date=effective_date,
        )

    low_new = (new_text or "").lower()
    low_prev = (previous_text or "").lower()
    changed_fields: list[str] = []

    if previous_hash is None:
        category = ChangeCategory.NEW_DOCUMENT
        changed_fields.append("initial_baseline")
    else:
        prev_fees = set(_AED_AMOUNT_RE.findall(previous_text or ""))
        new_fees = set(_AED_AMOUNT_RE.findall(new_text or ""))
        prev_codes = set(_ACTIVITY_CODE_RE.findall(previous_text or ""))
        new_codes = set(_ACTIVITY_CODE_RE.findall(new_text or ""))

        if new_fees != prev_fees or ("fee" in low_new and low_new != low_prev and "aed" in low_new):
            category = ChangeCategory.FEE_CHANGE
            changed_fields.append("fees_aed")
        elif new_codes != prev_codes or (
            "activity code" in low_new and "activity code" not in low_prev
        ):
            category = ChangeCategory.ACTIVITY_CODE_CHANGE
            changed_fields.append("activity_codes")
        elif "vat" in low_new and low_new != low_prev and "vat" in low_new:
            category = ChangeCategory.VAT_CHANGE
            changed_fields.append("vat_rules")
        elif any(k in low_new for k in ("corporate tax", "qfzp", "small business relief")):
            category = ChangeCategory.TAX_CHANGE
            changed_fields.append("corporate_tax")
        elif any(k in low_new for k in ("ubo", "beneficial owner", "109/2023")):
            category = ChangeCategory.UBO_CHANGE
            changed_fields.append("ubo_requirements")
        elif any(k in low_new for k in ("aml", "kyc", "goaml", "dnfbp")):
            category = ChangeCategory.AML_KYC_CHANGE
            changed_fields.append("aml_kyc_rules")
        elif any(k in low_new for k in ("deadline", "filing date", "due date", "within 60 days")):
            category = ChangeCategory.NEW_DEADLINE
            changed_fields.append("compliance_deadlines")
        else:
            category = ChangeCategory.LICENSING_REQUIREMENT
            changed_fields.append("licensing_requirements")

    significant = category != ChangeCategory.NEW_DOCUMENT
    summary = (
        f"Detected {category.value} on {authority} ({source_url}); "
        "requires review before applying to active workspaces (approved payloads untouched)."
        if significant
        else f"Indexed baseline official document for {authority} ({source_url})."
    )

    return RegulatoryChangeDetectionResult(
        source_key=source_key,
        authority=authority,
        source_url=source_url,
        changed=True,
        change_category=category,
        significance="major" if significant else "baseline",
        requires_human_review=significant,
        auto_modify_approved_payloads=False,
        previous_hash=previous_hash,
        new_hash=new_hash,
        summary=summary,
        effective_date=effective_date,
        changed_fields=changed_fields,
    )
