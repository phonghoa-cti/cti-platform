"""Test tùy chọn làm giàu F03 khi tra cứu IOC (LookupService.lookup_enriched)."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from phonghoa_core import Ioc, IocType
from phonghoa_core.enrich import PROVIDERS, Enricher, EnrichmentReport, EnrichStore, ProviderResult
from portal_api.ioc_lookup import LookupRecord, LookupService, SourceFact

NOW = datetime(2026, 12, 19, tzinfo=UTC)
IP = Ioc(IocType.IPV4, "45.137.21.9")
GREEN = SourceFact(
    "alpha", "Synthetic Alpha", 0.8, NOW - timedelta(days=3), NOW - timedelta(days=1), "TLP:GREEN"
)
AMBER = replace(GREEN, source_id="amber", name="Synthetic Amber", tlp="TLP:AMBER")
IT = frozenset({"it"})
ANALYST = frozenset({"analyst"})


def record(*sources, tlp="TLP:GREEN") -> LookupRecord:
    return LookupRecord(ioc=IP, record_tlp=tlp, sources=sources, related=(), assets=(), as_of=NOW)


class Port:
    """Port giả: lọc theo TLP như adapter thật; `fail_all_tlps` mô phỏng lỗi khi hỏi mọi TLP."""

    def __init__(self, rec: LookupRecord | None, fail_all_tlps: bool = False) -> None:
        self.rec = rec
        self.fail_all_tlps = fail_all_tlps

    def lookup(self, ioc: Ioc, allowed_tlps: frozenset[str]) -> LookupRecord | None:
        if self.fail_all_tlps and "TLP:RED" in allowed_tlps:
            raise TimeoutError("synthetic")
        return self.rec


class SpyEnricher:
    def __init__(self, vt_malicious: int = 0) -> None:
        self.calls: list[tuple[Ioc, str]] = []
        self.vt_malicious = vt_malicious

    def enrich(self, ioc: Ioc, tlp: str) -> EnrichmentReport:
        self.calls.append((ioc, tlp))
        result = ProviderResult("virustotal", "ok", {"malicious": self.vt_malicious})
        return EnrichmentReport(ioc, tlp, (result,))


def test_without_enricher_result_is_plain_lookup():
    service = LookupService(Port(record(GREEN)))
    enriched = service.lookup_enriched("45.137.21.9", IT)
    assert enriched.response == service.lookup("45.137.21.9", IT)
    assert (enriched.enrichment, enriched.enriched_score) == (None, None)


def test_found_green_ioc_is_enriched_and_score_matches_when_no_confirmation():
    spy = SpyEnricher(vt_malicious=0)
    enriched = LookupService(Port(record(GREEN)), enricher=spy).lookup_enriched("45.137.21[.]9", IT)
    assert spy.calls == [(IP, "TLP:GREEN")]
    assert enriched.response.state == "found"
    assert enriched.enriched_score.score == enriched.response.score.value


def test_external_confirmation_raises_enriched_score_only():
    enriched = LookupService(Port(record(GREEN)), enricher=SpyEnricher(vt_malicious=12)).lookup_enriched(
        "45.137.21.9", IT
    )
    assert enriched.enriched_score.score > enriched.response.score.value
    assert "VirusTotal" in enriched.enriched_score.reason


def test_amber_record_hidden_from_it_is_still_never_sent_out():
    fetched: list = []
    enricher = Enricher(
        EnrichStore(":memory:"),
        fetch=lambda request: fetched.append(request) or (200, b"{}"),
        env={"VIRUSTOTAL_API_KEY": "k"},
    )
    service = LookupService(Port(record(AMBER, tlp="TLP:AMBER")), enricher=enricher)
    enriched = service.lookup_enriched("45.137.21.9", IT)
    assert enriched.response.state == "not_found"  # IT không được thấy bản ghi AMBER
    assert {item.status for item in enriched.enrichment.results} == {"blocked_tlp"}
    assert len(enriched.enrichment.results) == len([p for p in PROVIDERS if IocType.IPV4 in p.ioc_types])
    assert fetched == []


def test_any_amber_source_on_the_ioc_blocks_enrichment():
    spy = SpyEnricher()
    LookupService(Port(record(GREEN, AMBER)), enricher=spy).lookup_enriched("45.137.21.9", ANALYST)
    assert spy.calls == [(IP, "TLP:AMBER")]


def test_unknown_ioc_is_enriched_as_clear():
    spy = SpyEnricher()
    enriched = LookupService(Port(None), enricher=spy).lookup_enriched("45.137.21.9", IT)
    assert enriched.response.state == "not_found"
    assert spy.calls == [(IP, "TLP:CLEAR")]
    assert enriched.enriched_score is None


def test_allowlisted_ioc_is_not_enriched():
    spy = SpyEnricher()
    enriched = LookupService(Port(None), enricher=spy).lookup_enriched("8.8.8.8", IT)
    assert enriched.response.state == "allowlisted"
    assert spy.calls == []


def test_unknown_sensitivity_fails_closed_to_red():
    spy = SpyEnricher()
    LookupService(Port(record(GREEN), fail_all_tlps=True), enricher=spy).lookup_enriched("45.137.21.9", IT)
    assert spy.calls == [(IP, "TLP:RED")]
