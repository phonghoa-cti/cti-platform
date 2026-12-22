import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from connectors.urlhaus.src.parse import SOURCE, TAG_MALWARE, parse_feed, parse_links

FIXTURE = Path(__file__).parent / "fixtures" / "urlhaus_synthetic.json"


def test_parse_fixture_keeps_valid_urls_and_counts_skips():
    result = parse_feed(FIXTURE.read_bytes())
    # Bỏ chuỗi không phải URL và dòng thiếu ngày. URL có host là IP TEST-NET vẫn hợp lệ theo normalize().
    assert (result.total, result.total - len(result.sightings)) == (6, result.skipped)
    values = [s.ioc.value for s in result.sightings]
    assert values[:3] == [
        "http://dl.synthetic.example/payload.bin",
        "http://iot.synthetic.invalid/bin.sh",
        "http://plain.synthetic.example/a.zip",
    ]
    assert result.sightings[0].source == SOURCE
    assert result.sightings[0].last_seen == datetime(2026, 12, 21, 9, tzinfo=UTC)


def test_links_only_from_known_malware_tags():
    links = [link for link in parse_links(FIXTURE.read_bytes()) if ".synthetic." in link.ioc.value]
    assert [(link.ioc.value, link.name) for link in links] == [
        ("http://dl.synthetic.example/payload.bin", "Agent Tesla"),
        ("http://iot.synthetic.invalid/bin.sh", "Mirai"),
    ]


def test_every_mapped_tag_key_is_already_normalized():
    assert all(re.fullmatch(r"[a-z0-9]+", tag) for tag in TAG_MALWARE)
    row = {
        "url": "http://iot.synthetic.invalid/a",
        "date_added": "2026-12-21 09:00:00 UTC",
        "tags": [" Hajime", "elf"],
    }
    (link,) = parse_links(json.dumps({"query_status": "ok", "urls": [row]}).encode())
    assert link.name == "Hajime"


def test_no_results_is_empty_but_errors_are_rejected():
    assert parse_feed(b'{"query_status": "no_results"}').total == 0
    for raw in (b"[]", b'{"error": "Unauthorized"}', json.dumps({"query_status": "ok"}).encode()):
        with pytest.raises(ValueError):
            parse_feed(raw)
