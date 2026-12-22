import json
import uuid
from datetime import UTC, datetime, timedelta, timezone

import pytest
from stix2validator import ValidationOptions, validate_instance

from phonghoa_core import Ioc, IocType, normalize
from phonghoa_core.dedup import (
    TLP_MARKINGS,
    Sighting,
    build_bundle,
    indicator_id,
    merge,
    stix_pattern,
)
from phonghoa_core.scoring import ScoreInput, score

T0 = datetime(2026, 12, 1, tzinfo=UTC)


def sighting(raw: str, source: str, days: int = 0, **kwargs) -> Sighting:
    seen = T0 + timedelta(days=days)
    values = {
        "reliability": 0.8,
        "first_seen": seen,
        "last_seen": seen,
        "url": f"https://{source}.example/feed",
    }
    return Sighting(normalize(raw), source, **{**values, **kwargs})


def three_sources() -> list[Sighting]:
    # Thử nghiệm F02: ba cách viết khác nhau của cùng một tên miền, từ ba nguồn giả.
    return [
        sighting("EVIL.com.", "nguon-a", 0),
        sighting("evil[.]com", "nguon-b", 3),
        sighting("evil.com", "nguon-c", 7),
    ]


def test_same_ioc_from_three_sources_is_one_object_with_three_references():
    bundle = build_bundle(merge(three_sources()))
    indicators = [o for o in bundle["objects"] if o["type"] == "indicator"]
    assert len(indicators) == 1
    refs = indicators[0]["external_references"]
    assert [r["source_name"] for r in refs] == ["nguon-a", "nguon-b", "nguon-c"]
    owner = indicators[0]["id"]  # OpenCTI gộp tham chiếu cùng URL, nên URL phải riêng cho từng IOC
    assert [r["url"] for r in refs] == [f"https://nguon-{c}.example/feed#{owner}" for c in "abc"]
    assert {r["external_id"] for r in refs} == {owner}
    assert indicators[0]["pattern"] == "[domain-name:value = 'evil.com']"


def test_first_and_last_seen_span_all_sources():
    (item,) = merge(three_sources())
    assert item.first_seen == T0
    assert item.last_seen == T0 + timedelta(days=7)
    indicator = build_bundle([item])["objects"][-1]
    assert indicator["valid_from"] == indicator["created"] == "2026-12-01T00:00:00.000Z"
    assert indicator["x_phonghoa_last_seen"] == indicator["modified"] == "2026-12-08T00:00:00.000Z"


def test_indicator_id_is_deterministic_and_pinned():
    # Ghim giá trị: đổi thuật toán ID sẽ làm OpenCTI tạo object trùng với dữ liệu đã nhập.
    ioc = normalize("45.137.21.9")
    assert indicator_id(ioc) == "indicator--2acf85c6-58f6-540d-9050-9e6f083d2ca8"
    namespace = uuid.UUID("00abedb4-aa42-466c-9c01-fed23315a9b7")
    expected = uuid.uuid5(
        namespace, json.dumps({"pattern": "[ipv4-addr:value = '45.137.21.9']"}, separators=(",", ":"))
    )
    assert indicator_id(ioc) == f"indicator--{expected}"


@pytest.mark.parametrize(
    ("raw", "pattern"),
    [
        ("45.137.21.9", "[ipv4-addr:value = '45.137.21.9']"),
        ("2a00:1450:4001:80e::200e", "[ipv6-addr:value = '2a00:1450:4001:80e::200e']"),
        ("evil.com", "[domain-name:value = 'evil.com']"),
        ("hxxp://evil[.]com/a", "[url:value = 'http://evil.com/a']"),
        ("a@evil.com", "[email-addr:value = 'a@evil.com']"),
        ("D41D8CD98F00B204E9800998ECF8427E", "[file:hashes.MD5 = 'd41d8cd98f00b204e9800998ecf8427e']"),
        (
            "da39a3ee5e6b4b0d3255bfef95601890afd80709",
            "[file:hashes.'SHA-1' = 'da39a3ee5e6b4b0d3255bfef95601890afd80709']",
        ),
        (
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "[file:hashes.'SHA-256' = 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855']",
        ),
    ],
)
def test_pattern_per_ioc_type(raw, pattern):
    assert stix_pattern(normalize(raw)) == pattern


def test_pattern_escapes_quote_and_backslash():
    ioc = Ioc(IocType.URL, "http://evil.com/a'b\\c")
    assert stix_pattern(ioc) == "[url:value = 'http://evil.com/a\\'b\\\\c']"


def test_same_source_twice_counts_once():
    items = merge([sighting("evil.com", "nguon-a", 0), sighting("evil.com", "nguon-a", 5, url="")])
    (item,) = items
    assert item.sources == ("nguon-a",)
    assert item.last_seen == T0 + timedelta(days=5)
    assert item.sightings[0].url == "https://nguon-a.example/feed"


def test_confidence_follows_scoring_formula_and_grows_with_sources():
    one = merge(three_sources()[:1])[0].confidence
    three = merge(three_sources())[0].confidence
    assert three > one
    assert three == score(ScoreInput(IocType.DOMAIN, 0.8, 3, 0)).score


def test_strictest_tlp_wins():
    (item,) = merge([sighting("evil.com", "a"), sighting("evil.com", "b", tlp="TLP:GREEN")])
    assert item.tlp == "TLP:GREEN"
    bundle = build_bundle([item])
    assert bundle["objects"][-1]["object_marking_refs"] == [TLP_MARKINGS["TLP:GREEN"][0]]
    assert {o["id"] for o in bundle["objects"] if o["type"] == "marking-definition"} == {
        TLP_MARKINGS["TLP:CLEAR"][0],
        TLP_MARKINGS["TLP:GREEN"][0],
    }


@pytest.mark.parametrize(
    "kwargs",
    [
        {"first_seen": datetime(2026, 12, 1)},
        {"first_seen": T0 + timedelta(days=2)},
        {"tlp": "TLP:AMBER+STRICT"},
        {"reliability": 1.5},
    ],
)
def test_invalid_sighting_rejected(kwargs):
    with pytest.raises(ValueError):
        merge([sighting("evil.com", "a", **kwargs)])


def test_timezone_is_normalized_to_utc():
    hanoi = timezone(timedelta(hours=7))
    local = datetime(2026, 12, 1, 7, tzinfo=hanoi)
    item = merge([sighting("evil.com", "a", first_seen=local, last_seen=local)])[0]
    assert build_bundle([item])["objects"][-1]["valid_from"] == "2026-12-01T00:00:00.000Z"


def test_rerun_and_input_order_give_identical_bundle():
    data = three_sources() + [sighting("45.137.21.9", "nguon-a")]
    assert build_bundle(merge(data)) == build_bundle(merge(list(reversed(data))))
    indicators = [o["name"] for o in build_bundle(merge(data))["objects"] if o["type"] == "indicator"]
    assert indicators == ["evil.com", "45.137.21.9"]


def test_bundle_is_valid_stix():
    bundle = build_bundle(
        merge(three_sources() + [sighting("45.137.21.9", "b", tlp="TLP:AMBER")]), synthetic=True
    )
    result = validate_instance(bundle, ValidationOptions(version="2.1", enforce_refs=True))
    assert result.is_valid, [str(e) for e in result.errors]
    assert all(o.get("labels") == ["synthetic"] for o in bundle["objects"] if o["type"] == "indicator")
