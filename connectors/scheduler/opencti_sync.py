"""Đồng bộ Indicator OpenCTI -> ảnh chụp JSON cho F07 (đọc bởi `portal_api.export.JsonSnapshotPort`).

Quy tắc:
- Chỉ Indicator có pattern STIX một phép so sánh `[<đối tượng>:<trường> = '<giá trị>']`; pattern khác bị bỏ.
- Bỏ Indicator đã thu hồi, hết hạn (`valid_until` đã qua) hoặc gắn nhãn "synthetic" (dữ liệu giả lập không
  bao giờ được ra firewall khách hàng).
- TLP lấy từ marking TLP chặt nhất; không có marking TLP thì coi là TLP:RED. Chỉ ghi dòng TLP:CLEAR/GREEN
  vì F07 không bao giờ xuất AMBER/RED.
- Nguồn: mỗi external reference do F02 ghi ("first_seen=...; last_seen=...") là một nguồn. Mốc trong đó chỉ
  được tin khi `external_id` là ID của chính Indicator; tham chiếu kiểu cũ (trước B57) bị OpenCTI dùng chung
  cho mọi IOC của nguồn nên chỉ lấy tên nguồn, còn mốc lấy `valid_from` của Indicator (có thể cũ hơn thật,
  không bao giờ mới hơn). first_seen không bao giờ sau `created_at` (lúc OpenCTI nhận IOC). Indicator không
  có dạng này lấy `createdBy` làm nguồn duy nhất. Độ tin cậy: bảng của scheduler, sau đó mức Admiralty
  `x_opencti_reliability` của createdBy, cuối cùng là F (0,5 = chưa đánh giá được).
- `added_at` của mỗi nguồn = lúc hệ thống nhận: `created_at` của Indicator, hoặc `updated_at` của tham chiếu
  riêng nếu muộn hơn (nguồn báo thêm hoặc thấy lại). TAXII lọc `added_after` theo mốc này. OpenCTI không trả
  `created_at` thì bỏ trống, F07 coi như vừa nhận (gửi thừa chứ không bỏ lỡ).
- Quan hệ cho dashboard F06 (`related`): Indicator `indicates` Malware/Intrusion-Set/Attack-Pattern, cộng
  Attack-Pattern mà Malware/Intrusion-Set đó `uses`. TLP của mỗi quan hệ là marking chặt nhất trên cả chuỗi
  (quan hệ và đối tượng), không có marking TLP thì TLP:RED. F07 bỏ qua trường này; dashboard lọc theo vai.
- Indicator có nhãn "compromised" (tài sản hợp pháp bị chiếm quyền) và mọi domain/URL cùng tên miền được ghi
  `no_export: true`: tra cứu và dashboard vẫn thấy, F07 không xuất để không chặn trang của nạn nhân.
- Ghi tệp tạm rồi đổi tên (atomic), nên portal không bao giờ đọc tệp dở.
"""

import json
import os
import re
from collections import Counter
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from phonghoa_core import IocType, normalize
from phonghoa_core.dedup import indicator_id
from phonghoa_core.scoring import ADMIRALTY_RELIABILITY

