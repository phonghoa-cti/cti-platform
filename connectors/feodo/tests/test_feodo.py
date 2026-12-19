import json
from datetime import UTC, datetime
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError

import pytest

from connectors.feodo.src.fetch import FEED_URL, Fetcher, NotModified
from connectors.feodo.src.parse import MAX_ROWS, SOURCE, parse_feed

FIXTURE = Path(__file__).parent / "fixtures" / "feodo_synthetic.json"


class Response:
    def __init__(self, body, headers=None):
        self.body = body
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, limit):
        return self.body[:limit]


def test_parse_fixture_counts_and_skips_bad_rows():
    result = parse_feed(FIXTURE.read_bytes())
    # 6 dòng: 3 hợp lệ; bỏ IP nội bộ, IP hỏng, dòng thiếu first_seen.
    assert (result.total, len(result.sightings), result.skipped) == (6, 3, 3)
    assert {s.ioc.value for s in result.sightings} == {"45.137.21.9", "91.215.85.17"}
    assert all(s.source == SOURCE and s.url == FEED_URL and s.tlp == "TLP:CLEAR" for s in result.sightings)


def test_last_seen_uses_last_online_or_first_seen():
    first, _, missing = parse_feed(FIXTURE.read_bytes()).sightings
    assert first.first_seen == datetime(2026, 12, 1, 10, tzinfo=UTC)
    assert first.last_seen == datetime(2026, 12, 18, tzinfo=UTC)
    assert missing.last_seen == missing.first_seen == datetime(2026, 12, 5, 12, tzinfo=UTC)


@pytest.mark.parametrize(
    "raw",
    [b"{broken", b'{"ip_address": "45.137.21.9"}', b"x" * (2 * 1024 * 1024 + 1)],
)
def test_invalid_feed_rejected(raw):
    with pytest.raises(ValueError):
        parse_feed(raw)


def test_too_many_rows_rejected():
    with pytest.raises(ValueError):
        parse_feed(json.dumps([{}] * (MAX_ROWS + 1)).encode())


def test_empty_list_is_valid():
    assert parse_feed(b"[]").sightings == ()


def test_conditional_request_and_not_modified():
    sent = []

    def open_url(request, timeout):
        sent.append({k.lower(): v for k, v in request.header_items()})
        if request.full_url.endswith("/robots.txt"):
            return Response(b"User-agent: *\nDisallow:\n")
        if "if-none-match" in sent[-1]:
            raise HTTPError(request.full_url, 304, "not modified", Message(), None)
        return Response(b"[]", {"ETag": '"v1"', "Last-Modified": "Sat, 19 Dec 2026 08:00:00 GMT"})

    fetcher = Fetcher(open_url=open_url, sleep=lambda _: None, clock=lambda: 0)
    assert fetcher.fetch() == b"[]"
    assert fetcher.validators == {"ETag": '"v1"', "Last-Modified": "Sat, 19 Dec 2026 08:00:00 GMT"}
    again = Fetcher(open_url=open_url, sleep=lambda _: None, validators=fetcher.validators)
    with pytest.raises(NotModified):
        again.fetch()
    assert sent[-1]["if-none-match"] == '"v1"'
    assert sent[-1]["if-modified-since"] == "Sat, 19 Dec 2026 08:00:00 GMT"
    assert "if-none-match" not in sent[-2]  # robots.txt không gửi kèm điều kiện
