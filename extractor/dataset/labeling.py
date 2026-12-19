"""Bộ công cụ gán nhãn cho nhóm: bảng CSV điền sẵn ứng viên, Cohen's kappa, gộp phân xử thành gold.

Ba lệnh (xem docs/huong-dan/gan-nhan.md):
    sheets  sinh mỗi báo cáo một bảng CSV, điền sẵn ứng viên IOC (regex C1) và mã ATT&CK viết sẵn trong bài
    kappa   so nhãn người 1 và người 2: Cohen's kappa + Jaccard, sinh bảng phân xử (đã điền ô hai người trùng)
    gold    đổi cột phan_xu thành bộ gold-v2 (manifest.json + annotations/<id>.gold.json + raw/) để
            chapter4.py chấm thẳng; --annotator-id khác "gold" (ví dụ ann-1 với cột nguoi_1) thì xuất tệp
            gold-pilot-v1 của từng người như cũ, dùng cho check_gold_pilot.py
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
for source_dir in (REPO_ROOT / "core", REPO_ROOT / "extractor"):
    if str(source_dir) not in sys.path:
        sys.path.insert(0, str(source_dir))

from phonghoa_core.extract import extract_iocs  # noqa: E402
from phonghoa_core.ioc import normalize  # noqa: E402
from phonghoa_extractor.eval_gold import GOLD_ANNOTATOR, GOLD_V2, V2_SPLITS  # noqa: E402
from phonghoa_extractor.evidence import find_ioc_occurrences  # noqa: E402
from phonghoa_extractor.gold_pilot import ID32, ID64, GoldPilotError, evidence_list  # noqa: E402

COLUMNS = [
    "doc_id", "loai", "gia_tri", "nguon", "so_lan", "vi_tri_dau",
    "ngu_canh", "bang_chung", "nguoi_1", "nguoi_2", "phan_xu", "ghi_chu",
]  # fmt: skip
IOC_LABELS = {"attacker", "victim", "benign", "khong"}
TTP_LABELS = {"co", "khong"}
TTP_ID = re.compile(r"\bT\d{4}(?:\.\d{3})?\b")
MAX_EVIDENCE = 16
CONTEXT = 80


class SheetError(ValueError):
    """Lỗi dữ liệu bảng gán nhãn; thông điệp tiếng Việt, chỉ rõ tệp và dòng."""


def _evidence(text: str, start: int, end: int) -> dict[str, object]:
    quote = text[start:end]
    return {"start": start, "end": end, "quote_sha256": hashlib.sha256(quote.encode("utf-8")).hexdigest()}


def _context(text: str, start: int, end: int, display: str) -> str:
    left = text[max(0, start - CONTEXT) : start]
    right = text[end : end + CONTEXT]
    snippet = " ".join(f"{left}[[{display}]]{right}".split())
    return re.sub("http", "hxxp", snippet, flags=re.IGNORECASE)


def _line_at(text: str, position: int, limit: int = 300) -> str:
    start = text.rfind("\n", 0, position) + 1
    end = text.find("\n", position)
    line = text[start : end if end >= 0 else len(text)].strip()
    return line[:limit]


def candidate_rows(doc_id: str, text: str) -> list[dict[str, str]]:
    """Ứng viên điền sẵn: IOC do regex C1 tìm + mã ATT&CK được viết thẳng trong bài. Người gán quyết định."""
    rows = []
    for ioc in extract_iocs(text):
        spans = find_ioc_occurrences(text, ioc)
        display = ioc.display()
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, loai=ioc.type.value, gia_tri=display, nguon="regex", so_lan=str(len(spans)))
        if spans:
            row.update(vi_tri_dau=str(spans[0][0]), ngu_canh=_context(text, *spans[0], display))
        rows.append(row)
    seen: dict[str, list[int]] = {}
    for match in TTP_ID.finditer(text):
        seen.setdefault(match.group(0), []).append(match.start())
    for attack_id, positions in seen.items():
        row = dict.fromkeys(COLUMNS, "")
        row.update(
            doc_id=doc_id,
            loai="ttp",
            gia_tri=attack_id,
            nguon="regex",
            so_lan=str(len(positions)),
            vi_tri_dau=str(positions[0]),
            bang_chung=_line_at(text, positions[0]),
        )
        rows.append(row)
    return rows


def write_sheet(path: Path, rows: list[dict[str, str]]) -> None:
    """CSV UTF-8 có BOM để Excel hiện đúng tiếng Việt; Google Sheets cũng mở được."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, COLUMNS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_sheet(path: Path) -> list[dict[str, str]]:
    """Đọc CSV do Excel/Google Sheets lưu lại (có hoặc không BOM, phân cách ',' hoặc ';')."""
    try:
        content = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise SheetError(f"{path.name}: không phải UTF-8, hãy lưu bằng 'CSV UTF-8'") from error
    header = content.split("\n", 1)[0]
    delimiter = ";" if header.count(";") > header.count(",") else ","
    reader = csv.DictReader(content.splitlines(), delimiter=delimiter)
    missing = {"doc_id", "loai", "gia_tri", "nguon", "bang_chung"} - set(reader.fieldnames or [])
    if missing:
        raise SheetError(f"{path.name}: thiếu cột {sorted(missing)}")
    rows = []
    for line_number, row in enumerate(reader, start=2):
        clean = {key: (row.get(key) or "").strip() for key in COLUMNS}
        if clean["doc_id"] or clean["gia_tri"]:
            clean["_where"] = f"{path.name}:{line_number}"
            rows.append(clean)
    return rows


