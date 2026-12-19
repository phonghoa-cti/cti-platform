"""Test bộ máy làm giàu F03: cache, rate limit, thiếu khóa, chặn TLP, retry. Không gọi mạng thật."""

import io
import urllib.error
import urllib.request

import pytest

from phonghoa_core.enrich import (
    PROVIDERS,
    Enricher,
    EnrichStore,
    HttpRequest,
    live_fetch,
)
from phonghoa_core.ioc import normalize

IP = normalize("45.137.21.9")
ALL_KEYS = {item.key_env: "test-key-123" for item in PROVIDERS if item.key_env}
VT = tuple(item for item in PROVIDERS if item.name == "virustotal")
VT_BODY = b'{"data": {"attributes": {"last_analysis_stats": {"malicious": 5, "harmless": 60}}}}'


class Clock:
    def __init__(self) -> None:
        self.now = 1_000_000.0

    def __call__(self) -> float:
        return self.now


class FakeFetch:
    """Trả lần lượt các phản hồi cho trước; phần tử là Exception thì ném ra."""

    def __init__(self, *responses) -> None:
        self.responses = list(responses) or [(200, VT_BODY)]
        self.requests: list[HttpRequest] = []

    def __call__(self, request: HttpRequest) -> tuple[int, bytes]:
        self.requests.append(request)
        response = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
        if isinstance(response, Exception):
            raise response
        return response


def make(fetch=None, *, clock=None, providers=VT, env=None, store=None, sleeps=None):
    clock = clock or Clock()
    store = store or EnrichStore(":memory:", now=clock)
    sleeper = (lambda seconds: sleeps.append(seconds)) if sleeps is not None else (lambda _s: None)
    return Enricher(
        store,
        providers=providers,
        fetch=fetch,
        env=ALL_KEYS if env is None else env,
        sleep=sleeper,
    )


def test_cache_hit_does_not_call_network_again():
    fetch = FakeFetch()
    enricher = make(fetch)
    first = enricher.enrich(IP, "TLP:CLEAR").get("virustotal")
    second = enricher.enrich(IP, "TLP:CLEAR").get("virustotal")
    assert first.status == second.status == "ok"
    assert (first.cached, second.cached) == (False, True)
    assert second.data == first.data
    assert len(fetch.requests) == 1


def test_cache_expires_after_24_hours():
    clock = Clock()
    fetch = FakeFetch()
    enricher = make(fetch, clock=clock)
    enricher.enrich(IP, "TLP:CLEAR")
    clock.now += 24 * 3600 - 1
    assert enricher.enrich(IP, "TLP:CLEAR").get("virustotal").cached
    clock.now += 2
    assert not enricher.enrich(IP, "TLP:CLEAR").get("virustotal").cached
    assert len(fetch.requests) == 2


def test_not_found_is_cached_but_errors_are_not():
    fetch = FakeFetch((404, b"{}"))
    enricher = make(fetch)
    assert enricher.enrich(IP, "TLP:CLEAR").get("virustotal").status == "not_found"
    assert enricher.enrich(IP, "TLP:CLEAR").get("virustotal").cached

    broken = FakeFetch((200, b"not json"))
    enricher = make(broken)
    assert enricher.enrich(IP, "TLP:CLEAR").get("virustotal").status == "error"
    enricher.enrich(IP, "TLP:CLEAR")
    assert len(broken.requests) == 2


def test_rate_limit_stops_calls_without_waiting():
    fetch = FakeFetch()
    enricher = make(fetch)
    statuses = [
        enricher.enrich(normalize(f"45.137.21.{n}"), "TLP:CLEAR").results[0].status for n in range(1, 6)
    ]
    assert statuses == ["ok", "ok", "ok", "ok", "rate_limited"]  # VirusTotal miễn phí: 4 lượt/phút
    assert len(fetch.requests) == 4


def test_rate_limit_window_reopens_after_a_minute():
    clock = Clock()
    enricher = make(FakeFetch(), clock=clock)
    for n in range(1, 5):
        enricher.enrich(normalize(f"45.137.21.{n}"), "TLP:CLEAR")
    clock.now += 61
    assert enricher.enrich(normalize("45.137.21.50"), "TLP:CLEAR").results[0].status == "ok"


def test_rate_limit_is_shared_across_runs_using_same_db(tmp_path):
    clock = Clock()
    db = tmp_path / "enrich.sqlite"
    for n in range(1, 5):
        make(FakeFetch(), clock=clock, store=EnrichStore(db, now=clock)).enrich(
            normalize(f"45.137.21.{n}"), "TLP:CLEAR"
        )
    later_run = make(FakeFetch(), clock=clock, store=EnrichStore(db, now=clock))
    assert later_run.enrich(normalize("45.137.21.99"), "TLP:CLEAR").results[0].status == "rate_limited"


