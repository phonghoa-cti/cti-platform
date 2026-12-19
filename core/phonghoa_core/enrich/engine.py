"""Bộ máy làm giàu IOC (F03): chặn TLP, cache SQLite 24 giờ, rate limit từng provider, retry có giới hạn.

Thứ tự kiểm cho mỗi provider: TLP cho phép gửi ra ngoài? → provider hỗ trợ loại IOC? → có khóa API?
→ có đường gọi mạng? → cache còn hạn? → còn hạn mức? → gọi mạng (retry tối đa MAX_RETRIES lần).
Thiếu khóa hoặc chế độ mạng thật đang tắt thì provider trả trạng thái "disabled", không ném lỗi.
Mặc định KHÔNG gọi mạng thật: phải đặt PHONGHOA_ENRICH_LIVE=1 hoặc truyền `fetch` vào Enricher.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from phonghoa_core.enrich.providers import PROVIDERS, Provider
from phonghoa_core.ioc import Ioc

CACHE_TTL_SECONDS = 24 * 3600
SHAREABLE_TLPS = frozenset({"TLP:CLEAR", "TLP:GREEN"})  # AMBER, AMBER+STRICT, RED và TLP lạ đều bị chặn
LIVE_ENV = "PHONGHOA_ENRICH_LIVE"
HTTP_TIMEOUT_SECONDS = 10
MAX_BODY_BYTES = 5_000_000
MAX_RETRIES = 2
BACKOFF_SECONDS = 1.0
TRANSIENT_STATUSES = frozenset({429, 500, 502, 503, 504})
CACHEABLE_STATUSES = frozenset({"ok", "not_found"})

_SCHEMA = """
CREATE TABLE IF NOT EXISTS cache (
    provider TEXT NOT NULL, ioc_type TEXT NOT NULL, ioc_value TEXT NOT NULL,
    status TEXT NOT NULL, data TEXT NOT NULL, fetched_at REAL NOT NULL,
    PRIMARY KEY (provider, ioc_type, ioc_value)
);
CREATE TABLE IF NOT EXISTS calls (provider TEXT NOT NULL, ts REAL NOT NULL);
CREATE INDEX IF NOT EXISTS calls_by_provider ON calls (provider, ts);
"""


@dataclass(frozen=True)
class HttpRequest:
    provider: str
    ioc: Ioc
    url: str = field(repr=False)  # có thể chứa khóa API (Shodan), không cho lộ khi in/log
    headers: Mapping[str, str] = field(default_factory=dict, repr=False)


Fetch = Callable[[HttpRequest], tuple[int, bytes]]


@dataclass(frozen=True)
class ProviderResult:
    provider: str
    status: str  # ok | not_found | disabled | blocked_tlp | rate_limited | error
    data: dict = field(default_factory=dict)
    cached: bool = False
    message: str = ""


@dataclass(frozen=True)
class EnrichmentReport:
    ioc: Ioc
    tlp: str
    results: tuple[ProviderResult, ...]

    def get(self, provider: str) -> ProviderResult | None:
        return next((item for item in self.results if item.provider == provider), None)


class EnrichStore:
    """Một tệp SQLite giữ cache 24 giờ và nhật ký lượt gọi (rate limit đúng cả giữa các lần chạy CLI)."""

    def __init__(
        self,
        path: str | Path = ":memory:",
        *,
        now: Callable[[], float] = time.time,
        ttl_seconds: float = CACHE_TTL_SECONDS,
    ) -> None:
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._lock = threading.Lock()  # ponytail: một khóa chung; đủ cho tra cứu thủ công của analyst
        self._now = now
        self._ttl = ttl_seconds
        with self._lock, self._db:
            self._db.executescript(_SCHEMA)

    def get(self, provider: str, ioc: Ioc) -> tuple[str, dict] | None:
        with self._lock:
            row = self._db.execute(
                "SELECT status, data, fetched_at FROM cache WHERE provider=? AND ioc_type=? AND ioc_value=?",
                (provider, ioc.type.value, ioc.value),
            ).fetchone()
        if row is None or self._now() - row[2] >= self._ttl:
            return None
        return row[0], json.loads(row[1])

    def put(self, provider: str, ioc: Ioc, status: str, data: dict) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO cache VALUES (?, ?, ?, ?, ?, ?)",
                (provider, ioc.type.value, ioc.value, status, json.dumps(data), self._now()),
            )

    def try_acquire(self, provider: str, limits: tuple[tuple[int, int], ...]) -> bool:
        """Ghi một lượt gọi nếu mọi cửa sổ còn hạn mức; hết hạn mức thì trả False ngay (không chờ)."""
        now = self._now()
        with self._lock, self._db:
            for max_calls, period in limits:
                (count,) = self._db.execute(
                    "SELECT COUNT(*) FROM calls WHERE provider=? AND ts>?", (provider, now - period)
                ).fetchone()
                if count >= max_calls:
                    return False
            longest = max(period for _, period in limits)
            self._db.execute("DELETE FROM calls WHERE provider=? AND ts<=?", (provider, now - longest))
            self._db.execute("INSERT INTO calls VALUES (?, ?)", (provider, now))
        return True


def live_fetch(request: HttpRequest) -> tuple[int, bytes]:
    """Gọi HTTPS thật bằng urllib (stdlib), có timeout; giữ nguyên kiểm tra TLS mặc định."""
    headers = {"User-Agent": "phonghoa-enrich/0.1", **request.headers}
    req = urllib.request.Request(request.url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_SECONDS) as response:
            return response.status, response.read(MAX_BODY_BYTES)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(MAX_BODY_BYTES)


def fixture_fetch(directory: str | Path) -> Fetch:
    """Đọc phản hồi mẫu (giả lập) `<provider>_<loại IOC>.json`; không có tệp thì coi như HTTP 404."""
    root = Path(directory)

    def fetch(request: HttpRequest) -> tuple[int, bytes]:
        path = root / f"{request.provider}_{request.ioc.type.value}.json"
        return (200, path.read_bytes()) if path.is_file() else (404, b"{}")

    return fetch


class Enricher:
    def __init__(
        self,
        store: EnrichStore,
        *,
        providers: tuple[Provider, ...] = PROVIDERS,
        fetch: Fetch | None = None,
        env: Mapping[str, str] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._store = store
        self._providers = providers
        self._env = os.environ if env is None else env
        if fetch is None and self._env.get(LIVE_ENV) == "1":
            fetch = live_fetch
        self._fetch = fetch
        self._sleep = sleep

    def enrich(self, ioc: Ioc, tlp: str) -> EnrichmentReport:
        """Làm giàu một IOC đã chuẩn hóa. `tlp` là mức TLP cao nhất đang gắn với IOC."""
        applicable = [item for item in self._providers if ioc.type in item.ioc_types]
        if tlp not in SHAREABLE_TLPS:
            message = f"{tlp} không được gửi ra dịch vụ bên ngoài"
            results = tuple(ProviderResult(item.name, "blocked_tlp", message=message) for item in applicable)
        else:
            results = tuple(self._run(item, ioc) for item in applicable)
        return EnrichmentReport(ioc, tlp, results)

    def _run(self, provider: Provider, ioc: Ioc) -> ProviderResult:
        key = (self._env.get(provider.key_env) or "").strip() if provider.key_env else None
        if provider.key_env and not key:
            return ProviderResult(
                provider.name, "disabled", message=f"thiếu biến môi trường {provider.key_env}"
            )
        if self._fetch is None:
            return ProviderResult(provider.name, "disabled", message=f"gọi mạng thật đang tắt ({LIVE_ENV}=1)")
        cached = self._store.get(provider.name, ioc)
        if cached is not None:
            return ProviderResult(provider.name, cached[0], cached[1], cached=True)
        result = self._call(provider, ioc, key)
        if result.status in CACHEABLE_STATUSES:
            self._store.put(provider.name, ioc, result.status, result.data)
        return result

    def _call(self, provider: Provider, ioc: Ioc, key: str | None) -> ProviderResult:
        url, headers = provider.build(ioc, key)
        request = HttpRequest(provider.name, ioc, url, headers)
        problem = ""
        for attempt in range(MAX_RETRIES + 1):
            if attempt:
                self._sleep(BACKOFF_SECONDS * 2 ** (attempt - 1))
            if not self._store.try_acquire(provider.name, provider.limits):
                return ProviderResult(provider.name, "rate_limited", message="hết hạn mức gọi, thử lại sau")
            try:
                status, body = self._fetch(request)
            except OSError as exc:  # URLError, timeout, mất mạng; không in chi tiết vì có thể chứa URL
                problem = f"lỗi mạng {type(exc).__name__}"
                continue
            if status not in TRANSIENT_STATUSES:
                return _interpret(provider, status, body)
            problem = f"HTTP {status}"
        final = "rate_limited" if problem == "HTTP 429" else "error"
        return ProviderResult(provider.name, final, message=f"{problem} sau {MAX_RETRIES + 1} lần thử")


def _interpret(provider: Provider, status: int, body: bytes) -> ProviderResult:
    if status == 404:
        return ProviderResult(provider.name, "not_found", message="nguồn chưa có dữ liệu về IOC này")
    if status in (401, 403):
        return ProviderResult(provider.name, "error", message=f"HTTP {status}: khóa API bị từ chối")
    if status != 200:
        return ProviderResult(provider.name, "error", message=f"HTTP {status}")
    try:
        return ProviderResult(provider.name, "ok", provider.parse(json.loads(body)))
    except (ValueError, LookupError, TypeError, AttributeError):
        return ProviderResult(provider.name, "error", message="phản hồi không đúng định dạng")