PAGE_SIZE = 500
MAX_PAGES = 1000  # 500.000 Indicator; vượt thì dừng thay vì chạy mãi
MARKING = "objectMarking { definition_type definition }"
TECHNIQUE = f"... on AttackPattern {{ entity_type x_mitre_id {MARKING} }}"
# ponytail: quan hệ đọc lồng trong từng Indicator (OpenCTI tra thêm vài lượt cho mỗi Indicator, tối đa 50
# quan hệ mỗi tầng); kho lớn mà sync chậm thì chuyển sang phân trang `stixCoreRelationships` riêng.
QUERY = f"""
fragment Uses on StixCoreObject {{
  stixCoreRelationships(relationship_type: "uses", toTypes: ["Attack-Pattern"], first: 50) {{
    edges {{ node {{ {MARKING} to {{ {TECHNIQUE} }} }} }}
  }}
}}
query Indicators($first: Int!, $after: ID) {{
  indicators(first: $first, after: $after, orderBy: created_at, orderMode: asc) {{
    pageInfo {{ endCursor hasNextPage }}
    edges {{ node {{
      pattern pattern_type revoked valid_from valid_until modified created_at
      objectLabel {{ value }}
      {MARKING}
      createdBy {{ name x_opencti_reliability }}
      externalReferences(first: 50) {{
        edges {{ node {{ source_name external_id description updated_at }} }}
      }}
      stixCoreRelationships(
        relationship_type: "indicates", toTypes: ["Malware", "Intrusion-Set", "Attack-Pattern"], first: 50
      ) {{
        edges {{ node {{ {MARKING} to {{
          ... on Malware {{ entity_type name {MARKING} ...Uses }}
          ... on IntrusionSet {{ entity_type name {MARKING} ...Uses }}
          {TECHNIQUE}
        }} }} }}
      }}
    }} }}
  }}
}}
"""
PATTERN = re.compile(r"\[\s*([a-z0-9-]+:[A-Za-z0-9_.'-]+)\s*=\s*'((?:[^'\\]|\\.)*)'\s*\]")
PATH_TYPES = {
    "ipv4-addr:value": {IocType.IPV4},
    "ipv6-addr:value": {IocType.IPV6},
    "domain-name:value": {IocType.DOMAIN},
    "url:value": {IocType.URL},
    "email-addr:value": {IocType.EMAIL},
    "file:hashes.MD5": {IocType.MD5},
    "file:hashes.'MD5'": {IocType.MD5},
    "file:hashes.'SHA-1'": {IocType.SHA1},
    "file:hashes.'SHA-256'": {IocType.SHA256},
}
SEEN = re.compile(r"first_seen=(\S+); last_seen=(\S+)")
SHAREABLE = {"TLP:CLEAR": 0, "TLP:WHITE": 0, "TLP:GREEN": 1}
TLP_RANK = {**SHAREABLE, "TLP:AMBER": 2, "TLP:AMBER+STRICT": 3, "TLP:RED": 4}
RELATED_KINDS = {"Malware": "malware", "Intrusion-Set": "actor", "Attack-Pattern": "technique"}
MAX_RELATED_PER_KIND = 100  # giới hạn của portal_api.ioc_lookup; vượt thì dashboard bỏ cả dòng IOC
COMPROMISED_LABEL = "compromised"
FALLBACK_RELIABILITY = ADMIRALTY_RELIABILITY["F"]

Query = Callable[[str, dict[str, Any]], dict[str, Any]]


def _time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("thời điểm thiếu múi giờ")
    return parsed.astimezone(UTC)


def _stamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_pattern(pattern: str) -> tuple[set[IocType], str] | None:
    """`[ipv4-addr:value = '1.2.3.4']` -> ({IPV4}, '1.2.3.4'); pattern phức tạp -> None."""
    match = PATTERN.fullmatch(pattern.strip())
    if match is None or match.group(1) not in PATH_TYPES:
        return None
    value = re.sub(r"\\(.)", r"\1", match.group(2))
    return PATH_TYPES[match.group(1)], value


def marking_tlp(markings: list[dict[str, Any]] | None) -> str:
    """TLP chặt nhất; thiếu marking TLP, TLP lạ hoặc không chia sẻ được -> TLP:RED (fail-closed)."""
    tlp = strictest_tlp(markings)
    return tlp if tlp in SHAREABLE else "TLP:RED"


def strictest_tlp(*markings: list[dict[str, Any]] | None) -> str:
    """TLP chặt nhất trên mọi danh sách marking; thiếu marking TLP hoặc TLP lạ -> TLP:RED."""
    tlps = [
        str(m.get("definition", "")).upper()
        for group in markings
        for m in group or ()
        if str(m.get("definition_type", "")).upper() == "TLP"
    ]
    if not tlps or any(tlp not in TLP_RANK for tlp in tlps):
        return "TLP:RED"
    worst = max(tlps, key=TLP_RANK.__getitem__)
    return "TLP:CLEAR" if worst == "TLP:WHITE" else worst


def _edges(obj: dict[str, Any]) -> list[dict[str, Any]]:
    return [edge["node"] for edge in (obj.get("stixCoreRelationships") or {}).get("edges") or ()]


