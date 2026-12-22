"""Đọc phản hồi `urls/recent` của URLhaus thành Sighting (URL), và liên kết URL -> họ mã độc theo tag.

Hàm thuần, không gọi mạng. Dữ liệu feed là dữ liệu không tin cậy: chỉ lấy URL hợp lệ.
"""

import json
import re
from collections.abc import Iterator

from connectors.common.articles import MAX_BYTES, IocFeedResult
from connectors.scheduler.relations import Link
from connectors.threatfox.src.parse import utc
from phonghoa_core import IocType, normalize
from phonghoa_core.dedup import Sighting
from phonghoa_core.scoring import reliability_from_admiralty

SOURCE = "abuse.ch URLhaus"
PAGE_URL = "https://urlhaus.abuse.ch/"
# [CẦN KIỂM] Admiralty C là đề xuất: URL do cộng đồng gửi, cùng lý do với ThreatFox; nhóm duyệt lại.
RELIABILITY = reliability_from_admiralty("C")
VALID_DAYS = 90  # URLhaus chỉ giữ URL thêm trong 90 ngày ở bản xuất đầy đủ
MAX_ROWS = 1000
# URLhaus không có trường tên mã độc, chỉ có tag tự do ("elf", "32-bit", "mirai"...). Chỉ tag có trong bảng
# mới tạo quan hệ. Khóa: tag viết thường, bỏ dấu cách/./_/-. Giá trị: tên Malpedia (API get/families, xem
# 22/12/2026). Không có "qbot": Malpedia dùng tên này cho cả QakBot lẫn Bashlite.
TAG_MALWARE = {
    "agenttesla": "Agent Tesla",
    "amadey": "Amadey",
    "asyncrat": "AsyncRAT",
    "bashlite": "Bashlite",
    "gafgyt": "Bashlite",
    "clearfake": "ClearFake",
    "cobaltstrike": "Cobalt Strike",
    "dcrat": "DCRat",
    "dridex": "Dridex",
    "emotet": "Emotet",
    "heodo": "Emotet",
    "fakeupdates": "FAKEUPDATES",
    "socgholish": "FAKEUPDATES",
    "formbook": "Formbook",
    "hajime": "Hajime",
    "lummastealer": "Lumma Stealer",
    "mirai": "Mirai",
    "mozi": "Mozi",
    "njrat": "NjRAT",
    "qakbot": "QakBot",
    "quakbot": "QakBot",
    "quasarrat": "Quasar RAT",
    "redlinestealer": "RedLine Stealer",
    "remcos": "Remcos",
    "remcosrat": "Remcos",
    "rhadamanthys": "Rhadamanthys",
    "smokeloader": "SmokeLoader",
    "stealc": "Stealc",
    "vidar": "Vidar",
    "xworm": "XWorm",
}


def _rows(raw: bytes) -> tuple[int, Iterator[tuple[dict, Sighting]]]:
    if len(raw) > MAX_BYTES:
        raise ValueError("Feed vượt giới hạn kích thước")
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("URLhaus JSON phải là object")
    rows = [] if data.get("query_status") == "no_results" else data.get("urls")
    if data.get("query_status") not in ("ok", "no_results") or not isinstance(rows, list):
        raise ValueError("URLhaus không trả danh sách URL")
    if len(rows) > MAX_ROWS:
        raise ValueError("Feed vượt số dòng cho phép")

    def valid() -> Iterator[tuple[dict, Sighting]]:
        for row in rows:
            try:
                ioc = normalize(row["url"])
                seen = utc(row["date_added"])
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            if ioc.type is IocType.URL:
                yield row, Sighting(ioc, SOURCE, RELIABILITY, seen, seen, PAGE_URL)

    return len(rows), valid()


def parse_feed(raw: bytes) -> IocFeedResult:
    total, rows = _rows(raw)
    sightings = tuple(sighting for _, sighting in rows)
    return IocFeedResult(sightings, total, total - len(sightings))


def parse_links(raw: bytes) -> tuple[Link, ...]:
    _, rows = _rows(raw)
    links = []
    for row, sighting in rows:
        tags = row.get("tags")
        for tag in tags if isinstance(tags, list) else ():
            name = TAG_MALWARE.get(re.sub(r"[ ._-]", "", str(tag).lower()))
            if name is not None:
                links.append(Link(sighting.ioc, "malware", name))
    return tuple(dict.fromkeys(links))
