"""Tải URL phát tán mã độc mới của URLhaus qua API có khóa (header Auth-Key, xem connectors/threatfox)."""

from connectors.threatfox.src.fetch import AbuseChFetcher
from connectors.threatfox.src.fetch import FetchError as FetchError

FEED_URL = "https://urlhaus-api.abuse.ch/v1/urls/recent/"  # tối đa 1.000 URL trong 3 ngày gần nhất


class Fetcher(AbuseChFetcher):
    feed_url = FEED_URL
    # Đọc robots của trang tài liệu. robots.txt của chính máy chủ API ghi "Disallow: /", nên sources.toml để
    # terms_confirmed = false: nguồn KHÔNG chạy live cho tới khi chủ quyết định (xem SOURCE.md).
    robots_url = "https://urlhaus.abuse.ch/robots.txt"
