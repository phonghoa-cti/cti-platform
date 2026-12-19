"""Tải feed MISP công khai của CERT-FR: manifest.json rồi vài sự kiện mới nhất (mỗi sự kiện một tệp JSON)."""

import json

from connectors.certfr.src.parse import FEED_BASE, latest_event_ids
from connectors.common.fetch import Fetcher as BaseFetcher
from connectors.common.fetch import FetchError as FetchError
from connectors.common.fetch import NotModified as NotModified


class Fetcher(BaseFetcher):
    feed_url = FEED_BASE + "manifest.json"
    robots_url = "https://misp.cert.ssi.gouv.fr/robots.txt"
    # Quan sát 19/12/2026: robots.txt trả 404 (kho tệp tĩnh), tức không có quy tắc hạn chế.
    allow_missing_robots = True

    def fetch(self) -> bytes:
        """ETag áp cho manifest: manifest chưa đổi thì ném NotModified, không tải lại sự kiện."""
        manifest = json.loads(super().fetch())
        # uuid đã kiểm bằng regex nên không thể chèn đường dẫn lạ từ manifest (dữ liệu không tin cậy).
        events = [json.loads(self._get(f"{FEED_BASE}{uuid}.json")) for uuid in latest_event_ids(manifest)]
        return json.dumps({"events": events}, ensure_ascii=False).encode("utf-8")
