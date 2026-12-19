"""Test route khối "Làm giàu" W02 (F03), offline: fixture GIẢ LẬP của B37, không gọi mạng."""

from __future__ import annotations

import functools
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from phonghoa_core import Ioc, IocType
from phonghoa_core.enrich import Enricher, engine, fixture_fetch
from portal_api import enrichment_api
from portal_api.app import create_app
from portal_api.auth import AccessJwtVerifier
from portal_api.ioc_lookup import LookupRecord, SourceFact
from portal_api.tests import test_w02_ioc_api as w02_test_api
from portal_api.tests.test_w02_ioc_api import LocalJwksClient, _auth, _settings

ENRICH_FIXTURES = Path(__file__).parents[2] / "core" / "tests" / "fixtures" / "enrich"
NOW = datetime(2026, 12, 19, tzinfo=UTC)
IP = Ioc(IocType.IPV4, "45.137.21.9")
KEYS = ("IPINFO_TOKEN", "VIRUSTOTAL_API_KEY", "ABUSEIPDB_API_KEY", "SHODAN_API_KEY")


@pytest.fixture(scope="session")
def rsa_keys():
    return w02_test_api.rsa_keys.__wrapped__()


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in (*KEYS, "PHONGHOA_ENRICH_DB", "PHONGHOA_ENRICH_LIVE"):
        monkeypatch.delenv(name, raising=False)


def _record(tlp: str = "TLP:GREEN") -> LookupRecord:
    source = SourceFact(
        "alpha", "Synthetic Alpha", 0.8, NOW - timedelta(days=3), NOW - timedelta(days=1), tlp
    )
    return LookupRecord(ioc=IP, record_tlp=tlp, sources=(source,), related=(), assets=(), as_of=NOW)


class _Port:
    def __init__(self, record: LookupRecord | None) -> None:
        self.record = record

    def lookup(self, ioc: Ioc, allowed_tlps: frozenset[str]) -> LookupRecord | None:
        return self.record if self.record is not None and self.record.ioc == ioc else None


def _client(tmp_path, rsa_keys, *, record: LookupRecord | None = None, port=True):
    _, jwk = rsa_keys
    settings = _settings(tmp_path)
    app = create_app(
        settings,
        object(),
        verifier=AccessJwtVerifier(settings, jwks_client=LocalJwksClient(jwk)),
        lookup_port=_Port(record) if port else None,
    )
    return TestClient(app, raise_server_exceptions=False)


def _get(client, rsa_keys, value="45.137.21.9", subject="it-sub"):
    private_key, _ = rsa_keys
    return client.get("/api/ioc/enrichment", params={"value": value}, headers=_auth(private_key, subject))


def _enable(monkeypatch, tmp_path, *, fetched: list | None = None, keys=KEYS, fixtures=None):
    """Bật làm giàu với phản hồi mẫu thay cho mạng thật; ``fetched`` ghi lại mọi lượt gọi ra ngoài."""
    monkeypatch.setenv("PHONGHOA_ENRICH_DB", str(tmp_path / "enrich.sqlite"))
    monkeypatch.setenv("PHONGHOA_ENRICH_LIVE", "1")  # fetch bị thay bên dưới nên không gọi mạng thật
    for name in keys:
        monkeypatch.setenv(name, "synthetic-key")
    fixtures = fixtures or fixture_fetch(ENRICH_FIXTURES)

    def fetch(request):
        if fetched is not None:
            fetched.append(request.provider)
        return fixtures(request)

    monkeypatch.setattr(enrichment_api, "Enricher", functools.partial(Enricher, fetch=fetch))


def test_not_configured_is_disabled_not_an_error(tmp_path, rsa_keys):
    response = _get(_client(tmp_path, rsa_keys, record=_record()), rsa_keys)

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["vary"] == "Cf-Access-Jwt-Assertion"
    body = response.json()
    assert (body["status"], body["providers"], body["score"]) == ("disabled", [], None)
    assert body["ioc"]["display"] == "45[.]137[.]21[.]9"


