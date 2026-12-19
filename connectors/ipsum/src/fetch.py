"""Tải IPsum mức 5 (IP có trên >= 5 blacklist công khai); HTTP dùng chung connectors/common."""

from datetime import UTC, datetime

from connectors.common.fetch import Fetcher as BaseFetcher
from connectors.common.fetch import FetchError as FetchError
from connectors.common.fetch import NotModified as NotModified

# README IPsum gợi ý >= 3 cho danh sách chặn; mức 5 giữ IP được nhiều nguồn xác nhận (khoảng 4.300 IP/ngày).
LEVEL = 5
FEED_URL = f"https://raw.githubusercontent.com/stamparm/ipsum/master/levels/{LEVEL}.txt"
STAMP = b"# phonghoa-fetched-at: "


class Fetcher(BaseFetcher):
    feed_url = FEED_URL
    robots_url = "https://raw.githubusercontent.com/robots.txt"
    allow_missing_robots = True

    def fetch(self) -> bytes:
        # Tệp mức không ghi thời điểm. Ghi giờ tải vào đầu bản lưu để khi đọc lại cache cũ (HTTP 304,
        # nguồn lỗi) IOC vẫn mang đúng tuổi và bị giảm điểm theo thời gian, không được làm mới giả.
        body = super().fetch()
        return STAMP + datetime.now(UTC).isoformat(timespec="seconds").encode() + b"\n" + body
