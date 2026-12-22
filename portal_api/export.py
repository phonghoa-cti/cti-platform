"""F07: chọn IOC đủ điều kiện xuất và dựng các định dạng blocklist, Suricata, Sigma, STIX.

Mọi định dạng dùng CHUNG một bộ lọc ``select_iocs``:
- chỉ TLP:CLEAR/GREEN: đi qua đúng luồng hậu kiểm TLP của tra cứu W02 với vai IT;
- luôn loại allowlist mặc định của ``phonghoa_core`` và tài sản của chính doanh nghiệp (W04);
- điểm (tính bằng ``phonghoa_core.score`` qua ``LookupService``) phải >= ngưỡng.
Nhờ vậy điểm trên blocklist luôn trùng điểm analyst thấy ở trang tra cứu.
"""

from __future__ import annotations

import csv
import io
import json
import logging
import re
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Protocol
from urllib.parse import SplitResult, urlsplit

from phonghoa_core import Ioc, IocType, normalize
from portal_api.ioc_lookup import (
    IT_TLPS,
    AssetSnapshotPort,
    InvalidIoc,
    LookupRecord,
    LookupService,
    LookupUnavailable,
    SourceFact,
)

LOGGER = logging.getLogger(__name__)

EXPORT_TLPS = IT_TLPS  # TLP:CLEAR/GREEN; AMBER/RED không bao giờ ra khỏi hệ thống qua F07
MIN_SCORE_FLOOR = 20  # F04: điểm < 20 không xuất
DEFAULT_MIN_SCORE = 60
HASH_TYPES = frozenset({IocType.MD5, IocType.SHA1, IocType.SHA256})
ALL_TYPES = frozenset(IocType)
BLOCKLIST_TYPES = {
    "ipv4": frozenset({IocType.IPV4}),
    "domain": frozenset({IocType.DOMAIN}),
    "url": frozenset({IocType.URL}),
    "hash": HASH_TYPES,
}
SURICATA_TYPES = frozenset({IocType.IPV4, IocType.DOMAIN, IocType.URL})
SIGMA_TYPES = frozenset({IocType.DOMAIN, IocType.URL}) | HASH_TYPES
# Dải sid riêng của Phong Hỏa, nằm trong vùng 1.000.000–1.999.999 dành cho luật cục bộ.
SURICATA_SID_BASE = 1_600_000
SURICATA_SID_LAST = 1_699_999
EXPORT_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "https://phonghoa.invalid/f07-export")
# Định nghĩa TLP chuẩn của STIX 2.1 (TLP:CLEAR tương ứng TLP:WHITE cũ).
STIX_TLP_MARKINGS = {
    "TLP:CLEAR": "marking-definition--613f2e26-407d-48c7-9eca-b8e91df99dc9",
    "TLP:GREEN": "marking-definition--34098fce-860f-48ae-8e50-ebd3cc5e41da",
}
STIX_PATTERN_PATHS = {
    IocType.IPV4: "ipv4-addr:value",
    IocType.IPV6: "ipv6-addr:value",
    IocType.DOMAIN: "domain-name:value",
    IocType.URL: "url:value",
    IocType.EMAIL: "email-addr:value",
    IocType.MD5: "file:hashes.MD5",
    IocType.SHA1: "file:hashes.'SHA-1'",
    IocType.SHA256: "file:hashes.'SHA-256'",
}
SYSMON_HASH_NAMES = {IocType.MD5: "MD5", IocType.SHA1: "SHA1", IocType.SHA256: "SHA256"}
CSV_HEADER = ("type", "value", "score", "tlp", "first_seen", "last_seen", "sources")
_IT_ROLE = frozenset({"it"})
_UNSAFE_TEXT = re.compile(r"[^A-Za-z0-9 ._:/,=-]")


@dataclass(frozen=True)
class ExportItem:
    """Một IOC đã qua bộ lọc F07, kèm điểm và TLP đầu ra."""

    ioc: Ioc
    score: int
    tlp: str
    sources: tuple[str, ...]
    first_seen: datetime
    last_seen: datetime
    added_at: datetime | None = None  # ngày thêm vào TAXII; select_iocs luôn điền


@dataclass(frozen=True)
class ExportRecord(LookupRecord):
    """Bản ghi tra cứu kèm lúc hệ thống nhận IOC hoặc nhận lần thấy mới nhất."""

    added_at: datetime


