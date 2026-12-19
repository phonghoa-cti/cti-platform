"""Test parse/build của 5 provider trên fixture GIẢ LẬP trong tests/fixtures/enrich/."""

import base64
import json
from pathlib import Path

import pytest

from phonghoa_core.enrich import PROVIDERS
from phonghoa_core.ioc import normalize

FIXTURES = Path(__file__).parent / "fixtures" / "enrich"
BY_NAME = {item.name: item for item in PROVIDERS}
IP = normalize("45.137.21.9")


def parse(provider: str, fixture: str) -> dict:
    return BY_NAME[provider].parse(json.loads((FIXTURES / fixture).read_text(encoding="utf-8")))


def test_all_fixtures_are_marked_as_simulated():
    files = sorted(FIXTURES.glob("*.json"))
    assert len(files) >= 7
    for path in files:
        assert "GIẢ LẬP" in json.loads(path.read_text(encoding="utf-8"))["_note"], path.name


def test_rdap_domain_gives_registration_dates_and_registrar():
    data = parse("rdap", "rdap_domain.json")
    assert data["registered"] == "2026-12-01T03:15:00Z"
    assert data["expires"] == "2027-12-01T03:15:00Z"
    assert data["registrar"] == "Synthetic Registrar Ltd"
    assert data["registrant"] == "REDACTED"  # không có vCard thì dùng handle


def test_rdap_ip_gives_network_owner_and_country():
    data = parse("rdap", "rdap_ipv4.json")
    assert data["network"] == "SYNTHETIC-NET"
    assert data["country"] == "NL"
    assert data["registrant"] == "Synthetic Hosting B.V."
    assert data["range"] == "45.137.20.0 - 45.137.23.255"


def test_rdap_urls_need_no_key():
    assert BY_NAME["rdap"].key_env is None
    assert (
        BY_NAME["rdap"].build(normalize("evil[.]example"), None)[0] == "https://rdap.org/domain/evil.example"
    )
    assert BY_NAME["rdap"].build(IP, None)[0] == "https://rdap.org/ip/45.137.21.9"


def test_geoip_gives_country_and_asn_with_token_in_header():
    assert parse("geoip", "geoip_ipv4.json") == {
        "country": "NL",
        "country_name": "Netherlands",
        "asn": "AS64512",
        "as_name": "Synthetic Hosting B.V.",
        "as_domain": "synthetic-hosting.example",
    }
    url, headers = BY_NAME["geoip"].build(IP, "tok")
    assert "tok" not in url and headers["Authorization"] == "Bearer tok"


def test_virustotal_counts_malicious_engines():
    data = parse("virustotal", "virustotal_ipv4.json")
    assert (data["malicious"], data["suspicious"], data["engines"]) == (12, 2, 94)
    assert data["last_analysis"] == "2026-12-17"


@pytest.mark.parametrize(
    ("raw", "path"),
    [
        ("45.137.21.9", "ip_addresses/45.137.21.9"),
        ("evil.example", "domains/evil.example"),
        ("a" * 64, "files/" + "a" * 64),
    ],
)
def test_virustotal_endpoint_per_ioc_type(raw, path):
    url, headers = BY_NAME["virustotal"].build(normalize(raw), "k")
    assert url == f"https://www.virustotal.com/api/v3/{path}"
    assert headers == {"x-apikey": "k"}


def test_virustotal_url_id_is_unpadded_base64url():
    ioc = normalize("hxxp://evil[.]example/login")
    url, _ = BY_NAME["virustotal"].build(ioc, "k")
    ident = url.rsplit("/", 1)[1]
    assert "=" not in ident
    assert base64.urlsafe_b64decode(ident + "=" * (-len(ident) % 4)).decode() == ioc.value


def test_abuseipdb_parses_confidence_and_sends_key_header():
    data = parse("abuseipdb", "abuseipdb_ipv4.json")
    assert (data["confidence"], data["reports"], data["country"]) == (87, 143, "NL")
    assert "tor" not in data  # False bị lược cho gọn
    url, headers = BY_NAME["abuseipdb"].build(IP, "k")
    assert url == "https://api.abuseipdb.com/api/v2/check?ipAddress=45.137.21.9&maxAgeInDays=90"
    assert headers["Key"] == "k"


def test_shodan_lists_open_ports_sorted():
    data = parse("shodan", "shodan_ipv4.json")
    assert data["ports"] == [22, 443, 8080]
    assert data["vulns"] == ["CVE-2023-48795"]
    assert "os" not in data


def test_malformed_payload_raises_for_engine_to_report():
    with pytest.raises(KeyError):
        BY_NAME["virustotal"].parse({"error": {"code": "NotFoundError"}})
