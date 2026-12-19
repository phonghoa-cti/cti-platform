"""Đọc blocklist IP botnet C2 của Feodo Tracker (JSON) thành Sighting.

Hàm thuần, không gọi mạng. Dữ liệu feed là dữ liệu không tin cậy: chỉ lấy IP công khai hợp lệ,
dòng hỏng hoặc IP nội bộ bị bỏ qua và được đếm vào `skipped`.
"""

import json
from datetime import UTC, datetime

from connectors.common.articles import MAX_BYTES, IocFeedResult
from connectors.feodo.src.fetch import FEED_URL
from phonghoa_core import Ioc, IocType, normalize
from phonghoa_core.dedup import Sighting
from phonghoa_core.scoring import reliability_from_admiralty

SOURCE = "abuse.ch Feodo Tracker"
# [CẦN KIỂM] Mức Admiralty B là đề xuất cho nguồn chuyên IOC có kiểm duyệt; nhóm duyệt lại.
RELIABILITY = reliability_from_admiralty("B")
MAX_ROWS = 20000


def _utc(value: str) -> datetime:
    """Nguồn ghi giờ UTC không kèm múi giờ, ví dụ '2026-12-01 10:00:00' hoặc '2026-12-18'."""
    parsed = datetime.fromisoformat(value.strip())
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _ip(raw: str) -> Ioc:
    ioc = normalize(raw)
    if ioc.type not in (IocType.IPV4, IocType.IPV6):
        raise ValueError("Không phải địa chỉ IP")
    return ioc


def parse_feed(raw: bytes) -> IocFeedResult:
    if len(raw) > MAX_BYTES:
        raise ValueError("Feed vượt giới hạn kích thước")
    rows = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(rows, list):
        raise ValueError("Feodo JSON phải là danh sách")
    if len(rows) > MAX_ROWS:
        raise ValueError("Feed vượt số dòng cho phép")
    sightings = []
    for row in rows:
        try:
            ioc = _ip(row["ip_address"])
            first = _utc(row["first_seen"])
            last = max(first, _utc(row["last_online"])) if row.get("last_online") else first
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        sightings.append(Sighting(ioc, SOURCE, RELIABILITY, first, last, FEED_URL))
    return IocFeedResult(tuple(sightings), len(rows), len(rows) - len(sightings))
