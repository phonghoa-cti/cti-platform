"""Đọc IPsum (mỗi dòng một IP) thành Sighting.

Hàm thuần, không gọi mạng. Dòng đầu phải là dấu thời gian do fetch.py ghi; dòng '#' khác bị bỏ qua.
Dữ liệu feed là dữ liệu không tin cậy: chỉ lấy IP công khai hợp lệ, phần còn lại đếm vào `skipped`.
"""

from datetime import datetime

from connectors.common.articles import MAX_BYTES, IocFeedResult
from connectors.ipsum.src.fetch import FEED_URL, STAMP
from phonghoa_core import IocType, normalize
from phonghoa_core.dedup import Sighting
from phonghoa_core.scoring import reliability_from_admiralty

SOURCE = "IPsum (stamparm)"
# [CẦN KIỂM] Mức Admiralty C là đề xuất cho nguồn tổng hợp tự động 30+ blacklist (có cả máy quét
# nghiên cứu như Censys); nhóm duyệt lại.
RELIABILITY = reliability_from_admiralty("C")
MAX_ROWS = 50000


def parse_feed(raw: bytes) -> IocFeedResult:
    if len(raw) > MAX_BYTES:
        raise ValueError("Feed vượt giới hạn kích thước")
    head, _, body = raw.decode("utf-8-sig").partition("\n")
    if not head.startswith(STAMP.decode()):
        raise ValueError("Thiếu thời điểm tải")
    seen = datetime.fromisoformat(head[len(STAMP) :].strip())
    if seen.tzinfo is None:
        raise ValueError("Thời điểm tải phải có múi giờ")
    rows = [line.strip() for line in body.splitlines() if line.strip() and not line.startswith("#")]
    if len(rows) > MAX_ROWS:
        raise ValueError("Feed vượt số dòng cho phép")
    sightings = []
    for row in rows:
        try:
            ioc = normalize(row)
        except ValueError:
            continue
        if ioc.type in (IocType.IPV4, IocType.IPV6):
            sightings.append(Sighting(ioc, SOURCE, RELIABILITY, seen, seen, FEED_URL))
    return IocFeedResult(tuple(sightings), len(rows), len(rows) - len(sightings))