def test_providers_without_keys_or_live_flag_report_disabled(tmp_path, rsa_keys, monkeypatch):
    monkeypatch.setenv("PHONGHOA_ENRICH_DB", str(tmp_path / "enrich.sqlite"))
    body = _get(_client(tmp_path, rsa_keys, record=_record()), rsa_keys).json()

    assert body["status"] == "disabled"
    assert {item["provider"] for item in body["providers"]} == {
        "rdap",
        "geoip",
        "virustotal",
        "abuseipdb",
        "shodan",
    }
    assert all(item["status"] == "disabled" for item in body["providers"])


def test_enriched_providers_confirmations_and_score(tmp_path, rsa_keys, monkeypatch):
    _enable(monkeypatch, tmp_path)
    client = _client(tmp_path, rsa_keys, record=_record())
    private_key, _ = rsa_keys
    lookup = client.get(
        "/api/ioc", params={"value": "45.137.21.9"}, headers=_auth(private_key, "it-sub")
    ).json()

    body = _get(client, rsa_keys).json()

    assert body["status"] == "ok"
    virustotal = next(item for item in body["providers"] if item["provider"] == "virustotal")
    assert (virustotal["label"], virustotal["status"]) == ("VirusTotal", "ok")
    assert {"key": "malicious", "value": "12"} in virustotal["facts"]
    shodan = next(item for item in body["providers"] if item["provider"] == "shodan")
    assert {"key": "ports", "value": "22, 443, 8080"} in shodan["facts"]
    assert body["confirmations"] == ["VirusTotal", "AbuseIPDB"]
    assert body["score"]["value"] > lookup["score"]["value"]
    assert "xác nhận từ làm giàu" in body["score"]["reason"]
    assert _get(client, rsa_keys).json()["providers"][0]["cached"] is True


@pytest.mark.parametrize("subject", ["it-sub", "analyst-sub"])
def test_hidden_amber_record_is_never_sent_and_level_is_not_named(tmp_path, rsa_keys, monkeypatch, subject):
    fetched: list[str] = []
    _enable(monkeypatch, tmp_path, fetched=fetched)

    response = _get(_client(tmp_path, rsa_keys, record=_record("TLP:AMBER")), rsa_keys, subject=subject)

    assert response.status_code == 200
    assert fetched == []
    body = response.json()
    assert body["confirmations"] == []
    assert (body["score"] is None) is (subject == "it-sub")  # IT không thấy bản ghi AMBER
    assert "AMBER" not in response.text and "RED" not in response.text
    # Analyst/admin vẫn thấy lý do; vai IT nhận câu trung tính (xem test so phản hồi giống hệt bên dưới).
    expected = "blocked_tlp" if subject == "analyst-sub" else "not_found"
    assert {item["status"] for item in body["providers"]} == {expected}
    assert ("TLP" in response.text) is (subject == "analyst-sub")


def _not_found(request):
    return 404, b""


def _mixed_record() -> LookupRecord:
    """Một nguồn GREEN (IT thấy) và một nguồn AMBER (IT không thấy) cho cùng IOC."""
    green = _record("TLP:GREEN")
    amber = replace(green.sources[0], source_id="secret", name="Secret Amber Feed", tlp="TLP:AMBER")
    return replace(green, sources=(*green.sources, amber))


@pytest.mark.parametrize(
    "keys",
    [KEYS, ("VIRUSTOTAL_API_KEY",), None],
    ids=["all-keys", "some-keys", "not-live"],
)
@pytest.mark.parametrize(
    ("blocked", "plain"),
    [(_record("TLP:AMBER"), None), (_mixed_record(), _record("TLP:GREEN"))],
    ids=["hidden-only", "hidden-and-visible"],
)
def test_it_cannot_tell_tlp_blocked_from_no_enrichment_data(
    tmp_path, rsa_keys, monkeypatch, keys, blocked, plain
):
    if keys is None:
        monkeypatch.setenv("PHONGHOA_ENRICH_DB", str(tmp_path / "enrich.sqlite"))
    else:
        _enable(monkeypatch, tmp_path, keys=keys, fixtures=_not_found)

    hidden = _get(_client(tmp_path / "a", rsa_keys, record=blocked), rsa_keys)
    no_data = _get(_client(tmp_path / "b", rsa_keys, record=plain), rsa_keys)

    assert (hidden.status_code, hidden.content) == (no_data.status_code, no_data.content)
    analyst = _get(_client(tmp_path / "c", rsa_keys, record=blocked), rsa_keys, subject="analyst-sub").json()
    assert {item["status"] for item in analyst["providers"]} == {"blocked_tlp"}


