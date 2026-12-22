"""Tải IOC mới của ThreatFox qua API có khóa; HTTP (retry, giới hạn) dùng chung connectors/common.

Khóa abuse.ch chỉ đọc từ biến môi trường ABUSECH_AUTH_KEY, chỉ gửi trong header `Auth-Key` tới đúng URL API.
Khóa không nằm trong URL, log hay thông báo lỗi. Thiếu khóa thì dừng, không tải nặc danh.
"""

import json
import os
import re
from urllib.request import Request

from connectors.common.fetch import Fetcher as BaseFetcher
from connectors.common.fetch import FetchError as FetchError

KEY_ENV = "ABUSECH_AUTH_KEY"
FEED_URL = "https://threatfox-api.abuse.ch/api/v1/"
DAYS = 1  # API cho 1-7 ngày; 1 ngày để phản hồi nằm dưới giới hạn 2 MiB của fetcher dùng chung
_KEY = re.compile(r"[A-Za-z0-9_-]{8,256}")


def _auth_key() -> str:
    key = os.environ.get(KEY_ENV, "").strip()
    # Kiểm trước vì http.client đưa nguyên giá trị header sai vào thông báo lỗi.
    if not _KEY.fullmatch(key):
        raise FetchError(f"{KEY_ENV} trống hoặc sai định dạng; không tải nặc danh")
    return key


class AbuseChFetcher(BaseFetcher):
    """Fetcher cho API abuse.ch: thêm khóa vào đúng yêu cầu gọi API, không thêm vào yêu cầu robots.txt."""

    post_body: bytes | None = None

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._send = self.open_url
        self.open_url = self._open_with_key

    def _open_with_key(self, request: Request, timeout: float):
        if request.full_url == self.feed_url:
            request.add_unredirected_header("Auth-Key", _auth_key())
            if self.post_body is not None:
                request.data = self.post_body
                request.add_header("Content-Type", "application/json")
        return self._send(request, timeout=timeout)

    def fetch(self) -> bytes:
        key = _auth_key().encode()
        body = super().fetch()
        if key in body:  # phản hồi được lưu vào cache trên đĩa
            raise FetchError("Phản hồi chứa khóa; không lưu")
        return body


class Fetcher(AbuseChFetcher):
    feed_url = FEED_URL
    # threatfox-api.abuse.ch/robots.txt chuyển hướng 301 về trang tài liệu, không có quy tắc riêng.
    robots_url = "https://threatfox.abuse.ch/robots.txt"
    post_body = json.dumps({"query": "get_iocs", "days": DAYS}).encode()
