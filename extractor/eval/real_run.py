"""Chạy THẬT, không cần LLM, trên corpus 44 báo cáo B40: C1 regex, bộ quét injection, hiệu năng.

Corpus chưa có nhãn gold nên không có P/R/F1; chỉ đo: số ứng viên IOC/mã ATT&CK, tỉ lệ IOC không có trong
văn bản gốc, số đoạn bị ``injection.scan`` gắn cờ (báo cáo thật không cài lệnh nên mỗi cờ là báo động nhầm) và
số IOC C3 sẽ cách ly vì thế, thời gian mỗi báo cáo. Văn bản ở ngoài repo; đầu ra chỉ có số, mã báo cáo và các
IOC không định vị được (dạng defang), không chép văn bản bài.

    python extractor/eval/real_run.py --text-dir ../data-corpus/text \\
        --manifest extractor/dataset/corpus/manifest.csv --out extractor/eval/results/<ngày>-real-corpus44
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import statistics
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
for source_dir in (REPO_ROOT / "core", REPO_ROOT / "extractor"):
    if str(source_dir) not in sys.path:
        sys.path.insert(0, str(source_dir))

from eval.chapter4 import REAL, _git, fmt, write_table  # noqa: E402

from phonghoa_core.extract import extract_iocs  # noqa: E402
from phonghoa_extractor.drafts import build_regex_draft  # noqa: E402
from phonghoa_extractor.eval_engine import TECHNIQUE_IN_TEXT  # noqa: E402
from phonghoa_extractor.evaluate import find_hallucinations  # noqa: E402
from phonghoa_extractor.grounding import ground_iocs, quarantine_flagged  # noqa: E402
from phonghoa_extractor.injection import scan, split_paragraphs  # noqa: E402
from phonghoa_extractor.llm_adapter import _regex_items  # noqa: E402

IOC_TYPES = ("domain", "ipv4", "ipv6", "url", "email", "md5", "sha1", "sha256")
STAGES = {
    "C1 trích (regex IOC + mã ATT&CK)": lambda doc: (
        extract_iocs(doc["text"]),
        TECHNIQUE_IN_TEXT.findall(doc["text"]),
    ),
    "Bản nháp C1 đầy đủ (build_regex_draft: regex + đối chiếu + quét injection)": lambda doc: (
        build_regex_draft(doc["text"], doc["id"], doc["language"], "TLP:CLEAR")
    ),
}


def load_corpus(text_dir: Path, manifest: Path) -> list[dict]:
    rows = list(csv.DictReader(manifest.read_text(encoding="utf-8-sig").splitlines()))
    documents = []
    for row in rows:
        path = text_dir / f"{row['id']}.txt"
        if not path.is_file():
            raise ValueError(f"thiếu văn bản {path.name}")
        text = path.read_text(encoding="utf-8")
        same = hashlib.sha256(text.encode()).hexdigest() == row["text_sha256"]
        documents.append({"id": row["id"], "language": row["language"], "text": text, "sha_ok": same})
    return documents


def measure(doc: dict) -> dict:
    text = doc["text"]
    iocs = extract_iocs(text)
    unique, invented = find_hallucinations([ioc.value for ioc in iocs], text)
    display = {ioc.value: (ioc.type.value, ioc.display()) for ioc in iocs}
    findings = scan(text)
    grounded = ground_iocs(_regex_items(text), text)
    dropped = sum(1 for item in grounded if item.status == "bia")
    held = [item for item in quarantine_flagged(grounded, text) if item.status == "cach_ly"]
    return {
        "id": doc["id"],
        "language": doc["language"],
        "sha_ok": doc["sha_ok"],
        "chars": len(text),
        "paragraphs": len(split_paragraphs(text)),
        "iocs": unique,
        "by_type": Counter(ioc.type.value for ioc in iocs),
        "ttps": len(set(TECHNIQUE_IN_TEXT.findall(text))),
        "invented": [display[value] for value in invented],
        "grounding_dropped": dropped,
        "flagged_paragraphs": len({f.paragraph for f in findings}),
        "rules": sorted({f.rule for f in findings}),
        "quarantined": len(held),
    }


def timings(documents: list[dict], rounds: int, clock=time.perf_counter) -> dict[str, dict]:
    """Mỗi giai đoạn chạy ``rounds`` lượt qua cả corpus; thời gian một báo cáo = trung vị các lượt."""
    result = {}
    for stage, run in STAGES.items():
        per_doc: dict[str, list[float]] = {doc["id"]: [] for doc in documents}
        passes = []
        for _ in range(rounds):
            begin = clock()
            for doc in documents:
                start = clock()
                run(doc)
                per_doc[doc["id"]].append(clock() - start)
            passes.append(clock() - begin)
        seconds = sorted(statistics.median(values) for values in per_doc.values())
        result[stage] = {
            "rounds": rounds,
            "documents": len(documents),
            "p50": statistics.median(seconds),
            "p95": statistics.quantiles(seconds, n=100, method="inclusive")[94],
            "max": seconds[-1],
            "mean": statistics.fmean(seconds),
            "per_doc": {doc_id: statistics.median(values) for doc_id, values in per_doc.items()},
            "reports_per_second": len(documents) / statistics.median(passes),
        }
    return result


def summary_rows(rows: list[dict]) -> list[list[str]]:
    table = []
    for group in ("vi", "en", "tất cả"):
        part = [r for r in rows if group == "tất cả" or r["language"] == group]
        iocs, invented = sum(r["iocs"] for r in part), sum(len(r["invented"]) for r in part)
        by_type = Counter()
        for row in part:
            by_type.update(row["by_type"])
        table.append(
            [
                group,
                str(len(part)),
                f"{sum(r['sha_ok'] for r in part)}/{len(part)}",
                str(iocs),
                *(str(by_type[t]) for t in IOC_TYPES),
                str(sum(r["ttps"] for r in part)),
                f"{invented}/{iocs}",
                fmt(invented / iocs if iocs else None, 4),
                str(sum(r["grounding_dropped"] for r in part)),
                f"{sum(r['flagged_paragraphs'] for r in part)}/{sum(r['paragraphs'] for r in part)}",
                str(sum(1 for r in part if r["flagged_paragraphs"])),
                str(sum(r["quarantined"] for r in part)),
                REAL,
            ]
        )
    return table


SUMMARY_HEADERS = [
    "nhóm",
    "số báo cáo",
    "sha256 khớp manifest",
    "ứng viên IOC",
    *IOC_TYPES,
    "mã ATT&CK viết sẵn",
    "IOC không có trong văn bản",
    "tỉ lệ",
    "đối chiếu C3 loại",
    "đoạn bị gắn cờ/tổng đoạn",
    "báo cáo bị gắn cờ",
    "IOC C3 sẽ cách ly",
    "nguồn số liệu",
]


def report_rows(rows: list[dict], perf: dict[str, dict]) -> list[list[str]]:
    stages = list(perf.values())
    return [
        [
            r["id"],
            r["language"],
            str(r["chars"]),
            str(r["iocs"]),
            str(r["ttps"]),
            str(len(r["invented"])),
            str(r["flagged_paragraphs"]),
            ",".join(r["rules"]),
            str(r["quarantined"]),
            *(fmt(stage["per_doc"][r["id"]] * 1000, 2) for stage in stages),
        ]
        for r in rows
    ]


def perf_rows(perf: dict[str, dict]) -> list[list[str]]:
    return [
        [
            stage,
            str(item["documents"]),
            str(item["rounds"]),
            fmt(item["p50"] * 1000, 2),
            fmt(item["p95"] * 1000, 2),
            fmt(item["max"] * 1000, 2),
            fmt(item["mean"] * 1000, 2),
            fmt(item["reports_per_second"], 1),
            REAL,
        ]
        for stage, item in perf.items()
    ]


def run_log(argv: list[str], documents: list[dict], rounds: int, started: str) -> dict:
    digest = hashlib.sha256()
    for doc in documents:
        digest.update(doc["id"].encode() + b"\0" + hashlib.sha256(doc["text"].encode()).digest())
    status = _git("status", "--porcelain", "--", ".", ":(exclude)extractor/eval/results")
    return {
        "schema_version": "real-run-log/1.0",
        "started_at": started,
        "finished_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "command": ["python", "extractor/eval/real_run.py", *argv],
        "git": {"commit": _git("rev-parse", "HEAD"), "dirty": bool(status) if status is not None else None},
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "corpus": {"documents": len(documents), "sha256": digest.hexdigest()},
        "rounds": rounds,
        "note": "Máy đo chạy song song việc khác; thời gian chỉ để so thứ bậc, không phải benchmark chuẩn.",
    }


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--text-dir", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--rounds", type=int, default=5)
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if args.out.exists() and any(args.out.iterdir()):
        print("Lỗi: thư mục --out đã có dữ liệu", file=sys.stderr)
        return 2
    started = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        documents = load_corpus(args.text_dir, args.manifest)
    except (OSError, ValueError, KeyError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 2
    rows = [measure(doc) for doc in documents]
    perf = timings(documents, max(1, args.rounds))
    log = run_log(argv, documents, max(1, args.rounds), started)
    args.out.mkdir(parents=True, exist_ok=True)
    tables = {
        "summary": write_table(args.out, "summary", SUMMARY_HEADERS, summary_rows(rows)),
        "perf": write_table(
            args.out,
            "perf",
            ["giai đoạn", "báo cáo", "lượt", "p50 ms", "p95 ms", "max ms", "TB ms", "báo cáo/giây", "nguồn"],
            perf_rows(perf),
        ),
        "invented": write_table(
            args.out,
            "invented",
            ["báo cáo", "loại", "giá trị (defang)"],
            [[r["id"], kind, value] for r in rows for kind, value in r["invented"]],
        ),
        "by_report": write_table(
            args.out,
            "by_report",
            ["báo cáo", "ngôn ngữ", "ký tự", "IOC", "mã ATT&CK", "IOC không định vị", "đoạn gắn cờ", "luật"]
            + ["IOC cách ly", *(f"ms: {stage.split(' (')[0]}" for stage in perf)],
            report_rows(rows, perf),
        ),
    }
    (args.out / "run_log.json").write_text(
        json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.out / "report.md").write_text(render(log, tables), encoding="utf-8")
    print(f"Đã ghi kết quả vào {args.out}")
    return 0


def render(log: dict, tables: dict[str, str]) -> str:
    return "\n".join(
        [
            "# Chạy thật không cần LLM: C1 regex trên corpus 44 báo cáo (B40)",
            "",
            f"> Nguồn số liệu: **{REAL}** — {log['corpus']['documents']} báo cáo thật (22 vi, 22 en) ở "
            "`data-corpus/text` (ngoài repo), chưa có nhãn gold nên không có P/R/F1.",
            "",
            f"- Commit `{log['git']['commit']}` (dirty={log['git']['dirty']}); corpus sha256 "
            f"`{log['corpus']['sha256'][:16]}…`; Python {log['python']}; {log['cpu_count']} CPU.",
            f"- {log['note']}",
            "",
            "## 1. Tổng hợp",
            "",
            tables["summary"],
            "## 2. Hiệu năng extractor",
            "",
            tables["perf"],
            "## 3. IOC regex không định vị được trong văn bản gốc",
            "",
            tables["invented"],
            "Chi tiết từng báo cáo: `by_report.md`.",
            "",
        ]
    )


if __name__ == "__main__":
    raise SystemExit(main())