def _rate_limited(request):
    return 429, b""


@pytest.mark.parametrize("keys", [KEYS, ("VIRUSTOTAL_API_KEY",)], ids=["all-keys", "some-keys"])
@pytest.mark.parametrize(
    ("blocked", "plain"),
    [(_record("TLP:AMBER"), None), (_mixed_record(), _record("TLP:GREEN"))],
    ids=["hidden-only", "hidden-and-visible"],
)
@pytest.mark.parametrize(("fixtures", "reason"), [(_not_found, "not_found"), (_rate_limited, "rate_limited")])
def test_it_cannot_tell_tlp_blocked_from_no_data_cache_or_quota(
    tmp_path, rsa_keys, monkeypatch, keys, blocked, plain, fixtures, reason
):
    """B48: lần tra sau (nhãn "từ cache") và IOC thường hết hạn mức cũng phải giống hệt IOC bị chặn TLP."""
    monkeypatch.setattr(engine, "BACKOFF_SECONDS", 0)
    fetched: list[str] = []
    _enable(monkeypatch, tmp_path, keys=keys, fixtures=fixtures, fetched=fetched)
    hidden_client = _client(tmp_path / "a", rsa_keys, record=blocked)
    plain_client = _client(tmp_path / "b", rsa_keys, record=plain)

    rounds = []
    for _ in range(2):
        rounds.append((_get(hidden_client, rsa_keys), _get(plain_client, rsa_keys)))
        rounds[-1] += (len(fetched),)

    for hidden, no_data, _ in rounds:
        assert (hidden.status_code, hidden.content) == (no_data.status_code, no_data.content)
    if reason == "not_found":
        assert rounds[0][2] > 0 and rounds[1][2] == rounds[0][2]  # lần 2 IOC thường thật sự đọc cache
    analyst = _get(plain_client, rsa_keys, subject="analyst-sub").json()["providers"]
    assert reason in {item["status"] for item in analyst}  # analyst vẫn thấy lý do thật
    hidden = _get(hidden_client, rsa_keys, subject="analyst-sub").json()["providers"]
    assert {item["status"] for item in hidden} == {"blocked_tlp"}


def test_allowlisted_ioc_is_not_enriched(tmp_path, rsa_keys, monkeypatch):
    fetched: list[str] = []
    _enable(monkeypatch, tmp_path, fetched=fetched)

    body = _get(_client(tmp_path, rsa_keys), rsa_keys, value="google.com").json()

    assert (body["status"], body["providers"], fetched) == ("allowlisted", [], [])


@pytest.mark.parametrize(
    ("value", "subject", "status", "code"),
    [
        ("45.137.21.9", "leader-sub", 403, "forbidden"),
        ("192.168.1.10", "it-sub", 422, "private_ip"),
        ("not an ioc", "it-sub", 422, "invalid_ioc"),
    ],
)
def test_role_and_input_errors(tmp_path, rsa_keys, value, subject, status, code):
    response = _get(_client(tmp_path, rsa_keys, record=_record()), rsa_keys, value=value, subject=subject)

    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def test_missing_token_extra_params_and_unavailable_lookup(tmp_path, rsa_keys):
    private_key, _ = rsa_keys
    client = _client(tmp_path, rsa_keys, record=_record())

    assert client.get("/api/ioc/enrichment?value=45.137.21.9").status_code == 401
    extra = client.get("/api/ioc/enrichment?value=45.137.21.9&live=1", headers=_auth(private_key, "it-sub"))
    assert extra.status_code == 422
    unavailable = _get(_client(tmp_path / "none", rsa_keys, port=False), rsa_keys)
    assert unavailable.status_code == 503
    assert unavailable.json()["error"]["code"] == "lookup_unavailable"
