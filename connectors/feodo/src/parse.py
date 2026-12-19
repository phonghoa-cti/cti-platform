"""Đọc blocklist IP botnet C2 của Feodo Tracker (JSON) thành Sighting, và liên kết IP -> họ mã độc.

Hàm thuần, không gọi mạng. Dữ liệu feed là dữ liệu không tin cậy: chỉ lấy IP công khai hợp lệ,
dòng hỏng hoặc IP nội bộ bị bỏ qua và được đếm vào `skipped`.
"""

import json
import re
from collections.abc import Iterator
from datetime import UTC, datetime

from connectors.common.articles import MAX_BYTES, IocFeedResult
from connectors.feodo.src.fetch import FEED_URL
from connectors.scheduler.relations import Link
from phonghoa_core import Ioc, IocType, normalize
from phonghoa_core.dedup import Sighting
from phonghoa_core.scoring import reliability_from_admiralty

SOURCE = "abuse.ch Feodo Tracker"
# [CẦN KIỂM] Mức Admiralty B là đề xuất cho nguồn chuyên IOC có kiểm duyệt; nhóm duyệt lại.
RELIABILITY = reliability_from_admiralty("B")
MAX_ROWS = 20000
# Tên trong trường `malware` (viết thường) -> tên chuẩn. Nguồn: trang chủ Feodo Tracker
# (https://feodotracker.abuse.ch/, xem 19/12/2026): "Dridex, Emotet (aka Heodo), TrickBot, QakBot
# (aka QuakBot / Qbot) and BazarLoader (aka BazarBackdoor)"; Malpedia win.emotet (Geodo, Heodo) và
# win.qakbot (Oakboat, Pinkslipbot, Qbot, Quakbot). Tên không có trong bảng giữ nguyên như feed ghi.
MALWARE_NAMES = {
    "dridex": "Dridex",
    "emotet": "Emotet",
    "heodo": "Emotet",
    "geodo": "Emotet",
    "trickbot": "TrickBot",
    "qakbot": "QakBot",
    "quakbot": "QakBot",
    "qbot": "QakBot",
    "oakboat": "QakBot",
    "pinkslipbot": "QakBot",
    "bazarloader": "BazarLoader",
    "bazarbackdoor": "BazarLoader",
}
_MALWARE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,63}")


def _utc(value: str) -> datetime:
    """Nguồn ghi giờ UTC không kèm múi giờ, ví dụ '2026-12-01 10:00:00' hoặc '2026-12-18'."""
    parsed = datetime.fromisoformat(value.strip())
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _ip(raw: str) -> Ioc:
    ioc = normalize(raw)
    if ioc.type not in (IocType.IPV4, IocType.IPV6):
        raise ValueError("Không phải địa chỉ IP")
    return ioc


def _rows(raw: bytes) -> tuple[int, Iterator[tuple[dict, Sighting]]]:
    if len(raw) > MAX_BYTES:
        raise ValueError("Feed vượt giới hạn kích thước")
    rows = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(rows, list):
        raise ValueError("Feodo JSON phải là danh sách")
    if len(rows) > MAX_ROWS:
        raise ValueError("Feed vượt số dòng cho phép")

    def valid() -> Iterator[tuple[dict, Sighting]]:
        for row in rows:
            try:
                ioc = _ip(row["ip_address"])
                first = _utc(row["first_seen"])
                last = max(first, _utc(row["last_online"])) if row.get("last_online") else first
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            yield row, Sighting(ioc, SOURCE, RELIABILITY, first, last, FEED_URL)

    return len(rows), valid()


def parse_feed(raw: bytes) -> IocFeedResult:
    total, rows = _rows(raw)
    sightings = [sighting for _, sighting in rows]
    return IocFeedResult(tuple(sightings), total, total - len(sightings))


def malware_name(value: object) -> str | None:
    """Tên họ mã độc từ trường `malware`; trống, sai kiểu hoặc ký tự lạ -> None (không đoán)."""
    if not isinstance(value, str) or not _MALWARE_NAME.fullmatch(value.strip()):
        return None
    name = value.strip()
    return MALWARE_NAMES.get(name.lower(), name)


def parse_links(raw: bytes) -> tuple[Link, ...]:
    """Mỗi IP hợp lệ có trường `malware` -> liên kết `indicates` tới họ mã độc đó."""
    _, rows = _rows(raw)
    links = []
    for row, sighting in rows:
        name = malware_name(row.get("malware"))
        if name is not None:
            links.append(Link(sighting.ioc, "malware", name))
    return tuple(dict.fromkeys(links))
