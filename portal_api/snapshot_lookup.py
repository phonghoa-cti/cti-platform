"""W02: nguồn tra cứu IOC đọc ảnh chụp F07 do scheduler ghi (``--sync-snapshot``).

Dùng CHUNG tệp với F06/F07 (cùng dạng dòng, cùng ``related``) nên điểm trên trang tra cứu trùng điểm trên
blocklist và dashboard. Fail-closed: tệp thiếu, JSON hỏng, ``generated_at`` quá cũ hoặc ở tương lai, hay
dòng của chính IOC đang hỏi bị hỏng đều raise ``LookupUnavailable`` (API trả 503), không thành "không thấy".
Lọc TLP ngay tại adapter (vai IT không nhận nguồn/quan hệ AMBER/RED); ``LookupService`` vẫn hậu kiểm lần nữa.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

from phonghoa_core import Ioc, normalize
from portal_api.export import _record_from_row, _utc
from portal_api.ioc_lookup import LookupRecord, LookupUnavailable, RelatedFact

CLOCK_SKEW = timedelta(minutes=5)

_Parsed = tuple[datetime, dict[Ioc, LookupRecord], frozenset[Ioc]]


class SnapshotLookupPort:
    """``IocLookupPort`` trên ảnh chụp JSON; chỉ đọc lại khi tệp đổi (mtime/kích thước)."""

    def __init__(
        self, path: str | Path, *, max_age: timedelta, clock: Callable[[], datetime] | None = None
    ) -> None:
        self.path = Path(path)
        self._max_age = max_age
        self._clock = clock or (lambda: datetime.now(UTC))
        self._cached: tuple[tuple[int, int], _Parsed] | None = None

    def check(self) -> tuple[datetime, int]:
        """Kiểm ảnh chụp dùng được không; trả (generated_at, số IOC). Lỗi -> LookupUnavailable."""
        generated_at, records, _ = self._fresh()
        return generated_at, len(records)

    def lookup(self, ioc: Ioc, allowed_tlps: frozenset[str]) -> LookupRecord | None:
        _, records, broken = self._fresh()
        if ioc in broken:
            raise LookupUnavailable("IOC snapshot row is invalid")
        record = records.get(ioc)
        if record is None or record.record_tlp not in allowed_tlps:
            return None
        return replace(
            record,
            sources=tuple(item for item in record.sources if item.tlp in allowed_tlps),
            related=tuple(item for item in record.related if item.tlp in allowed_tlps),
        )

    def _fresh(self) -> _Parsed:
        parsed = self._load()
        now = self._clock()
        if not now - self._max_age <= parsed[0] <= now + CLOCK_SKEW:
            raise LookupUnavailable("IOC snapshot is stale or from the future")
        return parsed

    def _load(self) -> _Parsed:
        try:
            stat = self.path.stat()
            key = (stat.st_mtime_ns, stat.st_size)
            if self._cached is None or self._cached[0] != key:
                self._cached = (key, _parse(self.path.read_text(encoding="utf-8")))
        except (OSError, KeyError, TypeError, ValueError) as exc:
            raise LookupUnavailable("IOC snapshot is missing or invalid") from exc
        return self._cached[1]


def _parse(text: str) -> _Parsed:
    data = json.loads(text)
    if not isinstance(data, dict) or not isinstance(data.get("iocs"), list):
        raise ValueError("snapshot must be an object with an 'iocs' list")
    generated_at = _utc(data["generated_at"])
    records: dict[Ioc, LookupRecord] = {}
    broken: set[Ioc] = set()
    for row in data["iocs"]:
        try:
            ioc = normalize(row["value"])
        except (KeyError, TypeError, ValueError):
            continue  # không biết là IOC nào (hoặc IP nội bộ): không ảnh hưởng tra cứu IOC khác
        try:
            related = tuple(
                RelatedFact(item["kind"], item["value"], item["tlp"]) for item in row.get("related", ())
            )
            record = replace(_record_from_row(row, generated_at), related=related)
        except (AttributeError, KeyError, TypeError, ValueError):
            broken.add(ioc)
            continue
        records.setdefault(ioc, record)  # mỗi IOC một dòng như F07; dòng trùng sau bị bỏ
    return generated_at, records, frozenset(broken)
