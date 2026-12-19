"""Đọc dữ liệu gold cho đánh giá chương 4.

Nhận ba định dạng:
- ``gold-v2`` (định dạng chốt cho bộ dev/test, xem docs/specs/X01-eval-chapter4.md): ``manifest.json``
  (``ioc_annotated``, ``attack_version``, danh sách tài liệu kèm language/split/tlp), ``raw/<id>.txt``,
  ``annotations/<id>.gold.json`` (một tệp nhãn đã phân xử cho mỗi tài liệu, ``annotator_id = "gold"``).
  ``ioc_annotated = false`` (AnnoCTR) thì không có nhãn IOC và bộ máy không chấm IOC.
- ``gold-pilot-v1`` (định dạng chuẩn trong ``gold_pilot.py``): ``manifest.json``, ``records/<id>.meta.json``,
  ``raw/<id>.txt``, ``annotations/<id>.<người gán>.json``. Kiểm bằng chính các hàm của ``gold_pilot.py``.
  Nới hai điểm để chấm corpus lớn: không ép đúng 5 record, và ``split`` nhận ``pilot``/``dev``/``test``.
- ``labels-v0`` (bộ ``synthetic-smoke`` cũ theo GUIDELINE): ``raw/<id>.txt``, ``raw/<id>.meta.json``,
  ``labels/<id>.json``.

Chọn nhãn gold cho một record gold-pilot-v1: có annotation của ``adjudicated`` thì dùng nó; chỉ có một
annotation thì dùng annotation đó; còn lại (hai người gán, chưa phân xử) thì bỏ qua và ghi lý do.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from phonghoa_core.ioc import normalize
from phonghoa_extractor import gold_pilot as gp
from phonghoa_extractor.attack_catalog import AttackCatalog, validate_technique

ADJUDICATED = "adjudicated"
SPLITS = {"pilot", "dev", "test"}
RECORD_KEYS = {
    "schema_version",
    "id",
    "source",
    "language",
    "tlp",
    "raw",
    "duplicate_group",
    "split",
    "attack",
}
MANIFEST_KEYS = {"schema_version", "dataset_id", "purpose", "provenance", "document_count"}
GOLD_V2 = "gold-v2"
GOLD_ANNOTATOR = "gold"
V2_SPLITS = {"train", "dev", "test"}
V2_PROVENANCE = {"human-supplied", "public-dataset", "synthetic-fixture"}
V2_MANIFEST_KEYS = {
    "schema_version",
    "dataset_id",
    "provenance",
    "ioc_annotated",
    "attack_version",
    "documents",
}
V2_MANIFEST_OPTIONAL = {"source", "license", "stats"}
V2_DOCUMENT_KEYS = {"id", "language", "split", "tlp"}
V2_ANNOTATION_KEYS = {
    "schema_version",
    "id",
    "annotator_id",
    "annotated_at",
    "attack_version",
    "raw_sha256",
    "iocs",
    "ttps",
}
TECHNIQUE_ID = re.compile(r"T\d{4}(?:\.\d{3})?", re.ASCII)


class GoldError(ValueError):
    """Dữ liệu gold không đọc được; thông điệp ngắn, không chứa nội dung báo cáo."""


@dataclass(frozen=True)
class GoldDocument:
    id: str
    language: str
    tlp: str
    text: str
    iocs: tuple[dict, ...]  # {"type", "value", "role"}
    ttps: tuple[str, ...]
    split: str | None = None


@dataclass(frozen=True)
class GoldDataset:
    format: str
    synthetic: bool
    sha256: str
    documents: tuple[GoldDocument, ...]
    skipped: tuple[dict, ...] = ()
    ioc_annotated: bool = True


def load_gold(root: Path, *, catalog: AttackCatalog | None = None, split: str | None = None) -> GoldDataset:
    if split is not None and split not in SPLITS | V2_SPLITS:
        raise GoldError("split không hợp lệ")
    if (root / "manifest.json").is_file() and _read_json(root / "manifest.json").get(
        "schema_version"
    ) == GOLD_V2:
        if split is not None and split not in V2_SPLITS:
            raise GoldError("gold-v2 chỉ có split train/dev/test")
        try:
            return _load_gold_v2(root, catalog, split)
        except gp.GoldPilotError as exc:
            raise GoldError(f"gold-v2 không hợp lệ: {exc.code}") from exc
    if (root / "manifest.json").is_file():
        if catalog is None:
            raise GoldError("gold-pilot-v1 cần --attack-snapshot và --attack-pin")
        try:
            return _load_gold_pilot(root, catalog, split)
        except gp.GoldPilotError as exc:
            raise GoldError(f"gold-pilot-v1 không hợp lệ: {exc.code}") from exc
    if (root / "labels").is_dir():
        return _load_labels_v0(root)
    raise GoldError("không nhận ra định dạng dataset (cần manifest.json hoặc thư mục labels/)")


def _files_sha256(root: Path, paths: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda item: item.relative_to(root).as_posix()):
        relative = path.relative_to(root).as_posix().encode()
        digest.update(len(relative).to_bytes(4, "big") + relative + path.read_bytes())
    return digest.hexdigest()


def _load_gold_pilot(root: Path, catalog: AttackCatalog, split: str | None) -> GoldDataset:
    manifest, _ = gp.load_json(root / "manifest.json", 256 * 1024, "invalid_manifest")
    gp.exact(manifest, MANIFEST_KEYS, "invalid_manifest")
    provenance = gp.choice(
        manifest["provenance"], {"synthetic-fixture", "human-supplied"}, "invalid_manifest"
    )
    record_paths = sorted((root / "records").glob("*.meta.json"))
    if manifest["schema_version"] != "gold-pilot-v1" or manifest["document_count"] != len(record_paths):
        gp.fail("invalid_manifest")
    annotation_paths = sorted((root / "annotations").glob("*.json"))
    used = [root / "manifest.json", *record_paths, *annotation_paths]
    documents, skipped = [], []
    for path in record_paths:
        record = _parse_record(root, path, catalog)
        if record.raw_path is not None:
            used.append(record.raw_path)
        if split is not None and record.value["split"] != split:
            continue
        record_id = record.value["id"]
        if record.text is None:
            skipped.append({"id": record_id, "reason": "NEEDS_LOCAL_RAW"})
            continue
        mine = [p for p in annotation_paths if p.name.split(".", 1)[0] == record_id]
        chosen, reason = _choose_annotation([gp.parse_annotation(p, record, catalog) for p in mine])
        if chosen is None:
            skipped.append({"id": record_id, "reason": reason})
            continue
        documents.append(_gold_document(record, chosen))
    synthetic = provenance == "synthetic-fixture"
    return GoldDataset(
        "gold-pilot-v1", synthetic, _files_sha256(root, used), tuple(documents), tuple(skipped)
    )


def _parse_record(root: Path, path: Path, catalog: AttackCatalog) -> gp._Record:
    """Giống ``gold_pilot.parse_record`` nhưng nhận thêm split dev/test."""
    value, _ = gp.load_json(path, 256 * 1024, "invalid_record")
    gp.exact(value, RECORD_KEYS, "invalid_record", {"translation_of"})
    record_id = gp.identifier(value["id"], gp.ID64, "invalid_record")
    source = gp.parse_source(value["source"])
    gp.choice(value["language"], {"vi", "en"}, "invalid_record")
    gp.choice(value["tlp"], {"TLP:CLEAR", "TLP:GREEN"}, "invalid_record")
    gp.choice(value["split"], SPLITS, "invalid_record")
    gp.identifier(value["duplicate_group"], gp.ID64, "invalid_record")
    attack = gp.exact(value["attack"], {"version", "sha256"}, "invalid_record")
    if (
        path.name != f"{record_id}.meta.json"
        or value["schema_version"] != "gold-pilot-v1"
        or attack["version"] != catalog.pin.version
        or attack["sha256"] != catalog.pin.sha256
    ):
        gp.fail("invalid_record")
    if "translation_of" in value:
        gp.identifier(value["translation_of"], gp.ID64, "invalid_record")
    raw = gp.exact(value["raw"], {"present", "sha256"}, "invalid_record")
    raw_path = root / "raw" / f"{record_id}.txt"
    if type(raw["present"]) is not bool:
        gp.fail("invalid_record")
    if not raw["present"]:
        if raw["sha256"] is not None or raw_path.exists():
            gp.fail("invalid_record")
        return gp._Record(value, None, None)
    expected = gp.digest(raw["sha256"], "invalid_record")
    if source["storage_right"] == "link-only":
        gp.fail("invalid_record")
    try:
        text = gp.read(raw_path, 512 * 1024, "invalid_raw").decode("utf-8")
    except UnicodeError:
        gp.fail("invalid_raw")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if hashlib.sha256(text.encode()).hexdigest() != expected:
        gp.fail("invalid_raw")
    return gp._Record(value, text, raw_path)


def _load_gold_v2(root: Path, catalog: AttackCatalog | None, split: str | None) -> GoldDataset:
    manifest, _ = gp.load_json(root / "manifest.json", 4 * 1024 * 1024, "invalid_manifest")
    gp.exact(manifest, V2_MANIFEST_KEYS, "invalid_manifest", V2_MANIFEST_OPTIONAL)
    gp.identifier(manifest["dataset_id"], gp.ID64, "invalid_manifest")
    provenance = gp.choice(manifest["provenance"], V2_PROVENANCE, "invalid_manifest")
    attack_version = gp.text(manifest["attack_version"], "invalid_manifest", maximum=64)
    ioc_annotated = manifest["ioc_annotated"]
    if (
        type(ioc_annotated) is not bool
        or type(manifest["documents"]) is not list
        or not manifest["documents"]
    ):
        gp.fail("invalid_manifest")
    entries = [_v2_entry(item) for item in manifest["documents"]]
    ids = [entry["id"] for entry in entries]
    expected = {f"{doc_id}.{GOLD_ANNOTATOR}.json" for doc_id in ids}
    if len(set(ids)) != len(ids) or {p.name for p in (root / "annotations").glob("*.json")} != expected:
        gp.fail("invalid_inventory")  # thiếu nhãn, trùng id, hoặc còn tệp nhãn khác (chưa phân xử) lẫn vào
    # Chỉ kiểm mã còn hiệu lực khi catalog đúng phiên bản gold đã gán; còn lại chỉ kiểm dạng Txxxx(.yyy).
    check_catalog = catalog if catalog is not None and catalog.pin.version == attack_version else None
    used, documents = [root / "manifest.json"], []
    for entry in entries:
        raw_path = root / "raw" / f"{entry['id']}.txt"
        annotation_path = root / "annotations" / f"{entry['id']}.{GOLD_ANNOTATOR}.json"
        used += [raw_path, annotation_path]
        text = _v2_raw(raw_path)
        annotation = _v2_annotation(annotation_path, entry["id"], text, attack_version, ioc_annotated)
        _v2_items(annotation, text, check_catalog)
        if split is None or entry["split"] == split:
            documents.append(
                GoldDocument(
                    id=entry["id"],
                    language=entry["language"],
                    tlp=entry["tlp"],
                    text=text,
                    iocs=tuple({k: i[k] for k in ("type", "value", "role")} for i in annotation["iocs"]),
                    ttps=tuple(t["attack_id"] for t in annotation["ttps"]),
                    split=entry["split"],
                )
            )
    synthetic = provenance == "synthetic-fixture"
    sha = _files_sha256(root, used)
    return GoldDataset(GOLD_V2, synthetic, sha, tuple(documents), (), ioc_annotated)


def _v2_entry(value: object) -> dict:
    entry = gp.exact(value, V2_DOCUMENT_KEYS, "invalid_manifest")
    gp.identifier(entry["id"], gp.ID64, "invalid_manifest")
    gp.choice(entry["language"], {"vi", "en"}, "invalid_manifest")
    gp.choice(entry["split"], V2_SPLITS, "invalid_manifest")
    gp.choice(entry["tlp"], {"TLP:CLEAR", "TLP:GREEN"}, "invalid_manifest")
    return entry


def _v2_raw(path: Path) -> str:
    try:
        text = gp.read(path, 4 * 1024 * 1024, "invalid_raw").decode("utf-8")
    except UnicodeError:
        gp.fail("invalid_raw")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _v2_annotation(path: Path, doc_id: str, text: str, attack_version: str, ioc_annotated: bool) -> dict:
    value, _ = gp.load_json(path, 16 * 1024 * 1024, "invalid_annotation")
    gp.exact(value, V2_ANNOTATION_KEYS, "invalid_annotation", {"no_findings"})
    gp.day(value["annotated_at"], "invalid_annotation")
    iocs, ttps = value["iocs"], value["ttps"]
    if (
        value["schema_version"] != GOLD_V2
        or value["id"] != doc_id
        or value["annotator_id"] != GOLD_ANNOTATOR
        or value["attack_version"] != attack_version
        or gp.digest(value["raw_sha256"], "invalid_annotation") != hashlib.sha256(text.encode()).hexdigest()
        or type(iocs) is not list
        or type(ttps) is not list
        or (iocs and not ioc_annotated)
    ):
        gp.fail("invalid_annotation")
    empty = not iocs and not ttps
    if value.get("no_findings", empty) is not empty or (empty and "no_findings" not in value):
        gp.fail("invalid_annotation")
    return value


def _v2_items(annotation: dict, text: str, catalog: AttackCatalog | None) -> None:
    seen: set[tuple[str, str]] = set()
    for item in annotation["iocs"]:
        ioc = gp.exact(item, {"type", "value", "role", "evidence"}, "invalid_annotation")
        gp.choice(ioc["role"], {"attacker", "victim", "benign"}, "invalid_annotation")
        try:
            normalized = normalize(gp.text(ioc["value"], "invalid_annotation"))
        except (TypeError, ValueError):
            gp.fail("invalid_annotation")
        key = (normalized.type.value, normalized.value)
        if (ioc["type"], ioc["value"]) != key or key in seen:
            gp.fail("invalid_annotation")
        seen.add(key)
        gp.evidence_list(ioc["evidence"], text, normalized)
    techniques: set[str] = set()
    for item in annotation["ttps"]:
        ttp = gp.exact(item, {"attack_id", "evidence"}, "invalid_annotation")
        attack_id = gp.text(ttp["attack_id"], "invalid_annotation", maximum=16)
        if TECHNIQUE_ID.fullmatch(attack_id) is None or attack_id in techniques:
            gp.fail("invalid_annotation")
        if catalog is not None and validate_technique(catalog, attack_id).catalog_status != "active":
            gp.fail("invalid_technique")
        techniques.add(attack_id)
        gp.evidence_list(ttp["evidence"], text)


def _choose_annotation(annotations: list[dict]) -> tuple[dict | None, str]:
    for annotation in annotations:
        if annotation["annotator_id"] == ADJUDICATED:
            return annotation, ""
    if len(annotations) == 1:
        return annotations[0], ""
    return None, "NO_ANNOTATION" if not annotations else "NEEDS_ADJUDICATION"


def _gold_document(record: gp._Record, annotation: dict) -> GoldDocument:
    iocs = tuple({"type": i["type"], "value": i["value"], "role": i["role"]} for i in annotation["iocs"])
    return GoldDocument(
        id=record.value["id"],
        language=record.value["language"],
        tlp=record.value["tlp"],
        text=record.text or "",
        iocs=iocs,
        ttps=tuple(t["attack_id"] for t in annotation["ttps"]),
        split=record.value["split"],
    )


def _load_labels_v0(root: Path) -> GoldDataset:
    text_paths = sorted((root / "raw").glob("*.txt"))
    if not text_paths:
        raise GoldError("dataset không có báo cáo raw/*.txt")
    documents, used, synthetic = [], [], True
    for text_path in text_paths:
        meta_path = text_path.with_suffix(".meta.json")
        label_path = root / "labels" / f"{text_path.stem}.json"
        meta, labels = _read_json(meta_path), _read_json(label_path)
        if labels.get("id") != text_path.stem or meta.get("language") not in {"vi", "en"}:
            raise GoldError(f"{text_path.stem}: id hoặc language không hợp lệ")
        synthetic = synthetic and meta.get("synthetic") is not False
        documents.append(
            GoldDocument(
                id=text_path.stem,
                language=meta["language"],
                tlp=meta.get("tlp", "TLP:CLEAR"),
                text=text_path.read_text(encoding="utf-8"),
                iocs=tuple(_label_ioc(item, text_path.stem) for item in labels.get("iocs", [])),
                ttps=tuple(str(t).upper() for t in labels.get("ttps", [])),
            )
        )
        used += [text_path, meta_path, label_path]
    # Thiếu cờ synthetic=false thì coi là giả lập: thà dán nhãn thừa còn hơn nhận nhầm số thật.
    return GoldDataset("labels-v0", synthetic, _files_sha256(root, used), tuple(documents))


def _read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise GoldError(f"không đọc được {path.name}") from exc
    if not isinstance(value, dict):
        raise GoldError(f"{path.name} phải là object JSON")
    return value


def _label_ioc(item: object, document_id: str) -> dict:
    if not isinstance(item, dict) or item.get("role") not in {"attacker", "victim", "benign"}:
        raise GoldError(f"{document_id}: nhãn IOC thiếu type/value/role")
    try:
        ioc = normalize(item.get("value"))
    except (TypeError, ValueError) as exc:
        raise GoldError(f"{document_id}: giá trị IOC không hợp lệ") from exc
    if item.get("type") != ioc.type.value:
        raise GoldError(f"{document_id}: type không khớp value")
    return {"type": ioc.type.value, "value": ioc.value, "role": item["role"]}