@dataclass(frozen=True)
class ExportSnapshot:
    """Ảnh chụp IOC tại một thời điểm; điểm decay được tính theo ``generated_at``."""

    generated_at: datetime
    records: tuple[LookupRecord, ...]


class IocExportPort(Protocol):
    def snapshot(self) -> ExportSnapshot: ...


class JsonSnapshotPort:
    """Đọc ảnh chụp IOC (JSON) do job đồng bộ ghi ra; chỉ đọc lại khi tệp đổi (mtime/kích thước).

    Dạng tệp: ``{"generated_at": "...Z", "iocs": [{"value", "tlp", "sources": [{"id", "name",
    "reliability", "first_seen", "last_seen", "tlp", "added_at"}]}]}``. Dòng hỏng hoặc IP nội bộ bị bỏ qua.
    Thiếu ``added_at`` thì coi như vừa nhận lúc ``generated_at``: client TAXII nhận thừa chứ không bỏ lỡ.
    Dòng có ``no_export`` (tài sản hợp pháp bị chiếm quyền) không bao giờ được xuất; tra cứu W02 vẫn thấy.
    Job ghi tệp nên ghi ra tệp tạm rồi đổi tên để không bị đọc dở.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._cached: tuple[tuple[int, int], ExportSnapshot] | None = None

    def snapshot(self) -> ExportSnapshot:
        stat = self.path.stat()
        key = (stat.st_mtime_ns, stat.st_size)
        if self._cached is None or self._cached[0] != key:
            self._cached = (key, self._load())
        return self._cached[1]

    def _load(self) -> ExportSnapshot:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("iocs"), list):
            raise ValueError("snapshot must be an object with an 'iocs' list")
        generated_at = _utc(data["generated_at"])
        records: list[LookupRecord] = []
        skipped = 0
        for row in data["iocs"]:
            try:
                if row.get("no_export"):
                    continue
                records.append(_record_from_row(row, generated_at))
            except (AttributeError, KeyError, TypeError, ValueError):
                skipped += 1
        if skipped:
            LOGGER.warning("F07 snapshot: bỏ %d dòng IOC không hợp lệ hoặc IP nội bộ", skipped)
        return ExportSnapshot(generated_at, tuple(records))


def _utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("timestamp must carry a timezone")
    return parsed.astimezone(UTC)


def _record_from_row(row: dict, as_of: datetime) -> LookupRecord:
    sources = tuple(
        SourceFact(
            source_id=item["id"],
            name=item["name"],
            reliability=item["reliability"],
            first_seen=_utc(item["first_seen"]),
            last_seen=_utc(item["last_seen"]),
            tlp=item["tlp"],
        )
        for item in row["sources"]
    )
    stamps = (_utc(item["added_at"]) if item.get("added_at") else as_of for item in row["sources"])
    added = max(stamps, default=as_of)
    return ExportRecord(normalize(row["value"]), row["tlp"], sources, (), (), as_of, added)


class _RecordPort:
    def __init__(self, records: dict[Ioc, LookupRecord]) -> None:
        self._records = records

    def lookup(self, ioc: Ioc, allowed_tlps: frozenset[str]) -> LookupRecord | None:
        return self._records.get(ioc)


class _FrozenAssets:
    """Dùng một ảnh chụp tài sản cho cả lượt xuất thay vì đọc SQLite cho từng IOC."""

    def __init__(self, snapshot: AssetSnapshotPort) -> None:
        self._snapshot = snapshot

    def snapshot(self) -> AssetSnapshotPort:
        return self._snapshot


def select_iocs(
    records: Iterable[LookupRecord], *, min_score: int, assets: AssetSnapshotPort | None = None
) -> list[ExportItem]:
    """Bộ lọc chung của F07; trả danh sách đã sắp theo (loại, giá trị) để đầu ra ổn định.

    ``assets`` là ảnh chụp tài sản W04 của doanh nghiệp: IOC trùng tài sản không bao giờ được xuất.
    """
    if isinstance(min_score, bool) or not MIN_SCORE_FLOOR <= min_score <= 100:
        raise ValueError(f"min_score phải nằm trong [{MIN_SCORE_FLOOR}, 100]")
    by_ioc: dict[Ioc, LookupRecord] = {}
    for record in records:
        by_ioc.setdefault(record.ioc, record)  # mỗi IOC một dòng; dòng trùng sau bị bỏ
    service = LookupService(
        _RecordPort(by_ioc), asset_store=None if assets is None else _FrozenAssets(assets)
    )
    items = [_exportable(service, record, min_score) for record in by_ioc.values()]
    return sorted((item for item in items if item is not None), key=lambda i: (i.ioc.type, i.ioc.value))


def _exportable(service: LookupService, record: LookupRecord, min_score: int) -> ExportItem | None:
    ioc = record.ioc
    try:
        view = service.lookup(ioc.value, _IT_ROLE)
    except (InvalidIoc, LookupUnavailable):
        return None  # bản ghi hỏng chỉ làm mất IOC đó, không làm hỏng cả danh sách
    if view.state != "found" or view.score is None or view.tlp not in EXPORT_TLPS:
        return None
    if view.score.value < min_score:
        return None
    last_seen = max(source.last_seen for source in view.sources)
    return ExportItem(
        ioc=ioc,
        score=view.score.value,
        tlp=view.tlp,
        sources=tuple(source.name for source in view.sources),
        first_seen=min(source.first_seen for source in view.sources),
        last_seen=last_seen,
        added_at=max(getattr(record, "added_at", record.as_of), last_seen),
    )


def stix_time(value: datetime) -> str:
    """Mốc STIX/TAXII: UTC, chính xác tới mili giây, hậu tố Z."""
    value = value.astimezone(UTC)
    return value.strftime("%Y-%m-%dT%H:%M:%S.") + f"{value.microsecond // 1000:03d}Z"


def render_txt(items: Iterable[ExportItem]) -> str:
    """Mỗi dòng một giá trị, không defang: dạng firewall đọc trực tiếp được."""
    return "".join(f"{item.ioc.value}\n" for item in items)


def render_csv(items: Iterable[ExportItem]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_HEADER)
    for item in items:
        writer.writerow(
            (
                item.ioc.type.value,
                _csv_cell(item.ioc.value),
                item.score,
                item.tlp,
                stix_time(item.first_seen),
                stix_time(item.last_seen),
                _csv_cell("; ".join(item.sources)),
            )
        )
    return buffer.getvalue()


def _csv_cell(text: str) -> str:
    """Chặn CSV injection khi mở bằng Excel: ô bắt đầu bằng ký tự công thức được thêm dấu '."""
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def render_suricata(items: Iterable[ExportItem]) -> str:
    """Luật ``alert`` đơn giản; hash và URL HTTPS bỏ qua vì Suricata không thấy được (dùng Sigma)."""
    lines: list[str] = []
    sid = SURICATA_SID_BASE
    for item in items:
        match = _suricata_match(item.ioc)
        if match is None:
            continue
        if sid > SURICATA_SID_LAST:
            raise ValueError("Vượt dải sid riêng của Phong Hỏa")
        header, options = match
        msg = _safe_text(
            f"PHONGHOA F07 {item.ioc.type.value} {item.ioc.value} score={item.score} "
            f"src={','.join(item.sources)}"
        )
        lines.append(f'{header} (msg:"{msg}"; {options}sid:{sid}; rev:1;)\n')
        sid += 1
    return "".join(lines)


