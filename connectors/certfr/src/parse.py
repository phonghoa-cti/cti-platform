"""Đọc sự kiện MISP của CERT-FR thành Sighting (hàm thuần, không gọi mạng).

Chỉ lấy thuộc tính có `to_ids` = true (MISP dùng cờ này cho IOC đủ tin để phát hiện), thuộc
các loại IP/domain/URL/hash. Bỏ email (dữ liệu cá nhân) và URL chứa thông tin đăng nhập.
Nội dung feed là dữ liệu không tin cậy: thuộc tính hỏng bị bỏ qua và đếm vào `skipped`.

`parse_links`: sự kiện gắn galaxy mã độc / nhóm tấn công / kỹ thuật ATT&CK ở cấp sự kiện thì mọi IOC của
sự kiện `indicates` các đối tượng đó (cách OpenCTI nhập MISP). Không có galaxy thì không tạo quan hệ.
"""

import json
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

from connectors.common.articles import MAX_BYTES, IocFeedResult
from connectors.scheduler.relations import Link
from phonghoa_core import IocType, normalize
from phonghoa_core.dedup import TLP_MARKINGS, Sighting
from phonghoa_core.scoring import reliability_from_admiralty

FEED_BASE = "https://misp.cert.ssi.gouv.fr/feed-misp/"
SOURCE = "CERT-FR (ANSSI)"
# [CẦN KIỂM] Mức Admiralty B là đề xuất cho CERT quốc gia; nhóm duyệt lại.
RELIABILITY = reliability_from_admiralty("B")
MAX_EVENTS = 10
MAX_ATTRIBUTES = 50000
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_IPS = {IocType.IPV4, IocType.IPV6}
# Loại thuộc tính MISP -> (vị trí phần cần lấy trong giá trị "a|b", loại IOC chấp nhận)
_ATTRIBUTE_TYPES = {
    "ip-src": (0, _IPS),
    "ip-dst": (0, _IPS),
    "ip-src|port": (0, _IPS),
    "ip-dst|port": (0, _IPS),
    "domain": (0, {IocType.DOMAIN}),
    "hostname": (0, {IocType.DOMAIN}),
    "url": (0, {IocType.URL}),
    "md5": (0, {IocType.MD5}),
    "sha1": (0, {IocType.SHA1}),
    "sha256": (0, {IocType.SHA256}),
    "filename|md5": (1, {IocType.MD5}),
    "filename|sha1": (1, {IocType.SHA1}),
    "filename|sha256": (1, {IocType.SHA256}),
}
_TLP_TAGS = {
    "tlp:white": "TLP:CLEAR",
    "tlp:clear": "TLP:CLEAR",
    "tlp:green": "TLP:GREEN",
    "tlp:amber": "TLP:AMBER",
    "tlp:red": "TLP:RED",
}
_TLP_RANK = list(TLP_MARKINGS)
# Loại galaxy MISP -> kiểu STIX. Tên cluster của galaxy MITRE có hậu tố mã: "APT28 - G0007", "Emotet - S0367".
_GALAXY_KINDS = {
    "malpedia": "malware",
    "mitre-malware": "malware",
    "ransomware": "malware",
    "rat": "malware",
    "banker": "malware",
    "botnet": "malware",
    "stealer": "malware",
    "backdoor": "malware",
    "threat-actor": "intrusion-set",
    "mitre-intrusion-set": "intrusion-set",
    "mitre-attack-pattern": "attack-pattern",
}
_GALAXY_TAG = re.compile(r'misp-galaxy:([a-z0-9-]+)="([^"]{1,128})"')
_MITRE_SUFFIX = re.compile(r"(.+?)\s+-\s+([GST]\d{4}(?:\.\d{3})?)")


def _timestamp(meta: Any) -> int:
    try:
        return int(meta["timestamp"])
    except (KeyError, TypeError, ValueError):
        return 0


def latest_event_ids(manifest: Any, limit: int = MAX_EVENTS) -> list[str]:
    """Chọn `limit` sự kiện cập nhật gần nhất; bỏ khóa không phải uuid hợp lệ."""
    if not isinstance(manifest, dict):
        raise ValueError("manifest.json phải là object")
    ids = [uid for uid in manifest if isinstance(uid, str) and _UUID.fullmatch(uid)]
    return sorted(ids, key=lambda uid: (_timestamp(manifest[uid]), uid), reverse=True)[:limit]