def read_sheets(folder: Path) -> list[dict[str, str]]:
    paths = sorted(folder.glob("*.csv"))
    if not paths:
        raise SheetError(f"{folder}: không có tệp .csv")
    return [row for path in paths for row in read_sheet(path)]


def unit_key(row: dict[str, str]) -> tuple[str, str, str]:
    """Đơn vị so sánh: (doc_id, loại, giá trị chuẩn hóa) cho IOC; (doc_id, 'ttp', mã) cho TTP."""
    value = row["gia_tri"]
    if row["loai"] == "ttp" or (not row["loai"] and TTP_ID.fullmatch(value.upper())):
        if not TTP_ID.fullmatch(value.upper()):
            raise SheetError(f"{row['_where']}: mã ATT&CK '{value}' sai dạng (Txxxx hoặc Txxxx.yyy)")
        return row["doc_id"], "ttp", value.upper()
    try:
        ioc = normalize(value)
    except ValueError as error:
        raise SheetError(f"{row['_where']}: '{value}' không phải IOC hợp lệ") from error
    if row["loai"] and row["loai"] != ioc.type.value:
        raise SheetError(f"{row['_where']}: cột loai '{row['loai']}' khác loại thật '{ioc.type.value}'")
    return row["doc_id"], ioc.type.value, ioc.value


def labels(rows: list[dict[str, str]], column: str) -> dict[tuple[str, str, str], str]:
    """Nhãn của một cột. Ô trống là lỗi, trừ dòng do người kia tự thêm (tính là 'khong')."""
    result: dict[tuple[str, str, str], str] = {}
    problems = []
    for row in rows:
        key = unit_key(row)
        label = row[column].lower()
        allowed = TTP_LABELS if key[1] == "ttp" else IOC_LABELS
        if not label:
            if row["nguon"] == "regex" or column == "phan_xu":
                problems.append(f"{row['_where']}: cột {column} còn trống")
                continue
            label = "khong"
        if label not in allowed:
            problems.append(f"{row['_where']}: nhãn '{label}' không hợp lệ, chỉ nhận {sorted(allowed)}")
        elif result.get(key, label) != label:
            problems.append(f"{row['_where']}: '{row['gia_tri']}' bị gán hai nhãn khác nhau")
        else:
            result[key] = label
    if problems:
        raise SheetError(
            "\n".join(problems[:20])
            + (f"\n... và {len(problems) - 20} lỗi khác" if len(problems) > 20 else "")
        )
    return result


def cohen_kappa(a: int, b: int, c: int, d: int) -> float | None:
    """Bảng 2x2: a=cả hai dương, b=chỉ người 1, c=chỉ người 2, d=cả hai âm. N=0 hoặc P_e=1 thì N/A."""
    n = a + b + c + d
    if n == 0:
        return None
    p_o = (a + d) / n
    p_e = ((a + b) * (a + c) + (c + d) * (b + d)) / (n * n)
    return None if p_e == 1 else (p_o - p_e) / (1 - p_e)


