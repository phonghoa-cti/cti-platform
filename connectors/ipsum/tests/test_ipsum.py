from datetime import UTC, datetime, timedelta
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError

import pytest

from connectors.ipsum.src.fetch import FEED_URL, STAMP, Fetcher
from connectors.ipsum.src.parse import MAX_ROWS, RELIABILITY, SOURCE, parse_feed

FIXTURE = Path(__file__).parent / "fixtures" / "ipsum_synthetic.txt"


class Response:
    def __init__(self, body):
        self.body = body
        self.headers = {"ETag": '"v1"'}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, limit):
        return self.body[:limit]


def test_parse_fixture_counts_skips_and_uses_fetch_time():
    result = parse_feed(FIXTURE.read_bytes())
    # 5 dòng dữ liệu: 2 IP hợp lệ (trùng nhau, F02 gộp sau); bỏ IP nội bộ, dòng hỏng, tên miền.
    assert (result.total, len(result.sightings), result.skipped) == (5, 2, 3)
    seen = datetime(2026, 12, 18, 2, tzinfo=UTC)
    for s in result.sightings:
        assert s.ioc.value == "91.215.85.17" and (s.source, s.url, s.tlp) == (SOURCE, FEED_URL, "TLP:CLEAR")
        assert s.first_seen == s.last_seen == seen and s.reliability == RELIABILITY


@pytest.mark.parametrize(
    "raw",
    [
        b"91.215.85.17\n",  # thiếu dấu thời gian
        STAMP + b"2026-12-18T02:00:00\n91.215.85.17\n",  # không có múi giờ
        STAMP + b"hom-qua\n91.215.85.17\n",
        STAMP + b"2026-12-18T02:00:00+00:00\n" + b"x" * (2 * 1024 * 1024),
    ],
)
def test_invalid_feed_rejected(raw):
    with pytest.raises(ValueError):
        parse_feed(raw)


def test_too_many_rows_rejected():
    with pytest.raises(ValueError):
        parse_feed(STAMP + b"2026-12-18T02:00:00+00:00\n" + b"1.1.1.1\n" * (MAX_ROWS + 1))


def test_fetch_stamps_body_and_accepts_missing_robots():
    def open_url(request, timeout):
        if request.full_url.endswith("/robots.txt"):
            raise HTTPError(request.full_url, 404, "not found", Message(), None)
        assert request.full_url == FEED_URL
        return Response(b"91.215.85.17\n")

    before = datetime.now(UTC).replace(microsecond=0)
    raw = Fetcher(open_url=open_url, sleep=lambda _: None).fetch()
    (sighting,) = parse_feed(raw).sightings
    assert before <= sighting.last_seen <= datetime.now(UTC) + timedelta(seconds=1)
