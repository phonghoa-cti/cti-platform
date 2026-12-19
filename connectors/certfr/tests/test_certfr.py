import json
from pathlib import Path
from urllib.error import HTTPError

import pytest

from connectors.certfr.src.fetch import Fetcher, FetchError
from connectors.certfr.src.parse import FEED_BASE, SOURCE, latest_event_ids, parse_feed

FIXTURE = Path(__file__).parent / "fixtures" / "certfr_synthetic.json"
EVENT = "11111111-2222-4333-8444-555555555555"


class Response:
    def __init__(self, body):
        self.body = body
        self.headers = {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, limit):
        return self.body[:limit]


def test_parse_fixture_keeps_only_supported_to_ids_attributes():
    result = parse_feed(FIXTURE.read_bytes())
    # Sự kiện 1: 12 thuộc tính + 1 trong Object; sự kiện amber+strict và uuid lạ bị bỏ cả sự kiện.
    assert (result.total, len(result.sightings), result.skipped) == (12, 7, 5)
    assert {s.ioc.value for s in result.sightings} == {
        "45.137.21.9",
        "91.215.85.17",
        "8.8.8.8",
        "evil-c2.example",
        "cdn.evil-c2.example",
        "http://evil-c2.example/gate.php",
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    }


def test_sighting_metadata():
    sightings = parse_feed(FIXTURE.read_bytes()).sightings
    assert {s.url for s in sightings} == {f"{FEED_BASE}{EVENT}.json"}
    assert {(s.source, s.tlp) for s in sightings} == {(SOURCE, "TLP:CLEAR")}
    port = next(s for s in sightings if s.ioc.value == "91.215.85.17")
    assert port.first_seen.isoformat() == "2026-12-11T00:00:00+00:00"


def test_event_tlp_green_is_kept():
    event = {
        "uuid": EVENT,
        "Tag": [{"name": "TLP:GREEN"}],
        "Attribute": [{"type": "domain", "value": "evil.example", "to_ids": True, "timestamp": "1796860800"}],
    }
    (sighting,) = parse_feed(json.dumps({"events": [{"Event": event}]}).encode()).sightings
    assert sighting.tlp == "TLP:GREEN"


def test_latest_event_ids_sorted_and_filtered():
    manifest = {
        "aaaaaaaa-0000-4000-8000-000000000001": {"timestamp": "100"},
        "aaaaaaaa-0000-4000-8000-000000000002": {"timestamp": "300"},
        "aaaaaaaa-0000-4000-8000-000000000003": {"timestamp": "200"},
        "../../manifest": {"timestamp": "999"},
        "aaaaaaaa-0000-4000-8000-000000000004": "hỏng",
    }
    assert latest_event_ids(manifest, 2) == [
        "aaaaaaaa-0000-4000-8000-000000000002",
        "aaaaaaaa-0000-4000-8000-000000000003",
    ]
    with pytest.raises(ValueError):
        latest_event_ids([])


def test_fetch_manifest_then_events_with_missing_robots():
    requested = []
    manifest = {EVENT: {"timestamp": "1"}}

    def open_url(request, timeout):
        requested.append(request.full_url)
        if request.full_url.endswith("/robots.txt"):
            raise HTTPError(request.full_url, 404, "missing", None, None)
        if request.full_url.endswith("manifest.json"):
            return Response(json.dumps(manifest).encode())
        return Response(json.dumps({"Event": {"uuid": EVENT}}).encode())

    raw = Fetcher(open_url=open_url, sleep=lambda _: None).fetch()
    assert json.loads(raw) == {"events": [{"Event": {"uuid": EVENT}}]}
    assert requested[1:] == [f"{FEED_BASE}manifest.json", f"{FEED_BASE}{EVENT}.json"]


def test_robots_server_error_still_stops():
    def open_url(request, timeout):
        raise HTTPError(request.full_url, 403, "denied", None, None)

    with pytest.raises(FetchError):
        Fetcher(open_url=open_url, sleep=lambda _: None).fetch()