def _fact(target: dict[str, Any], *markings: list | None) -> dict[str, str] | None:
    kind = RELATED_KINDS.get(str(target.get("entity_type") or ""))
    if kind is None:
        return None
    value = str(target.get("x_mitre_id" if kind == "technique" else "name") or "").strip()
    if not 1 <= len(value) <= 128:
        return None  # kỹ thuật thiếu mã ATT&CK không xếp được vào heatmap
    return {"kind": kind, "value": value, "tlp": strictest_tlp(*markings, target.get("objectMarking"))}


def related_facts(node: dict[str, Any]) -> list[dict[str, str]]:
    """Mã độc, nhóm tấn công, kỹ thuật ATT&CK gắn với Indicator; trùng nhau thì giữ TLP thoáng nhất."""
    facts: list[dict[str, str]] = []
    for relation in _edges(node):
        target = relation.get("to") or {}
        facts.append(_fact(target, relation.get("objectMarking")))
        if RELATED_KINDS.get(str(target.get("entity_type") or "")) in ("malware", "actor"):
            for uses in _edges(target):
                chain = (
                    relation.get("objectMarking"),
                    target.get("objectMarking"),
                    uses.get("objectMarking"),
                )
                facts.append(_fact(uses.get("to") or {}, *chain))
    return _dedupe(fact for fact in facts if fact is not None)


def _dedupe(facts) -> list[dict[str, str]]:
    best: dict[tuple[str, str], dict[str, str]] = {}
    for fact in facts:
        key = (fact["kind"], fact["value"])
        if key not in best or TLP_RANK[fact["tlp"]] < TLP_RANK[best[key]["tlp"]]:
            best[key] = fact
    kept, per_kind = [], Counter()
    for key in sorted(best):
        per_kind[key[0]] += 1
        if per_kind[key[0]] <= MAX_RELATED_PER_KIND:
            kept.append(best[key])
    return kept


def _reliability(name: str, created_by: dict | None, table: Mapping[str, float]) -> float:
    if name in table:
        return table[name]
    letter = str((created_by or {}).get("x_opencti_reliability") or "").strip()[:1].upper()
    return ADMIRALTY_RELIABILITY.get(letter, FALLBACK_RELIABILITY)


def _sources(node: dict[str, Any], owner: str, tlp: str, table: Mapping[str, float]) -> list[dict[str, Any]]:
    created_by = node.get("createdBy")
    stored = _time(node["created_at"]) if node.get("created_at") else None
    refs = [edge["node"] for edge in (node.get("externalReferences") or {}).get("edges") or ()]
    sources: dict[str, dict[str, Any]] = {}
    for ref in sorted(refs, key=lambda ref: ref.get("external_id") != owner):  # tham chiếu riêng trước
        seen = SEEN.fullmatch(str(ref.get("description") or ""))
        name = str(ref.get("source_name") or "").strip()
        if seen and name and name not in sources:
            added = stored
            if ref.get("external_id") == owner:
                first, last = _time(seen.group(1)), _time(seen.group(2))
                if stored and ref.get("updated_at"):
                    added = max(stored, _time(ref["updated_at"]))
            else:
                first = last = _time(node["valid_from"])
            first = min(first, stored or first)
            sources[name] = _source(name, first, last, tlp, _reliability(name, created_by, table), added)
    if not sources:
        name = str((created_by or {}).get("name") or "OpenCTI")
        first = _time(node["valid_from"])
        last = max(first, _time(node.get("modified") or node["valid_from"]))
        first = min(first, stored or first)
        sources[name] = _source(name, first, last, tlp, _reliability(name, created_by, table), stored)
    return list(sources.values())


def _source(
    name: str, first: datetime, last: datetime, tlp: str, reliability: float, added: datetime | None
) -> dict[str, Any]:
    source = {
        "id": name,
        "name": name,
        "reliability": reliability,
        "first_seen": _stamp(first),
        "last_seen": _stamp(max(first, last)),
        "tlp": tlp,
    }
    if added:
        source["added_at"] = _stamp(added)
    return source


