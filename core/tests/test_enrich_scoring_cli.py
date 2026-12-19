"""Test tác động của làm giàu lên điểm F04 và lệnh CLI `python -m phonghoa_core.enrich`."""

import json
from pathlib import Path

from phonghoa_core.enrich import (
    EnrichmentReport,
    ProviderResult,
    external_confirmations,
    score_with_enrichment,
)
from phonghoa_core.enrich.__main__ import main
from phonghoa_core.ioc import IocType, normalize
from phonghoa_core.scoring import ScoreInput, score

FIXTURES = str(Path(__file__).parent / "fixtures" / "enrich")
IP = normalize("45.137.21.9")
BASE = ScoreInput(ioc_type=IocType.IPV4, reliability=0.8, confirmations=1, days_since_last_seen=2)


def report(vt_malicious=None, abuse=None) -> EnrichmentReport:
    results = []
    if vt_malicious is not None:
        results.append(ProviderResult("virustotal", "ok", {"malicious": vt_malicious}))
    if abuse is not None:
        results.append(ProviderResult("abuseipdb", "ok", {"confidence": abuse}))
    return EnrichmentReport(IP, "TLP:CLEAR", tuple(results))


def test_no_external_confirmation_keeps_original_score():
    assert score_with_enrichment(BASE, report(vt_malicious=2, abuse=74)) == score(BASE)


def test_external_confirmations_raise_score_and_are_explained():
    enriched = score_with_enrichment(BASE, report(vt_malicious=12, abuse=87))
    assert external_confirmations(report(vt_malicious=12, abuse=87)) == ("VirusTotal", "AbuseIPDB")
    assert enriched.score > score(BASE).score
    assert "2 xác nhận từ làm giàu: VirusTotal, AbuseIPDB" in enriched.reason


def test_ioc_unknown_to_feeds_scores_from_enrichment_only():
    unknown = ScoreInput(ioc_type=IocType.IPV4, reliability=0, confirmations=0, days_since_last_seen=0)
    assert score(unknown).score == 0
    assert score_with_enrichment(unknown, report(vt_malicious=12)).score == 30  # 100 × 0.6 × (1 − e^−0.7)


def test_allowlisted_ioc_stays_zero_and_failed_providers_do_not_count():
    allowlisted = ScoreInput(IocType.IPV4, 0.8, 1, 0, allowlisted=True)
    assert score_with_enrichment(allowlisted, report(vt_malicious=50)).score == 0
    failed = EnrichmentReport(IP, "TLP:CLEAR", (ProviderResult("virustotal", "error", {"malicious": 50}),))
    assert external_confirmations(failed) == ()


def test_cli_text_output_on_fixtures(capsys):
    assert main(["45.137.21[.]9", "--fixtures", FIXTURES]) == 0
    out = capsys.readouterr().out
    assert out.startswith("IOC: 45[.]137[.]21[.]9 (ipv4) · TLP:CLEAR")
    for label in ("WHOIS/RDAP", "GeoIP/ASN", "VirusTotal", "AbuseIPDB", "Shodan"):
        assert label in out
    assert "ports=[22, 443, 8080]" in out
    assert "Tác động điểm F04: +2 nguồn xác nhận (VirusTotal, AbuseIPDB)" in out


def test_cli_json_output_and_tlp_block(capsys):
    assert main(["evil[.]example", "--tlp", "tlp:amber", "--fixtures", FIXTURES, "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["tlp"] == "TLP:AMBER"
    assert {item["status"] for item in data["results"]} == {"blocked_tlp"}


def test_cli_without_live_flag_makes_no_network_call(capsys, monkeypatch, tmp_path):
    monkeypatch.delenv("PHONGHOA_ENRICH_LIVE", raising=False)
    assert main(["45.137.21.9", "--db", str(tmp_path / "c.sqlite")]) == 0
    out = capsys.readouterr().out
    assert "ok " not in out and "disabled" in out


def test_cli_rejects_invalid_and_private_ioc(capsys):
    assert main(["not an ioc"]) == 2
    assert main(["192.168.1.10"]) == 2
    assert "Lỗi" in capsys.readouterr().err
