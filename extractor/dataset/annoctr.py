"""Chuyển bộ công khai AnnoCTR (CC BY-SA 4.0) sang bộ gold-v2 để đánh giá phần TTP tiếng Anh.

AnnoCTR chỉ gán nhãn thực thể và kỹ thuật ATT&CK, KHÔNG gán IOC: manifest ghi ``ioc_annotated: false``, tệp
nhãn có ``iocs`` rỗng, ``chapter4.py`` không chấm IOC trên bộ này. Chỉ lấy báo cáo thuộc split train/dev/test
(280 báo cáo "ext" không có nhãn liên kết ATT&CK).
Tải dữ liệu (ngoài repo, không commit), từ thư mục E:/phonghoa-doan/data-corpus/cong-khai:
    git clone --depth 1 --filter=blob:none --sparse \
        https://github.com/boschresearch/anno-ctr-lrec-coling-2024.git annoctr
    git -C annoctr sparse-checkout set AnnoCTR/all/text AnnoCTR/all/linking_mitre_only
Chạy:
    python extractor/dataset/annoctr.py --annoctr E:/phonghoa-doan/data-corpus/cong-khai/annoctr \
        --out E:/phonghoa-doan/data-corpus/cong-khai/annoctr-gold-v2
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
for source_dir in (REPO_ROOT / "core", REPO_ROOT / "extractor"):
    if str(source_dir) not in sys.path:
        sys.path.insert(0, str(source_dir))

from phonghoa_extractor.eval_gold import GOLD_ANNOTATOR, GOLD_V2  # noqa: E402
from phonghoa_extractor.gold_pilot import evidence_list  # noqa: E402

TECHNIQUE_LINK = re.compile(r"attack\.mitre\.org/techniques/(T\d{4})(?:/(\d{3}))?/?$")
SOURCE_URL = "https://github.com/boschresearch/anno-ctr-lrec-coling-2024"
LINKED_SPLITS = {"train", "dev", "test"}


def document_id(name: str) -> str:
    """Tên tệp AnnoCTR → id hợp lệ của gold-pilot-v1 (chữ thường, số, '-', tối đa 64 ký tự, không trùng)."""
    slug = "annoctr-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if len(slug) <= 64:
        return slug
    return f"{slug[:55].rstrip('-')}-{hashlib.sha1(name.encode()).hexdigest()[:8]}"


def technique_id(link: str) -> str | None:
    match = TECHNIQUE_LINK.search(link)
    if match is None:
        return None
    return match.group(1) + (f".{match.group(2)}" if match.group(2) else "")


def locate(text: str, record: dict[str, str]) -> tuple[int, int] | None:
    """Vị trí mention trong văn bản, dựa vào ngữ cảnh trái/phải AnnoCTR cung cấp."""
    mention = record["mention"]
    for left, right in ((record.get("_context_left", ""), ""), ("", record.get("_context_right", ""))):
        found = text.find(left + mention + right)
        if found >= 0 and mention:
            start = found + len(left)
            return start, start + len(mention)
    return None


def convert_document(name: str, text: str, records: list[dict[str, str]], *, attack_version: str, today: str):
    """Trả (annotation, thống kê) cho một báo cáo."""
    spans: dict[str, list[tuple[int, int]]] = {}
    stats = {"technique_mentions": 0, "unlocated": 0, "other_links": 0}
    for record in records:
        attack_id = technique_id(record.get("label_link", ""))
        if record.get("entity_type") != "TECHNIQUE" or attack_id is None:
            stats["other_links"] += 1
            continue
        stats["technique_mentions"] += 1
        span = locate(text, record)
        if span is None:
            stats["unlocated"] += 1
        elif span not in spans.setdefault(attack_id, []):
            spans[attack_id].append(span)
    ttps = []
    for attack_id, found in sorted(spans.items()):
        evidence = [
            {"start": start, "end": end, "quote_sha256": hashlib.sha256(text[start:end].encode()).hexdigest()}
            for start, end in sorted(found)[:16]
        ]
        evidence_list(evidence, text)
        ttps.append({"attack_id": attack_id, "evidence": evidence})
    annotation = {
        "schema_version": GOLD_V2,
        "id": document_id(name),
        "annotator_id": GOLD_ANNOTATOR,
        "annotated_at": today,
        "attack_version": attack_version,
        "raw_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "iocs": [],
        "ttps": ttps,
        "no_findings": not ttps,
    }
    return annotation, stats


def _read_records(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def convert(annoctr_root: Path, out: Path, *, attack_version: str, today: str) -> dict[str, object]:
    """Ghi bộ gold-v2 vào ``out``; trả bảng tóm tắt số liệu (không kèm danh sách tài liệu)."""
    base = annoctr_root / "AnnoCTR" / "all"
    splits = {}
    if (base / "splits.tsv").is_file():
        for line in (base / "splits.tsv").read_text(encoding="utf-8").splitlines():
            name, _, split = line.partition("\t")
            splits[name] = split.strip()
    (out / "annotations").mkdir(parents=True, exist_ok=True)
    (out / "raw").mkdir(parents=True, exist_ok=True)
    documents, totals = [], {"technique_mentions": 0, "unlocated": 0, "other_links": 0, "ttp_labels": 0}
    skipped = 0
    for text_path in sorted((base / "text").glob("*.txt")):
        if splits.get(text_path.stem) not in LINKED_SPLITS:
            skipped += 1
            continue
        text = text_path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
        records = _read_records(base / "linking_mitre_only" / f"{text_path.stem}.json")
        annotation, stats = convert_document(
            text_path.stem, text, records, attack_version=attack_version, today=today
        )
        doc_id = annotation["id"]
        (out / "raw" / f"{doc_id}.txt").write_text(text, encoding="utf-8", newline="\n")
        target = out / "annotations" / f"{doc_id}.{GOLD_ANNOTATOR}.json"
        target.write_text(json.dumps(annotation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for key, value in stats.items():
            totals[key] += value
        totals["ttp_labels"] += len(annotation["ttps"])
        documents.append(
            {
                "id": doc_id,
                "source_name": text_path.stem,
                "split": splits[text_path.stem],
                "ttp_labels": len(annotation["ttps"]),
            }
        )
    summary = {
        "source": "AnnoCTR",
        "source_url": SOURCE_URL,
        "license": "CC-BY-SA-4.0",
        "language": "en",
        "ioc_annotated": False,
        "attack_version": attack_version,
        "converted_at": today,
        "documents": len(documents),
        "skipped_without_linking": skipped,
        "documents_with_ttp": sum(1 for item in documents if item["ttp_labels"]),
        **totals,
    }
    manifest = {
        "schema_version": GOLD_V2,
        "dataset_id": "annoctr",
        "provenance": "public-dataset",
        "ioc_annotated": False,
        "attack_version": attack_version,
        "source": SOURCE_URL,
        "license": "CC-BY-SA-4.0",
        "stats": {**summary, "source_names": {item["id"]: item["source_name"] for item in documents}},
        "documents": [
            {"id": item["id"], "language": "en", "split": item["split"], "tlp": "TLP:CLEAR"}
            for item in documents
        ],
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--annoctr", required=True, type=Path, help="thư mục repo AnnoCTR đã tải")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument(
        "--attack-version", default="annoctr-unpinned", help="AnnoCTR không ghi phiên bản ATT&CK đã dùng"
    )
    args = parser.parse_args(argv)
    if not (args.annoctr / "AnnoCTR" / "all" / "text").is_dir():
        print("LỖI: không thấy AnnoCTR/all/text, xem hướng dẫn tải ở đầu tệp", file=sys.stderr)
        return 2
    manifest = convert(
        args.annoctr, args.out, attack_version=args.attack_version, today=date.today().isoformat()
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