def snapshot_row(node: dict[str, Any], table: Mapping[str, float], now: datetime) -> tuple[dict | None, str]:
    """Một Indicator OpenCTI -> (dòng ảnh chụp, "ok") hoặc (None, lý do bỏ)."""
    if node.get("pattern_type") != "stix":
        return None, "pattern"
    if node.get("revoked"):
        return None, "revoked"
    if node.get("valid_until") and _time(node["valid_until"]) <= now:
        return None, "expired"
    if any(label.get("value") == "synthetic" for label in node.get("objectLabel") or ()):
        return None, "synthetic"
    parsed = parse_pattern(str(node.get("pattern") or ""))
    if parsed is None:
        return None, "pattern"
    try:
        ioc = normalize(parsed[1])
    except ValueError:
        return None, "invalid"
    if ioc.type not in parsed[0]:
        return None, "invalid"
    tlp = marking_tlp(node.get("objectMarking"))
    if tlp not in SHAREABLE:
        return None, "tlp"
    row = {"value": ioc.value, "tlp": tlp, "sources": _sources(node, indicator_id(ioc), tlp, table)}
    try:
        related = related_facts(node)
    except (AttributeError, KeyError, TypeError):
        related = []  # quan hệ hỏng chỉ làm mất quan hệ, không làm mất IOC khỏi F07
    if related:
        row["related"] = related
    if any(label.get("value") == COMPROMISED_LABEL for label in node.get("objectLabel") or ()):
        row["no_export"] = True
    return row, "ok"


def _merge(rows: dict[str, dict], row: dict) -> None:
    """Hai Indicator cùng IOC (pattern viết khác nhau) gộp thành một dòng."""
    current = rows.setdefault(row["value"], row)
    if current is row:
        return
    names = {source["name"] for source in current["sources"]}
    current["sources"] += [source for source in row["sources"] if source["name"] not in names]
    current["tlp"] = max(current["tlp"], row["tlp"], key=SHAREABLE.__getitem__)
    for source in current["sources"]:
        source["tlp"] = current["tlp"]
    related = _dedupe(current.get("related", []) + row.get("related", []))
    if related:
        current["related"] = related
    if row.get("no_export"):
        current["no_export"] = True


def _host(value: str) -> str:
    return (urlsplit(value).hostname or value) if "://" in value else value


def _suffixes(host: str) -> set[str]:
    """www.a.example -> {www.a.example, a.example}; không tính riêng TLD."""
    labels = host.split(".")
    return {host, *(".".join(labels[i:]) for i in range(1, len(labels) - 1))}


def _block_export_by_host(rows: dict[str, dict]) -> int:
    """Lan cờ sang URL trên host bị chiếm, tên miền con (www.) và tên miền cha của nó.

    Nguồn thường chỉ đánh dấu một trong các dạng đó. Tên miền cha cũng bị giữ lại vì luật Suricata/Sigma
    của F07 khớp cả tên miền con.
    """
    hosts = {_host(value) for value, row in rows.items() if row.get("no_export")}
    parents = set().union(*map(_suffixes, hosts))
    blocked = [
        row
        for value, row in rows.items()
        if _host(value) in parents or not hosts.isdisjoint(_suffixes(_host(value)))
    ]
    for row in blocked:
        row["no_export"] = True
    return len(blocked)


def build_snapshot(
    query: Query, *, reliability_by_source: Mapping[str, float], now: datetime
) -> tuple[dict[str, Any], dict[str, int]]:
    rows: dict[str, dict] = {}
    stats: Counter[str] = Counter()
    after = None
    for _ in range(MAX_PAGES):
        page = query(QUERY, {"first": PAGE_SIZE, "after": after})["indicators"]
        for edge in page["edges"] or ():
            try:
                row, reason = snapshot_row(edge["node"], reliability_by_source, now)
            except (KeyError, TypeError, ValueError):
                row, reason = None, "invalid"
            stats[reason] += 1
            if row is not None:
                _merge(rows, row)
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    else:
        raise ValueError(f"OpenCTI có hơn {MAX_PAGES * PAGE_SIZE} Indicator; tăng MAX_PAGES")
    stats["rows"] = len(rows)
    if no_export := _block_export_by_host(rows):
        stats["no_export"] = no_export
    iocs = sorted(rows.values(), key=lambda row: row["value"])
    return {"generated_at": _stamp(now), "iocs": iocs}, dict(stats)


def write_snapshot(path: Path, snapshot: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def sync_snapshot(
    query: Query, path: Path, *, reliability_by_source: Mapping[str, float], now: datetime
) -> dict[str, int]:
    snapshot, stats = build_snapshot(query, reliability_by_source=reliability_by_source, now=now)
    write_snapshot(path, snapshot)
    return stats