def _suricata_match(ioc: Ioc) -> tuple[str, str] | None:
    if ioc.type is IocType.IPV4:
        return f"alert ip $HOME_NET any <> {ioc.value} any", ""
    if ioc.type is IocType.DOMAIN:
        # dotprefix: ".evil.example" khớp evil.example và tên miền con, không khớp xevil.example.
        content = _suricata_content("." + ioc.value)
        options = f'dns.query; dotprefix; content:"{content}"; nocase; endswith; '
        return "alert dns $HOME_NET any -> any any", options
    if ioc.type is IocType.URL:
        parts = urlsplit(ioc.value)
        if parts.scheme != "http" or not parts.hostname:
            return None
        uri = parts.path + (f"?{parts.query}" if parts.query else "")
        options = (
            f'http.host; content:"{_suricata_content(parts.hostname)}"; nocase; startswith; endswith; '
            f'http.uri; content:"{_suricata_content(uri)}"; startswith; '
        )
        return "alert http $HOME_NET any -> any any", options
    return None


def _suricata_content(text: str) -> str:
    """Ký tự phá cú pháp luật (" ; \\ |) và ký tự ngoài ASCII in được viết dạng hex |..|."""
    out: list[str] = []
    for char in text:
        if char in '";\\|' or not 32 <= ord(char) < 127:
            out.append("|" + " ".join(f"{byte:02X}" for byte in char.encode("utf-8")) + "|")
        else:
            out.append(char)
    return "".join(out)


