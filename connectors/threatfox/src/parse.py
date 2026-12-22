"""Đọc phản hồi `get_iocs` của ThreatFox thành Sighting, và liên kết IOC -> họ mã độc.

Hàm thuần, không gọi mạng. Dữ liệu feed là dữ liệu không tin cậy: chỉ lấy IOC hợp lệ, đúng loại đã khai;
dòng hỏng, IP nội bộ, loại không hỗ trợ và IOC có confidence_level thấp được đếm vào `skipped`.
"""

import json
from collections.abc import Iterator
from datetime import UTC, datetime

from connectors.common.articles import MAX_BYTES, IocFeedResult
from connectors.feodo.src.parse import malware_name
from connectors.scheduler.relations import Link
from phonghoa_core import Ioc, IocType, normalize
from phonghoa_core.dedup import Sighting
from phonghoa_core.scoring import reliability_from_admiralty

SOURCE = "abuse.ch ThreatFox"
PAGE_URL = "https://threatfox.abuse.ch/"
# [CẦN KIỂM] Admiralty C là đề xuất: IOC do cộng đồng gửi, thấp hơn Feodo (B); nhóm duyệt lại.
RELIABILITY = reliability_from_admiralty("C")
VALID_DAYS = 180  # ThreatFox tự cho IOC hết hạn sau 6 tháng
MIN_CONFIDENCE = 50  # mức mặc định khi gửi IOC; thấp hơn nghĩa là người gửi tự thấy chưa chắc
MAX_ROWS = 20000
IP_TYPES = (IocType.IPV4, IocType.IPV6)
TYPES = {
    "ip:port": IP_TYPES,
    "domain": (IocType.DOMAIN,),
    "url": (IocType.URL,),
    "md5_hash": (IocType.MD5,),
    "sha1_hash": (IocType.SHA1,),
    "sha256_hash": (IocType.SHA256,),
}


def utc(value: str) -> datetime:
    """abuse.ch ghi '2026-12-20 10:00:00 UTC'."""
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=UTC)


def _ioc(row: dict) -> Ioc:
    kind, value = row["ioc_type"], row["ioc"]
    if kind == "ip:port":
        value = value.rsplit(":", 1)[0].strip("[]")
    ioc = normalize(value)
    if ioc.type not in TYPES[kind]:
        raise ValueError("Giá trị không khớp ioc_type")
    return ioc


def _rows(raw: bytes) -> tuple[int, Iterator[tuple[dict, Sighting]]]:
    if len(raw) > MAX_BYTES:
        raise ValueError("Feed vượt giới hạn kích thước")
    data = json.loads(raw.decode("utf-8-sig"))
    if (
        not isinstance(data, dict)
        or data.get("query_status") != "ok"
        or not isinstance(data.get("data"), list)
    ):
        raise ValueError("ThreatFox không trả danh sách IOC")
    rows = data["data"]
    if len(rows) > MAX_ROWS:
        raise ValueError("Feed vượt số dòng cho phép")

    def valid() -> Iterator[tuple[dict, Sighting]]:
        for row in rows:
            try:
                if int(row["confidence_level"]) < MIN_CONFIDENCE:
                    continue
                ioc = _ioc(row)
                first = utc(row["first_seen"])
                last = max(first, utc(row["last_seen"])) if row.get("last_seen") else first
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            yield row, Sighting(ioc, SOURCE, RELIABILITY, first, last, PAGE_URL)

    return len(rows), valid()


def parse_feed(raw: bytes) -> IocFeedResult:
    total, rows = _rows(raw)
    sightings = tuple(sighting for _, sighting in rows)
    return IocFeedResult(sightings, total, total - len(sightings))


def parse_compromised(raw: bytes) -> frozenset[Ioc]:
    """IOC là tài sản hợp pháp bị chiếm quyền: vẫn thu thập để tra cứu, nhưng không được đưa vào blocklist.

    Cùng IOC có dòng ghi bị chiếm, dòng ghi không thì coi là bị chiếm (thà sót còn hơn chặn nhầm nạn nhân).
    """
    _, rows = _rows(raw)
    return frozenset(sighting.ioc for row, sighting in rows if _is_compromised(row))


def _is_compromised(row: dict) -> bool:
    tags = row.get("tags")
    tagged = isinstance(tags, list) and any(str(tag).lower() == "compromised" for tag in tags)
    return bool(row.get("is_compromised")) or tagged


def parse_links(raw: bytes) -> tuple[Link, ...]:
    """Tên họ mã độc lấy từ `malware_printable` (tên Malpedia); "Unknown ..." thì không tạo quan hệ."""
    _, rows = _rows(raw)
    links = []
    for row, sighting in rows:
        name = malware_name(row.get("malware_printable"))
        if name is not None and not name.lower().startswith("unknown"):
            links.append(Link(sighting.ioc, "malware", name))
    return tuple(dict.fromkeys(links))
