import json
import logging
from datetime import UTC, datetime
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError

import pytest

from connectors.threatfox.src.fetch import FEED_URL, KEY_ENV, Fetcher, FetchError
from connectors.threatfox.src.parse import RELIABILITY, SOURCE, parse_compromised, parse_feed, parse_links
from connectors.urlhaus.src.fetch import FEED_URL as URLHAUS_URL
from connectors.urlhaus.src.fetch import Fetcher as UrlhausFetcher

FIXTURE = Path(__file__).parent / "fixtures" / "threatfox_synthetic.json"
FAKE_VALUE = "gia-lap-" * 3  # giá trị giả lập, không phải khóa thật


class Response:
    def __init__(self, body: bytes) -> None:
        self.body, self.headers = body, {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, limit):
        return self.body[:limit]


def fetcher(cls, seen: list, answer):
    def open_url(request, timeout):
        seen.append(request)
        if request.full_url.endswith("/robots.txt"):
            return Response(b"User-agent: *\nDisallow:\n")
        return answer(request)

    return cls(open_url=open_url, sleep=lambda _: None)


def feed(**row) -> bytes:
    base = {"ioc_type": "ip:port", "confidence_level": 75, "first_seen": "2026-12-20 10:00:00 UTC"}
    return json.dumps({"query_status": "ok", "data": [{**base, **row}]}).encode()


def test_parse_fixture_keeps_valid_iocs_and_counts_skips():
    result = parse_feed(FIXTURE.read_bytes())
    # Bỏ: IP TEST-NET, confidence 25, sai ioc_type, thiếu ngày, loại envelope_from.
    assert (result.total, len(result.sightings), result.skipped) == (9, 4, 5)
    first = result.sightings[0]
    assert (first.ioc.value, first.source, first.tlp) == ("c2.synthetic.example", SOURCE, "TLP:CLEAR")
    assert first.reliability == RELIABILITY
    assert first.first_seen == datetime(2026, 12, 20, 10, tzinfo=UTC)
    assert first.last_seen == datetime(2026, 12, 21, 8, tzinfo=UTC)


def test_ip_port_drops_port_for_ipv4_and_ipv6():
    assert [s.ioc.value for s in parse_feed(feed(ioc="45.137.21.9:443")).sightings] == ["45.137.21.9"]
    (sighting,) = parse_feed(feed(ioc="[2606:4700::9]:443")).sightings
    assert sighting.ioc.value == "2606:4700::9"


def test_links_use_malware_name_and_skip_unknown():
    links = parse_links(FIXTURE.read_bytes())
    assert [(link.ioc.value[:20], link.name) for link in links] == [
        ("c2.synthetic.example", "SyntheticBot"),
        ("http://dl.synthetic.", "SyntheticLoader"),
        ("0123456789abcdef0123", "SyntheticLoader"),
    ]


@pytest.mark.parametrize("raw", [b"[]", b'{"query_status": "no_result", "data": "x"}', b"{", b'{"data": []}'])
def test_unexpected_response_is_rejected(raw):
    with pytest.raises(ValueError):
        parse_feed(raw)


@pytest.mark.parametrize(("cls", "url"), [(Fetcher, FEED_URL), (UrlhausFetcher, URLHAUS_URL)])
def test_key_goes_only_into_api_header(cls, url, monkeypatch):
    monkeypatch.setenv(KEY_ENV, FAKE_VALUE)
    seen: list = []
    assert fetcher(cls, seen, lambda _r: Response(b"{}")).fetch() == b"{}"

    robots, api = seen
    assert not robots.has_header("Auth-key")
    assert api.full_url == url and api.get_header("Auth-key") == FAKE_VALUE
    assert all(FAKE_VALUE not in request.full_url for request in seen)
    assert FAKE_VALUE.encode() not in (api.data or b"")
    if cls is Fetcher:
        assert api.get_method() == "POST" and json.loads(api.data) == {"query": "get_iocs", "days": 1}
    else:
        assert api.get_method() == "GET"


@pytest.mark.parametrize("value", [None, "", "   ", "ngan", "co khoang trang\nX-Evil: 1"])
def test_missing_or_malformed_key_makes_no_request(value, monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)
    if value is not None:
        monkeypatch.setenv(KEY_ENV, value)
    seen: list = []
    with pytest.raises(FetchError) as error:
        fetcher(Fetcher, seen, lambda _r: Response(b"{}")).fetch()
    assert seen == []
    assert not (value or "").strip() or value.strip() not in str(error.value)


@pytest.mark.parametrize("code", [401, 503])
def test_key_never_in_error_or_log(code, monkeypatch, caplog):
    monkeypatch.setenv(KEY_ENV, FAKE_VALUE)

    def fail(request):
        raise HTTPError(request.full_url, code, "lỗi", Message(), None)

    with caplog.at_level(logging.DEBUG), pytest.raises(FetchError) as error:
        fetcher(Fetcher, [], fail).fetch()
    assert FAKE_VALUE not in repr(error.value) and FAKE_VALUE not in caplog.text


def test_response_echoing_the_key_is_not_returned(monkeypatch):
    monkeypatch.setenv(KEY_ENV, FAKE_VALUE)
    with pytest.raises(FetchError) as error:
        fetcher(Fetcher, [], lambda _r: Response(FAKE_VALUE.encode())).fetch()
    assert FAKE_VALUE not in str(error.value)


def test_compromised_iocs_are_listed_from_flag_or_tag_even_if_another_row_is_unflagged():
    rows = [
        {"ioc": "victim.example", "ioc_type": "domain", "is_compromised": True},
        {"ioc": "victim.example", "ioc_type": "domain", "is_compromised": False},
        {"ioc": "tagged.example", "ioc_type": "domain", "tags": ["Compromised"]},
        {"ioc": "c2.example", "ioc_type": "domain", "is_compromised": False, "tags": None},
    ]
    base = {"confidence_level": 75, "first_seen": "2026-12-20 10:00:00 UTC"}
    raw = json.dumps({"query_status": "ok", "data": [{**base, **row} for row in rows]}).encode()
    assert {ioc.value for ioc in parse_compromised(raw)} == {"victim.example", "tagged.example"}
    assert len(parse_feed(raw).sightings) == 4  # vẫn thu thập để tra cứu và cảnh báo