def compare(
    first: dict[tuple[str, str, str], str],
    second: dict[tuple[str, str, str], str],
    kind: str,
    extra_negatives: int = 0,
) -> dict[str, object]:
    """kind='ioc': dương = attacker; kind='ttp': dương = co. Khóa thiếu ở một người = âm (đã gán đủ)."""
    positive = "co" if kind == "ttp" else "attacker"
    keys = [key for key in first.keys() | second.keys() if (key[1] == "ttp") == (kind == "ttp")]
    a = sum(first.get(key) == positive and second.get(key) == positive for key in keys)
    b = sum(first.get(key) == positive and second.get(key) != positive for key in keys)
    c = sum(first.get(key) != positive and second.get(key) == positive for key in keys)
    d = len(keys) - a - b - c + extra_negatives
    n = a + b + c + d
    kappa = cohen_kappa(a, b, c, d)
    return {
        "n": n,
        "a": a,
        "b": b,
        "c": c,
        "d": d,
        "p_o": round((a + d) / n, 6) if n else None,
        "kappa": None if kappa is None else round(kappa, 6),
        "jaccard": round(a / (a + b + c), 6) if a + b + c else None,
    }


def agreement_report(first, second, ttp_catalog_size: int = 0) -> dict[str, dict[str, object]]:
    """Kappa/Jaccard cho IOC attacker và TTP, tách theo ngôn ngữ (tiền tố vi-/en- của doc_id)."""
    report = {}
    for group in ("tat-ca", "vi", "en"):

        def pick(source, group=group):
            return {
                key: value for key, value in source.items() if group == "tat-ca" or key[0].startswith(group)
            }

        part_first, part_second = pick(first), pick(second)
        documents = {key[0] for key in part_first.keys() | part_second.keys()}
        ttp_units = sum(1 for key in part_first.keys() | part_second.keys() if key[1] == "ttp")
        extra = max(0, len(documents) * ttp_catalog_size - ttp_units) if ttp_catalog_size else 0
        report[group] = {
            "so_bao_cao": len(documents),
            "ioc_attacker": compare(part_first, part_second, "ioc"),
            "ttp": compare(part_first, part_second, "ttp", extra),
        }
    return report


def adjudication_rows(rows_first, rows_second, first, second) -> list[dict[str, str]]:
    """Bảng phân xử: mỗi đơn vị một dòng, ô phan_xu điền sẵn khi hai người trùng nhãn."""
    merged: dict[tuple[str, str, str], dict[str, str]] = {}
    for row in [*rows_first, *rows_second]:
        key = unit_key(row)
        current = merged.setdefault(key, {name: row[name] for name in COLUMNS})
        if row["bang_chung"] and current["bang_chung"] and row["bang_chung"] != current["bang_chung"]:
            if row["bang_chung"] not in current["ghi_chu"]:
                current["ghi_chu"] = f"{current['ghi_chu']} | bang_chung khac: {row['bang_chung']}".strip(
                    " |"
                )
        current["bang_chung"] = current["bang_chung"] or row["bang_chung"]
    result = []
    for key, row in sorted(merged.items()):
        row["nguoi_1"] = first.get(key, "khong")
        row["nguoi_2"] = second.get(key, "khong")
        row["phan_xu"] = row["nguoi_1"] if row["nguoi_1"] == row["nguoi_2"] else ""
        result.append(row)
    return result


def _locate_quote(text: str, quote: str) -> tuple[int, int] | None:
    """Tìm đoạn trích trong văn bản, chấp nhận khác biệt khoảng trắng/xuống dòng khi chép từ trang web."""
    words = quote.split()
    if not words:
        return None
    match = re.search(r"\s+".join(re.escape(word) for word in words), text)
    return match.span() if match else None


def build_annotation(
    doc_id: str,
    text: str,
    rows: list[dict[str, str]],
    *,
    column: str,
    annotator_id: str,
    attack_version: str,
    annotated_at: str,
    schema_version: str = "gold-pilot-v1",
) -> dict[str, object]:
    """Đổi một cột nhãn thành annotation gold-pilot-v1 hoặc gold-v2 (cùng thân); bằng chứng IOC = vị trí."""
    if ID64.fullmatch(doc_id) is None or ID32.fullmatch(annotator_id) is None:
        raise SheetError(
            f"doc_id '{doc_id}' hoặc annotator_id '{annotator_id}' sai dạng (chữ thường, số, '-')"
        )
    iocs, ttps = [], []
    for key, label in sorted(labels(rows, column).items()):
        if label == "khong":
            continue
        if key[1] == "ttp":
            ttps.append(_ttp_item(key, text, rows))
        else:
            iocs.append(_ioc_item(key, label, text))
    return {
        "schema_version": schema_version,
        "id": doc_id,
        "annotator_id": annotator_id,
        "annotated_at": annotated_at,
        "attack_version": attack_version,
        "raw_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "iocs": iocs,
        "ttps": ttps,
        "no_findings": not iocs and not ttps,
    }


