"""Gộp IOC liên nguồn (F02): cùng một IOC từ nhiều nguồn thành MỘT Indicator STIX.

Vì sao ID phải "tất định" (deterministic)? OpenCTI gộp các object có cùng ID. ID ở đây sinh
từ pattern của IOC đã chuẩn hóa (cùng cách `pycti.Indicator.generate_id`), nên "EVIL.com."
từ nguồn A và "evil[.]com" từ nguồn B luôn ra cùng một ID, chạy lại bao nhiêu lần cũng vậy.

Mỗi nguồn đã báo IOC thành một `external_references`; `first_seen`/`last_seen` lấy sớm
nhất/muộn nhất; confidence tính bằng công thức chấm điểm F04 (không tính độ "nguội",
vì độ nguội phụ thuộc lúc tra cứu, không phải lúc gộp).
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from phonghoa_core.ioc import Ioc, IocType
from phonghoa_core.scoring import ScoreInput, score

# Namespace chuẩn STIX 2.1 cho ID tất định; pycti cũng dùng namespace này.
STIX_NAMESPACE = uuid.UUID("00abedb4-aa42-466c-9c01-fed23315a9b7")
PLATFORM_NAME = "Phong Hỏa"
# Thứ tự từ ít đến nhiều hạn chế; marking là định nghĩa TLP chuẩn của STIX 2.1.
TLP_MARKINGS = {
    "TLP:CLEAR": ("marking-definition--613f2e26-407d-48c7-9eca-b8e91df99dc9", "white"),
    "TLP:GREEN": ("marking-definition--34098fce-860f-48ae-8e50-ebd3cc5e41da", "green"),
    "TLP:AMBER": ("marking-definition--f88d31f6-486f-44da-b317-01333bde0b82", "amber"),
    "TLP:RED": ("marking-definition--5e57c739-391a-4eb3-b6be-7d15ca92d5ed", "red"),
}
_TLP_RANK = {name: rank for rank, name in enumerate(TLP_MARKINGS)}
_PATTERN_PATHS = {
    IocType.IPV4: "ipv4-addr:value",
    IocType.IPV6: "ipv6-addr:value",
    IocType.DOMAIN: "domain-name:value",
    IocType.URL: "url:value",
    IocType.EMAIL: "email-addr:value",
    IocType.MD5: "file:hashes.MD5",
    IocType.SHA1: "file:hashes.'SHA-1'",
    IocType.SHA256: "file:hashes.'SHA-256'",
}


@dataclass(frozen=True)
class Sighting:
    """Một nguồn báo một IOC. `ioc` phải đi qua `normalize()` trước."""

    ioc: Ioc
    source: str
    reliability: float  # 0–1, cùng thang với scoring (Admiralty)
    first_seen: datetime  # có múi giờ
    last_seen: datetime
    url: str = ""
    tlp: str = "TLP:CLEAR"


@dataclass(frozen=True)
class MergedIoc:
    ioc: Ioc
    sightings: tuple[Sighting, ...]  # đúng một mục cho mỗi nguồn, xếp theo tên nguồn
    confidence: int
    tlp: str

    @property
    def sources(self) -> tuple[str, ...]:
        return tuple(s.source for s in self.sightings)

    @property
    def first_seen(self) -> datetime:
        return min(s.first_seen for s in self.sightings)

    @property
    def last_seen(self) -> datetime:
        return max(s.last_seen for s in self.sightings)


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def stix_id(kind: str, props: dict[str, str]) -> str:
    return f"{kind}--{uuid.uuid5(STIX_NAMESPACE, _canonical(props))}"


def stix_pattern(ioc: Ioc) -> str:
    """Ví dụ: Ioc(IPV4, '8.8.8.8') -> "[ipv4-addr:value = '8.8.8.8']"."""
    literal = ioc.value.replace("\\", "\\\\").replace("'", "\\'")
    return f"[{_PATTERN_PATHS[ioc.type]} = '{literal}']"


def indicator_id(ioc: Ioc) -> str:
    return stix_id("indicator", {"pattern": stix_pattern(ioc)})


def stix_time(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _check(sighting: Sighting) -> None:
    if not sighting.source:
        raise ValueError("Sighting thiếu tên nguồn")
    if not 0 <= sighting.reliability <= 1:
        raise ValueError("reliability phải nằm trong [0, 1]")
    if sighting.tlp not in TLP_MARKINGS:
        raise ValueError(f"TLP không hỗ trợ: {sighting.tlp!r}")
    for value in (sighting.first_seen, sighting.last_seen):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("first_seen/last_seen phải có múi giờ")
    if sighting.first_seen > sighting.last_seen:
        raise ValueError("first_seen sau last_seen")


def _merge_source(items: list[Sighting]) -> Sighting:
    """Một nguồn báo cùng IOC nhiều lần (ví dụ nhiều cổng) vẫn chỉ tính là một nguồn."""
    first = min(items, key=lambda s: (s.url == "", s.url))
    return Sighting(
        ioc=first.ioc,
        source=first.source,
        reliability=max(s.reliability for s in items),
        first_seen=min(s.first_seen for s in items),
        last_seen=max(s.last_seen for s in items),
        url=first.url,
        tlp=max((s.tlp for s in items), key=_TLP_RANK.__getitem__),
    )


def merge(sightings: Iterable[Sighting]) -> tuple[MergedIoc, ...]:
    """Gom theo IOC; kết quả xếp theo (loại, giá trị) để chạy lại ra đúng thứ tự cũ."""
    groups: dict[Ioc, dict[str, list[Sighting]]] = {}
    for sighting in sightings:
        _check(sighting)
        groups.setdefault(sighting.ioc, {}).setdefault(sighting.source, []).append(sighting)
    merged = []
    for ioc in sorted(groups, key=lambda i: (i.type.value, i.value)):
        per_source = tuple(_merge_source(groups[ioc][name]) for name in sorted(groups[ioc]))
        # Độ tin cậy nguồn lấy trung bình, giống portal_api/ioc_lookup khi tra cứu.
        reliability = sum(s.reliability for s in per_source) / len(per_source)
        confidence = score(ScoreInput(ioc.type, reliability, len(per_source), 0)).score
        tlp = max((s.tlp for s in per_source), key=_TLP_RANK.__getitem__)
        merged.append(MergedIoc(ioc, per_source, confidence, tlp))
    return tuple(merged)


def _reference(sighting: Sighting) -> dict[str, str]:
    """Tham chiếu riêng của từng IOC.

    OpenCTI sinh ID tham chiếu chỉ từ `url` (không có url thì từ source_name + external_id) và gộp các tham
    chiếu trùng ID. URL feed dùng chung cho mọi IOC, nên phải gắn ID Indicator vào URL để mốc không bị đè.
    """
    first, last = stix_time(sighting.first_seen), stix_time(sighting.last_seen)
    owner = indicator_id(sighting.ioc)
    ref = {
        "source_name": sighting.source,
        "description": f"first_seen={first}; last_seen={last}",
        "external_id": owner,
    }
    if sighting.url:
        ref["url"] = f"{sighting.url}#{owner}"
    return ref


def to_indicator(item: MergedIoc, identity_id: str, *, synthetic: bool = False) -> dict[str, Any]:
    first, last = stix_time(item.first_seen), stix_time(item.last_seen)
    indicator = {
        "type": "indicator",
        "spec_version": "2.1",
        "id": indicator_id(item.ioc),
        # created/modified lấy từ dữ liệu nguồn (không lấy giờ chạy) để chạy lại ra object y hệt.
        "created": first,
        "modified": last,
        "created_by_ref": identity_id,
        "name": item.ioc.value,
        "description": f"Gộp từ {len(item.sightings)} nguồn: {', '.join(item.sources)}",
        "pattern": stix_pattern(item.ioc),
        "pattern_type": "stix",
        "valid_from": first,
        "confidence": item.confidence,
        "external_references": [_reference(s) for s in item.sightings],
        "object_marking_refs": [TLP_MARKINGS[item.tlp][0]],
        "x_phonghoa_first_seen": first,
        "x_phonghoa_last_seen": last,
    }
    if synthetic:
        indicator["labels"] = ["synthetic"]
    return indicator


def _marking(tlp: str) -> dict[str, Any]:
    marking_id, color = TLP_MARKINGS[tlp]
    return {
        "type": "marking-definition",
        "spec_version": "2.1",
        "id": marking_id,
        "created": "2017-01-20T00:00:00.000Z",
        "name": "TLP:" + color.upper(),
        "definition_type": "tlp",
        "definition": {"tlp": color},
    }


def build_bundle(merged: Iterable[MergedIoc], *, synthetic: bool = False) -> dict[str, Any]:
    """Bundle STIX 2.1 gồm marking TLP, identity Phong Hỏa và một Indicator mỗi IOC."""
    items = tuple(merged)
    identity = {
        "type": "identity",
        "spec_version": "2.1",
        "id": stix_id("identity", {"name": PLATFORM_NAME.lower(), "identity_class": "system"}),
        "created": "2026-12-19T00:00:00.000Z",
        "modified": "2026-12-19T00:00:00.000Z",
        "name": PLATFORM_NAME,
        "identity_class": "system",
        "object_marking_refs": [TLP_MARKINGS["TLP:CLEAR"][0]],
    }
    tlps = sorted({"TLP:CLEAR", *(i.tlp for i in items)}, key=_TLP_RANK.__getitem__)
    objects = [*(_marking(t) for t in tlps), identity]
    objects += [to_indicator(i, identity["id"], synthetic=synthetic) for i in items]
    return {"type": "bundle", "id": stix_id("bundle", {"objects": _canonical(objects)}), "objects": objects}