def test_missing_api_key_disables_provider_quietly():
    fetch = FakeFetch()
    report = make(fetch, providers=PROVIDERS, env={}).enrich(IP, "TLP:CLEAR")
    by_name = {item.provider: item for item in report.results}
    assert by_name["virustotal"].status == "disabled"
    assert "VIRUSTOTAL_API_KEY" in by_name["virustotal"].message
    assert {by_name[name].status for name in ("geoip", "abuseipdb", "shodan")} == {"disabled"}
    assert by_name["rdap"].status == "ok"  # RDAP không cần khóa
    assert [request.provider for request in fetch.requests] == ["rdap"]


def test_blank_api_key_counts_as_missing():
    report = make(FakeFetch(), env={"VIRUSTOTAL_API_KEY": "   "}).enrich(IP, "TLP:CLEAR")
    assert report.results[0].status == "disabled"


def test_live_network_is_off_by_default():
    report = Enricher(EnrichStore(":memory:"), env=ALL_KEYS).enrich(IP, "TLP:CLEAR")
    assert {item.status for item in report.results} == {"disabled"}
    assert all("PHONGHOA_ENRICH_LIVE" in item.message for item in report.results)


@pytest.mark.parametrize("tlp", ["TLP:AMBER", "TLP:AMBER+STRICT", "TLP:RED", "TLP:UNKNOWN", ""])
def test_amber_red_and_unknown_tlp_never_leave_the_machine(tlp):
    fetch = FakeFetch()
    report = make(fetch, providers=PROVIDERS).enrich(IP, tlp)
    assert len(report.results) == 5
    assert {item.status for item in report.results} == {"blocked_tlp"}
    assert fetch.requests == []


@pytest.mark.parametrize("tlp", ["TLP:CLEAR", "TLP:GREEN"])
def test_clear_and_green_are_allowed(tlp):
    assert make(FakeFetch()).enrich(IP, tlp).results[0].status == "ok"


def test_transient_error_is_retried_with_backoff():
    sleeps: list[float] = []
    fetch = FakeFetch((503, b""), (200, VT_BODY))
    result = make(fetch, sleeps=sleeps).enrich(IP, "TLP:CLEAR").results[0]
    assert result.status == "ok"
    assert len(fetch.requests) == 2
    assert sleeps == [1.0]


def test_retry_is_bounded_and_does_not_leak_secrets():
    sleeps: list[float] = []
    fetch = FakeFetch(urllib.error.URLError("https://x/?key=test-key-123"))
    result = make(fetch, sleeps=sleeps).enrich(IP, "TLP:CLEAR").results[0]
    assert result.status == "error"
    assert len(fetch.requests) == 3
    assert sleeps == [1.0, 2.0]
    assert "test-key-123" not in result.message


def test_provider_429_after_retries_reports_rate_limited():
    result = make(FakeFetch((429, b""))).enrich(IP, "TLP:CLEAR").results[0]
    assert result.status == "rate_limited"


def test_rejected_key_is_an_error_and_not_retried():
    fetch = FakeFetch((401, b'{"error": "bad key"}'))
    result = make(fetch).enrich(IP, "TLP:CLEAR").results[0]
    assert result.status == "error"
    assert "khóa API" in result.message
    assert len(fetch.requests) == 1


def test_only_providers_supporting_the_ioc_type_run():
    report = make(FakeFetch(), providers=PROVIDERS).enrich(normalize("a" * 64), "TLP:CLEAR")
    assert [item.provider for item in report.results] == ["virustotal"]


def test_request_repr_hides_url_and_headers():
    request = HttpRequest(
        "shodan", IP, "https://api.shodan.io/?key=test-key-123", {"x-apikey": "test-key-123"}
    )
    assert "test-key-123" not in repr(request)


def test_live_mode_uses_urllib_with_timeout(monkeypatch):
    seen = {}

    class Response(io.BytesIO):
        status = 200

    def fake_urlopen(req, timeout):
        seen["url"], seen["timeout"] = req.full_url, timeout
        return Response(VT_BODY)

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    enricher = make(None, env={**ALL_KEYS, "PHONGHOA_ENRICH_LIVE": "1"})
    assert enricher.enrich(IP, "TLP:CLEAR").results[0].status == "ok"
    assert seen == {"url": "https://www.virustotal.com/api/v3/ip_addresses/45.137.21.9", "timeout": 10}


def test_live_fetch_returns_http_error_status_instead_of_raising(monkeypatch):
    def fake_urlopen(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, io.BytesIO(b'{"error": "x"}'))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    status, body = live_fetch(HttpRequest("virustotal", IP, "https://www.virustotal.com/api/v3/x"))
    assert (status, body) == (404, b'{"error": "x"}')