def _ioc_item(key: tuple[str, str, str], role: str, text: str) -> dict[str, object]:
    ioc = normalize(key[2])
    spans = find_ioc_occurrences(text, ioc)[:MAX_EVIDENCE]
    if not spans:
        raise SheetError(f"{key[0]}: không tìm thấy '{key[2]}' trong văn bản, chỉ gán IOC có trong bài")
    evidence = [_evidence(text, start, end) for start, end in spans]
    _check(evidence, text, ioc)
    return {"type": key[1], "value": key[2], "role": role, "evidence": evidence}


def _ttp_item(key: tuple[str, str, str], text: str, rows: list[dict[str, str]]) -> dict[str, object]:
    quotes = [row["bang_chung"] for row in rows if row["bang_chung"] and unit_key(row) == key]
    span = next((found for quote in quotes if (found := _locate_quote(text, quote))), None)
    if span is None or span[1] - span[0] > 2048:
        raise SheetError(
            f"{key[0]} {key[2]}: bang_chung trống, không có trong văn bản hoặc dài quá 2048 ký tự"
        )
    evidence = [_evidence(text, *span)]
    _check(evidence, text, None)
    return {"attack_id": key[2], "evidence": evidence}


def _check(evidence: list[dict[str, object]], text: str, ioc) -> None:
    try:
        evidence_list(evidence, text, ioc)
    except GoldPilotError as error:
        raise SheetError(f"bằng chứng không đạt gold-pilot-v1: {error.code}") from error


def _cmd_sheets(args: argparse.Namespace) -> int:
    totals = {"bao_cao": 0, "ioc": 0, "ttp": 0}
    for path in sorted(args.text_dir.glob("*.txt")):
        target = args.out / f"{path.stem}.csv"
        if target.exists() and not args.overwrite:
            print(f"bỏ qua {target.name}: đã có (dùng --overwrite để ghi đè)")
            continue
        rows = candidate_rows(path.stem, path.read_text(encoding="utf-8"))
        write_sheet(target, rows)
        totals["bao_cao"] += 1
        totals["ioc"] += sum(row["loai"] != "ttp" for row in rows)
        totals["ttp"] += sum(row["loai"] == "ttp" for row in rows)
        print(f"{path.stem}: {len(rows)} ứng viên")
    print(json.dumps(totals, ensure_ascii=False))
    return 0


def _cmd_kappa(args: argparse.Namespace) -> int:
    rows_first = read_sheets(args.sheets)
    rows_second = read_sheets(args.sheets_2 or args.sheets)
    docs_first = {row["doc_id"] for row in rows_first}
    docs_second = {row["doc_id"] for row in rows_second}
    if docs_first != docs_second:
        raise SheetError(f"hai người chưa gán cùng bộ báo cáo: lệch {sorted(docs_first ^ docs_second)}")
    first, second = labels(rows_first, "nguoi_1"), labels(rows_second, "nguoi_2")
    report = agreement_report(first, second, args.ttp_catalog_size)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.out:
        merged = adjudication_rows(rows_first, rows_second, first, second)
        for doc_id in sorted(docs_first):
            write_sheet(args.out / f"{doc_id}.csv", [row for row in merged if row["doc_id"] == doc_id])
    return 0


def _language(doc_id: str) -> str:
    language = doc_id.split("-", 1)[0]
    if language not in {"vi", "en"}:
        raise SheetError(f"{doc_id}: gold-v2 lấy ngôn ngữ từ tiền tố id, cần dạng vi-NN hoặc en-NN")
    return language


def _read_splits(path: Path | None) -> dict[str, str]:
    """Sổ split (CSV hai cột id,split); id không có trong sổ dùng --split."""
    if path is None:
        return {}
    splits = {}
    for row in csv.DictReader(path.read_text(encoding="utf-8-sig").splitlines()):
        doc_id, split = (row.get("id") or "").strip(), (row.get("split") or "").strip()
        if split not in V2_SPLITS:
            raise SheetError(
                f"{path.name}: split '{split}' của '{doc_id}' không hợp lệ, chỉ nhận {sorted(V2_SPLITS)}"
            )
        splits[doc_id] = split
    return splits