def _event_tlp(event: dict) -> str:
    tags = [str(tag["name"]).strip().lower() for tag in event.get("Tag", [])]
    tlps = [tag for tag in tags if tag.startswith("tlp:")]
    if not tlps:
        return "TLP:CLEAR"  # CERT-FR công bố mọi IOC trong feed là TLP:CLEAR
    if any(tag not in _TLP_TAGS for tag in tlps):
        raise ValueError("Nhãn TLP không hỗ trợ (ví dụ amber+strict); bỏ cả sự kiện")
    return max((_TLP_TAGS[tag] for tag in tlps), key=_TLP_RANK.index)


def _attributes(event: dict) -> Iterator[dict]:
    yield from event.get("Attribute", [])
    for obj in event.get("Object", []):
        yield from obj.get("Attribute", [])


def _sighting(attr: dict, url: str, tlp: str) -> Sighting | None:
    rule = _ATTRIBUTE_TYPES.get(attr.get("type"))
    if attr.get("to_ids") not in (True, "1") or rule is None:
        return None
    index, allowed = rule
    ioc = normalize(str(attr["value"]).split("|")[index])
    if ioc.type not in allowed or (ioc.type is IocType.URL and urlsplit(ioc.value).username):
        return None
    # MISP ghi timestamp (epoch) = lần cập nhật thuộc tính gần nhất.
    seen = datetime.fromtimestamp(int(attr["timestamp"]), UTC)
    return Sighting(ioc, SOURCE, RELIABILITY, seen, seen, url, tlp)


def _galaxy_entity(tag: str) -> tuple[str, str, str] | None:
    """`misp-galaxy:mitre-attack-pattern="Phishing - T1566"` -> ("attack-pattern", "Phishing", "T1566")."""
    match = _GALAXY_TAG.fullmatch(tag.strip())
    kind = _GALAXY_KINDS.get(match.group(1)) if match else None
    if kind is None:
        return None
    value = match.group(2).strip()
    suffix = _MITRE_SUFFIX.fullmatch(value)
    if kind == "attack-pattern":
        if suffix is None or not suffix.group(2).startswith("T"):
            return None  # thiếu mã ATT&CK thì không xếp được vào heatmap
        return kind, suffix.group(1), suffix.group(2)
    return kind, suffix.group(1) if suffix else value, ""


def _event_entities(event: dict) -> list[tuple[str, str, str]]:
    tags = [tag.get("name") for tag in event.get("Tag") or ()]
    for galaxy in event.get("Galaxy") or ():
        tags += [cluster.get("tag_name") for cluster in galaxy.get("GalaxyCluster") or ()]
    found = (_galaxy_entity(tag) for tag in tags if isinstance(tag, str))
    return list(dict.fromkeys(item for item in found if item is not None))


def _events(raw: bytes) -> Iterator[tuple[dict, list[Sighting], int]]:
    """Từng sự kiện hợp lệ: (sự kiện, Sighting của nó, số thuộc tính)."""
    if len(raw) > MAX_EVENTS * MAX_BYTES:
        raise ValueError("Feed vượt giới hạn kích thước")
    events = json.loads(raw.decode("utf-8-sig"))["events"]
    total = 0
    for item in events:
        try:
            event = item["Event"]
            if not _UUID.fullmatch(str(event["uuid"])):
                raise ValueError("uuid sự kiện không hợp lệ")
            url = f"{FEED_BASE}{event['uuid']}.json"
            tlp = _event_tlp(event)
            attributes = list(_attributes(event))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        total += len(attributes)
        if total > MAX_ATTRIBUTES:
            raise ValueError("Feed vượt số thuộc tính cho phép")
        sightings = []
        for attr in attributes:
            try:
                sighting = _sighting(attr, url, tlp)
            except (KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError, OSError):
                continue
            if sighting is not None:
                sightings.append(sighting)
        yield event, sightings, len(attributes)


def parse_feed(raw: bytes) -> IocFeedResult:
    sightings: list[Sighting] = []
    total = 0
    for _, found, count in _events(raw):
        sightings += found
        total += count
    return IocFeedResult(tuple(sightings), total, total - len(sightings))


def parse_links(raw: bytes) -> tuple[Link, ...]:
    links = []
    for event, sightings, _ in _events(raw):
        try:
            entities = _event_entities(event)
        except (AttributeError, TypeError):
            continue  # galaxy hỏng chỉ làm mất quan hệ, không làm mất IOC
        links += [Link(s.ioc, kind, name, mitre_id) for s in sightings for kind, name, mitre_id in entities]
    return tuple(dict.fromkeys(links))