def _safe_text(text: str) -> str:
    """Tên nguồn đến từ feed (không tin cậy): chỉ giữ ký tự an toàn khi đặt trong msg."""
    return _UNSAFE_TEXT.sub("", text)[:200]


def render_sigma(items: Iterable[ExportItem], *, today: date) -> str:
    """Tối đa 3 luật (dns, proxy, hash) trong một tệp YAML nhiều document; loại nào trống thì bỏ."""
    items = list(items)
    domains = [item.ioc.value for item in items if item.ioc.type is IocType.DOMAIN]
    urls = [urlsplit(item.ioc.value) for item in items if item.ioc.type is IocType.URL]
    hashes = [
        f"{SYSMON_HASH_NAMES[item.ioc.type]}={item.ioc.value}"
        for item in items
        if item.ioc.type in HASH_TYPES
    ]
    rules = []
    if domains:
        detection = {
            "exact": {"query": domains},
            "subdomain": {"query|endswith": ["." + value for value in domains]},
            "condition": "exact or subdomain",
        }
        rules.append(
            _sigma_rule("dns", "DNS query to scored IOC domain", {"category": "dns"}, detection, today)
        )
    if urls:
        detection = {
            f"url_{index}": {"cs-host": parts.hostname or "", "c-uri|contains": _path_query(parts)}
            for index, parts in enumerate(urls, start=1)
        }
        detection["condition"] = "1 of url_*"
        rules.append(
            _sigma_rule("proxy", "Proxy request to scored IOC URL", {"category": "proxy"}, detection, today)
        )
    if hashes:
        detection = {"selection": {"Hashes|contains": hashes}, "condition": "selection"}
        logsource = {"category": "process_creation", "product": "windows"}
        rules.append(
            _sigma_rule("hash", "Process image matches scored IOC hash", logsource, detection, today)
        )
    return "---\n".join(rules)


def _path_query(parts: SplitResult) -> str:
    return (parts.path or "/") + (f"?{parts.query}" if parts.query else "")


def _sigma_rule(kind: str, title: str, logsource: dict, detection: dict, today: date) -> str:
    rule = {
        "title": f"Phong Hoa F07 - {title}",
        "id": str(uuid.uuid5(EXPORT_NAMESPACE, f"sigma:{kind}")),
        "status": "experimental",
        "description": "Auto-generated by Phong Hoa F07 from scored TLP:CLEAR/GREEN indicators.",
        "author": "Phong Hoa F07",
        "date": today.isoformat(),
        "logsource": logsource,
        "detection": detection,
        "falsepositives": ["Shared or expired infrastructure still listed as an indicator"],
        "level": "high",
    }
    return "".join(line + "\n" for line in _yaml_lines(rule, 0))


def _yaml_lines(value: dict | list, indent: int) -> list[str]:
    """YAML khối tối giản: khóa do code đặt, mọi giá trị là chuỗi JSON (cũng là chuỗi YAML hợp lệ)."""
    pad = "  " * indent
    if isinstance(value, list):
        return [f"{pad}- {json.dumps(item)}" for item in value]
    lines: list[str] = []
    for key, inner in value.items():
        if isinstance(inner, (dict, list)):
            lines.append(f"{pad}{key}:")
            lines.extend(_yaml_lines(inner, indent + 1))
        else:
            lines.append(f"{pad}{key}: {json.dumps(inner)}")
    return lines


def indicator_id(ioc: Ioc) -> str:
    """ID ổn định (UUIDv5) để client TAXII nhận ra cùng một IOC qua nhiều lần kéo."""
    return f"indicator--{uuid.uuid5(EXPORT_NAMESPACE, f'{ioc.type.value}:{ioc.value}')}"


def stix_indicator(item: ExportItem) -> dict:
    """Indicator STIX 2.1; không chứa điểm vì điểm decay theo ngày mà ``modified`` thì không đổi."""
    literal = item.ioc.value.replace("\\", "\\\\").replace("'", "\\'")
    return {
        "type": "indicator",
        "spec_version": "2.1",
        "id": indicator_id(item.ioc),
        "created": stix_time(item.first_seen),
        "modified": stix_time(item.last_seen),
        "name": item.ioc.display(),
        "description": "Sources: " + ", ".join(item.sources),
        "indicator_types": ["malicious-activity"],
        "pattern": f"[{STIX_PATTERN_PATHS[item.ioc.type]} = '{literal}']",
        "pattern_type": "stix",
        "valid_from": stix_time(item.first_seen),
        "object_marking_refs": [STIX_TLP_MARKINGS[item.tlp]],
    }