def v2_manifest(args: argparse.Namespace, doc_ids: list[str]) -> dict[str, object]:
    """Manifest gold-v2; --out đã có manifest gold-v2 cùng phiên bản thì gộp thêm (xuất dev/test từng đợt)."""
    path, splits, documents = args.out / "manifest.json", _read_splits(args.split_file), {}
    if ID64.fullmatch(args.dataset_id) is None:
        raise SheetError(f"--dataset-id '{args.dataset_id}' sai dạng (chữ thường, số, '-')")
    if path.is_file():
        old = json.loads(path.read_text(encoding="utf-8"))
        if [old.get(key) for key in ("schema_version", "attack_version", "provenance")] != [
            GOLD_V2,
            args.attack_version,
            args.provenance,
        ]:
            raise SheetError(
                f"{path} đã có nhưng khác định dạng/phiên bản ATT&CK/nguồn gốc; hãy xuất ra thư mục mới"
            )
        documents = {item["id"]: item for item in old["documents"]}
    for doc_id in doc_ids:
        split = splits.get(doc_id, args.split)
        documents[doc_id] = {"id": doc_id, "language": _language(doc_id), "split": split, "tlp": "TLP:CLEAR"}
    return {
        "schema_version": GOLD_V2,
        "dataset_id": args.dataset_id,
        "provenance": args.provenance,
        "ioc_annotated": True,
        "attack_version": args.attack_version,
        "documents": [documents[key] for key in sorted(documents)],
    }


def _cmd_gold(args: argparse.Namespace) -> int:
    rows = read_sheets(args.sheets)
    doc_ids = sorted({row["doc_id"] for row in rows})
    v2 = args.annotator_id == GOLD_ANNOTATOR
    manifest = v2_manifest(args, doc_ids) if v2 else None
    written = 0
    for doc_id in doc_ids:
        text_path = args.text_dir / f"{doc_id}.txt"
        if not text_path.is_file():
            raise SheetError(f"{doc_id}: không có văn bản {text_path}")
        text = text_path.read_text(encoding="utf-8")
        annotation = build_annotation(
            doc_id,
            text,
            [row for row in rows if row["doc_id"] == doc_id],
            column=args.column,
            annotator_id=args.annotator_id,
            attack_version=args.attack_version,
            annotated_at=args.date,
            schema_version=GOLD_V2 if v2 else "gold-pilot-v1",
        )
        target = args.out / "annotations" / f"{doc_id}.{args.annotator_id}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(annotation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (args.out / "raw").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(text_path, args.out / "raw" / f"{doc_id}.txt")
        written += 1
    if manifest is not None:
        (args.out / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"đã ghi {written} tệp nhãn vào {args.out / 'annotations'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    sheets = commands.add_parser("sheets", help="sinh bảng CSV điền sẵn ứng viên")
    sheets.add_argument("--text-dir", required=True, type=Path)
    sheets.add_argument("--out", required=True, type=Path)
    sheets.add_argument("--overwrite", action="store_true")
    kappa = commands.add_parser("kappa", help="tính Cohen's kappa và sinh bảng phân xử")
    kappa.add_argument("--sheets", required=True, type=Path, help="thư mục bảng có cột nguoi_1")
    kappa.add_argument("--sheets-2", type=Path, help="thư mục bảng có cột nguoi_2 nếu mỗi người một bản")
    kappa.add_argument("--out", type=Path, help="thư mục ghi bảng phân xử")
    kappa.add_argument("--report", type=Path, help="ghi kết quả JSON")
    kappa.add_argument(
        "--ttp-catalog-size", type=int, default=0, help="số mã ATT&CK active để tính kappa TTP mở rộng"
    )
    gold = commands.add_parser(
        "gold", help="đổi cột nhãn thành bộ gold-v2 (hoặc tệp gold-pilot-v1 từng người)"
    )
    gold.add_argument("--sheets", required=True, type=Path)
    gold.add_argument("--text-dir", required=True, type=Path)
    gold.add_argument("--out", required=True, type=Path)
    gold.add_argument(
        "--attack-version", required=True, help="phiên bản ATT&CK đã ghim, ví dụ enterprise-attack-18.1"
    )
    gold.add_argument("--column", default="phan_xu", choices=("phan_xu", "nguoi_1", "nguoi_2"))
    gold.add_argument("--annotator-id", default="gold")
    gold.add_argument("--date", default=date.today().isoformat())
    gold.add_argument("--split", default="test", choices=sorted(V2_SPLITS), help="split mặc định (gold-v2)")
    gold.add_argument("--split-file", type=Path, help="sổ split CSV hai cột id,split (gold-v2)")
    gold.add_argument("--dataset-id", default="phonghoa-corpus", help="tên bộ dữ liệu (gold-v2)")
    gold.add_argument(
        "--provenance", default="human-supplied", choices=("human-supplied", "synthetic-fixture")
    )
    args = parser.parse_args(argv)
    try:
        return {"sheets": _cmd_sheets, "kappa": _cmd_kappa, "gold": _cmd_gold}[args.command](args)
    except SheetError as error:
        print(f"LỖI: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
