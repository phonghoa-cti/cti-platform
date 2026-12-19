"""F03 — Làm giàu IOC: WHOIS/RDAP, GeoIP/ASN, VirusTotal, AbuseIPDB, Shodan.

Dùng nhanh (mặc định không gọi mạng thật, xem engine.py):
    enricher = Enricher(EnrichStore("enrich.sqlite"))
    report = enricher.enrich(normalize("45.137.21.9"), tlp="TLP:CLEAR")
CLI: `python -m phonghoa_core.enrich <ioc>`. Đặc tả: docs/specs/F03-lam-giau.md.
"""

from phonghoa_core.enrich.engine import (
    SHAREABLE_TLPS,
    Enricher,
    EnrichmentReport,
    EnrichStore,
    HttpRequest,
    ProviderResult,
    fixture_fetch,
    live_fetch,
)
from phonghoa_core.enrich.providers import PROVIDERS, Provider
from phonghoa_core.enrich.scoring import external_confirmations, score_with_enrichment

__all__ = [
    "PROVIDERS",
    "SHAREABLE_TLPS",
    "EnrichStore",
    "Enricher",
    "EnrichmentReport",
    "HttpRequest",
    "Provider",
    "ProviderResult",
    "external_confirmations",
    "fixture_fetch",
    "live_fetch",
    "score_with_enrichment",
]
