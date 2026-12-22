"""Thêm Malware / Intrusion-Set / Attack-Pattern và quan hệ `indicates` vào bundle IOC gộp (F02).

Chỉ dùng quan hệ do nguồn ghi rõ (trường malware của Feodo, galaxy của sự kiện MISP CERT-FR); không suy đoán.
ID tất định theo đúng cách pycti/OpenCTI sinh `standard_id`, nên đẩy lại nhiều lần chỉ cập nhật object cũ:
- Malware, Intrusion-Set: uuid5 trên `{"name": tên viết thường}`;
- Attack-Pattern: uuid5 trên `{"x_mitre_id": mã ATT&CK}`;
- quan hệ: uuid5 trên `{"relationship_type", "source_ref", "target_ref"}`.
TLP của quan hệ lấy marking của Indicator (chặt nhất trong các nguồn của IOC, nên không bao giờ thoáng hơn
nguồn đã cho quan hệ); đối tượng đích lấy TLP thoáng nhất trong các Indicator trỏ tới nó.
"""

import json
from dataclasses import dataclass
from typing import Any

from phonghoa_core import Ioc
from phonghoa_core.dedup import TLP_MARKINGS, indicator_id, stix_id

KINDS = ("malware", "intrusion-set", "attack-pattern")
ENTITY_TIME = "2026-12-19T00:00:00.000Z"
_TLP_BY_MARKING = {marking_id: tlp for tlp, (marking_id, _) in TLP_MARKINGS.items()}
_TLP_RANK = list(TLP_MARKINGS)


@dataclass(frozen=True)
class Link:
    """Nguồn ghi rõ: IOC này liên quan tới mã độc / nhóm tấn công / kỹ thuật ATT&CK này."""

    ioc: Ioc
    kind: str  # một trong KINDS (tên kiểu STIX)
    name: str
    mitre_id: str = ""  # chỉ Attack-Pattern, ví dụ "T1566.001"


def entity_id(link: Link) -> str:
    if link.kind == "attack-pattern":
        return stix_id("attack-pattern", {"x_mitre_id": link.mitre_id})
    return stix_id(link.kind, {"name": link.name.lower().strip()})


def _entity(link: Link, tlp: str, identity_id: str, synthetic: bool) -> dict[str, Any]:
    entity = {
        "type": link.kind,
        "spec_version": "2.1",
        "id": entity_id(link),
        "created": ENTITY_TIME,
        "modified": ENTITY_TIME,
        "created_by_ref": identity_id,
        "name": link.name,
        "object_marking_refs": [TLP_MARKINGS[tlp][0]],
    }
    if link.kind == "malware":
        entity["is_family"] = True
    if link.kind == "attack-pattern":
        entity["x_mitre_id"] = link.mitre_id
        entity["external_references"] = [{"source_name": "mitre-attack", "external_id": link.mitre_id}]
    if synthetic:
        entity["labels"] = ["synthetic"]
    return entity


def _relationship(indicator: dict[str, Any], target_id: str) -> dict[str, Any]:
    keys = {"relationship_type": "indicates", "source_ref": indicator["id"], "target_ref": target_id}
    relation = {
        "type": "relationship",
        "spec_version": "2.1",
        "id": stix_id("relationship", keys),
        "created": indicator["created"],
        "modified": indicator["modified"],
        "created_by_ref": indicator["created_by_ref"],
        **keys,
        "object_marking_refs": indicator["object_marking_refs"],
    }
    if "synthetic" in indicator.get("labels", ()):
        relation["labels"] = ["synthetic"]
    return relation


def add_links(bundle: dict[str, Any], links: list[Link], *, synthetic: bool = False) -> dict[str, Any]:
    """Trả bundle mới có thêm đối tượng và quan hệ; liên kết tới IOC không có trong bundle bị bỏ."""
    objects = list(bundle["objects"])
    indicators = {item["id"]: item for item in objects if item["type"] == "indicator"}
    identity_id = next(item["id"] for item in objects if item["type"] == "identity")
    entities: dict[str, tuple[Link, str]] = {}
    relations: dict[str, dict[str, Any]] = {}
    for link in links:
        indicator = indicators.get(indicator_id(link.ioc))
        if indicator is None:
            continue  # IOC thuộc allowlist hoặc bị loại khi gộp
        tlp = _TLP_BY_MARKING[indicator["object_marking_refs"][0]]
        target = entity_id(link)
        if target not in entities or _TLP_RANK.index(tlp) < _TLP_RANK.index(entities[target][1]):
            entities[target] = (link, tlp)
        relation = _relationship(indicator, target)
        relations[relation["id"]] = relation
    objects += [_entity(link, tlp, identity_id, synthetic) for _, (link, tlp) in sorted(entities.items())]
    objects += [relations[key] for key in sorted(relations)]
    canonical = json.dumps(objects, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {"type": "bundle", "id": stix_id("bundle", {"objects": canonical}), "objects": objects}
