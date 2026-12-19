"""Tải blocklist IP botnet C2 của Feodo Tracker; HTTP (robots, retry, ETag) dùng chung connectors/common."""

from connectors.common.fetch import Fetcher as BaseFetcher
from connectors.common.fetch import FetchError as FetchError
from connectors.common.fetch import NotModified as NotModified

FEED_URL = "https://feodotracker.abuse.ch/downloads/ipblocklist.json"


class Fetcher(BaseFetcher):
    feed_url = FEED_URL
    robots_url = "https://feodotracker.abuse.ch/robots.txt"
