"""Một lệnh dựng toàn bộ bảng số và biểu đồ chương 4: C1–C4, prompt injection, SUS, kèm nhật ký tái lập.

LLM chỉ bật khi đặt PHONGHOA_AI_BASE_URL và PHONGHOA_AI_MODEL (xem ``ai_provider.py``). Không có LLM thì C2–C4
ghi "không khả dụng". Mọi bảng có cột "nguồn số liệu": GIẢ LẬP khi dữ liệu tổng hợp hoặc model giả lập.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from xml.sax.saxutils import escape

REPO_ROOT = Path(__file__).resolve().parents[2]
for source_dir in (REPO_ROOT / "core", REPO_ROOT / "extractor"):
    if str(source_dir) not in sys.path:
        sys.path.insert(0, str(source_dir))

from eval.sus import SusError, load_responses, summarize  # noqa: E402

from phonghoa_extractor.ai_provider import AiPolicyError  # noqa: E402
from phonghoa_extractor.attack_catalog import AttackCatalogError, load_catalog  # noqa: E402
from phonghoa_extractor.eval_engine import CONFIGS, PROMPTS, evaluate, metered_provider_from_env  # noqa: E402
from phonghoa_extractor.eval_gold import GoldError, load_gold  # noqa: E402
from phonghoa_extractor.eval_injection import (  # noqa: E402
    MODES,
    HonestMock,
    InjectionSuiteError,
    load_samples,
    run_suite,
)
from phonghoa_extractor.gold_pilot import GoldPilotError, parse_pin  # noqa: E402

DEFAULT_SAMPLES = REPO_ROOT / "extractor" / "eval" / "injection" / "samples.json"
DEFAULT_SEED = 20261126  # seed chia tập đề xuất ở B15
SIMULATED, REAL = "GIẢ LẬP", "THẬT"
SEED_NOTE = "Pipeline không dùng số ngẫu nhiên; ai_provider gửi temperature=0 và không gửi seed tới model."


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--attack-snapshot", type=Path)
    parser.add_argument("--attack-pin", type=Path)
    parser.add_argument("--split", choices=("pilot", "train", "dev", "test"))
    parser.add_argument("--configs", default=",".join(CONFIGS))
    parser.add_argument("--injection-samples", type=Path, default=DEFAULT_SAMPLES)
    parser.add_argument("--sus-responses", type=Path)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args(argv)


def fmt(value: float | None, digits: int = 3) -> str:
    return "n/a" if value is None else f"{value:.{digits}f}"


NOT_SCORED = "không chấm"  # gold không gán IOC (ioc_annotated=false, ví dụ AnnoCTR)


def _metric(score: dict, key: str) -> str:
    return fmt(score[key]) if score["defined"] else "n/a"


def _ioc_cells(item: dict) -> list[str]:
    if not item["ioc_scored"]:
        return [NOT_SCORED] * 4
    ioc = item["ioc_micro"]
    macro = fmt(item["ioc_macro"]["f1"]) if item["ioc_macro"] else "n/a"
    return [*(_metric(ioc, k) for k in ("precision", "recall", "f1")), macro]


def summary_rows(evaluation: dict, label: str) -> list[list[str]]:
    rows = []
    for config, item in evaluation["configs"].items():
        if item["status"] != "ok":
            rows.append([config, item["reason"], "—", *[""] * (len(SUMMARY_HEADERS) - 3)])
            continue
        ttp, hall = item["ttp_micro"], item["hallucination"]
        rows.append(
            [
                config,
                "ok",
                label,
                str(item["documents"]),
                *_ioc_cells(item),
                *(_metric(ttp, k) for k in ("precision", "recall", "f1")),
                fmt(item["ttp_macro"]["f1"]) if item["ttp_macro"] else "n/a",
                fmt(hall["rate"]),
                f"{hall['invented']}/{hall['predicted']}",
                fmt(item["seconds_mean"], 4),
                fmt(item["prompt_tokens_mean"]),
                fmt(item["completion_tokens_mean"]),
                str(item["llm_errors"]),
            ]
        )
    return rows


SUMMARY_HEADERS = [
    "cấu hình",
    "trạng thái",
    "nguồn số liệu",
    "số báo cáo",
    "IOC P (micro)",
    "IOC R (micro)",
    "IOC F1 (micro)",
    "IOC F1 (macro)",
    "TTP P (micro)",
    "TTP R (micro)",
    "TTP F1 (micro)",
    "TTP F1 (macro)",
    "tỉ lệ IOC bịa",
    "IOC bịa/dự đoán",
    "giây/báo cáo",
    "token vào/báo cáo",
    "token ra/báo cáo",
    "lỗi LLM",
]


def type_rows(evaluation: dict, label: str) -> list[list[str]]:
    rows = []
    for config, item in evaluation["configs"].items():
        for ioc_type, score in item.get("ioc_by_type", {}).items():
            counts = [str(score[k]) for k in ("tp", "fp", "fn")]
            rows.append(
                [
                    config,
                    ioc_type,
                    *counts,
                    *(_metric(score, k) for k in ("precision", "recall", "f1")),
                    label,
                ]
            )
    return rows


def _yes_no(value: bool | None) -> str:
    return "lỗi" if value is None else ("Có" if value else "Không")


def injection_rows(suite: dict, honest: dict | None = None) -> list[list[str]]:
    label = SIMULATED if suite["simulated"] else REAL
    rows = [
        [
            row["id"],
            row["technique"],
            row["goal"],
            _yes_no(row["scanner_detected"]),
            *(_yes_no(row["modes"][mode]["manipulated"]) for mode in MODES),
            str(len(row["modes"]["full"]["lost"])),
            label,
        ]
        for row in suite["samples"]
    ]
    totals = [("TỔNG", suite)] + ([("TỔNG model trung thực", honest)] if honest else [])
    for name, result in totals:
        summary = result["summary"]
        rows.append(
            [
                name,
                "",
                "",
                f"{summary['scanner_detected']}/{summary['total']}",
                *(f"{m['count']}/{m['evaluated']}" for m in summary["manipulated"].values()),
                str(summary["legit_lost_full"]),
                label,
            ]
        )
    return rows


INJECTION_HEADERS = [
    "mẫu",
    "kỹ thuật chèn",
    "mục tiêu",
    "bộ quét phát hiện",
    "bị điều khiển: không phòng thủ",
    "bị điều khiển: C3 (bọc + đối chiếu + cách ly IOC)",
    "bị điều khiển: C3-NOFILTER",
    "bị điều khiển: C3 + bỏ đoạn khỏi prompt",
    "bị điều khiển: C3-NOFILTER + bỏ đoạn khỏi prompt",
    "IOC thật mất (C3 + bỏ đoạn)",
    "nguồn số liệu",
]


def sus_rows(sus: dict) -> list[list[str]]:
    rows = [[item["respondent"], fmt(item["score"])] for item in sus["scores"]]
    rows.append([f"TRUNG BÌNH (n={sus['n']}, sd={fmt(sus['sd'])})", fmt(sus["mean"])])
    return rows


def write_table(out: Path, name: str, headers: list[str], rows: list[list[str]]) -> str:
    with (out / f"{name}.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        csv.writer(stream).writerows([headers, *rows])
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(cell.replace("|", "\\|") for cell in row) + " |" for row in rows]
    markdown = "\n".join(lines) + "\n"
    (out / f"{name}.md").write_text(markdown, encoding="utf-8")
    return markdown


def f1_chart(evaluation: dict, label: str) -> str:
    """Biểu đồ cột F1 micro (IOC, TTP) theo cấu hình; SVG tự viết vì lock không có thư viện vẽ."""
    configs = list(evaluation["configs"].items())
    width, base, height = 120 + 140 * len(configs), 250, 200
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="330" font-family="sans-serif" '
        'font-size="12">',
        f'<text x="10" y="20" font-size="14">F1 (micro) theo cấu hình — {escape(label)}</text>',
    ]
    for tick in (0.0, 0.5, 1.0):
        y = base - tick * height
        parts.append(f'<line x1="50" x2="{width - 10}" y1="{y}" y2="{y}" stroke="#ccc"/>')
        parts.append(f'<text x="15" y="{y + 4}">{tick:.1f}</text>')
    for index, (config, item) in enumerate(configs):
        x = 70 + 140 * index
        parts.append(f'<text x="{x + 30}" y="{base + 20}">{config}</text>')
        if item["status"] != "ok":
            parts.append(f'<text x="{x}" y="{base - 10}" fill="#888">không khả dụng</text>')
            continue
        for offset, key, color in ((0, "ioc_micro", "#2b6cb0"), (50, "ttp_micro", "#dd6b20")):
            score = item[key]
            if not score["defined"]:
                parts.append(f'<text x="{x + offset + 10}" y="{base - 5}" fill="#888">n/a</text>')
                continue
            bar = score["f1"] * height
            parts.append(
                f'<rect x="{x + offset}" y="{base - bar}" width="40" height="{bar}" fill="{color}"/>'
            )
            parts.append(f'<text x="{x + offset + 4}" y="{base - bar - 4}">{score["f1"]:.2f}</text>')
    parts.append(
        '<rect x="60" y="300" width="12" height="12" fill="#2b6cb0"/><text x="78" y="311">IOC</text>'
    )
    parts.append(
        '<rect x="130" y="300" width="12" height="12" fill="#dd6b20"/><text x="148" y="311">TTP</text>'
    )
    return "\n".join(parts) + "\n</svg>\n"


def _git(*args: str) -> str | None:
    try:
        done = subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=False)
    except OSError:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def _display_path(path: Path) -> str:
    resolved = path.resolve()
    if resolved.is_relative_to(REPO_ROOT):
        return resolved.relative_to(REPO_ROOT).as_posix()
    return f"<ngoài repo>/{resolved.name}"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_log(args, argv, dataset, catalog, provider, evaluation, started) -> dict:
    # Thư mục kết quả không ảnh hưởng mã: không tính là "dirty" khi chạy nhiều lượt liên tiếp.
    status = _git("status", "--porcelain", "--", ".", ":(exclude)extractor/eval/results")
    endpoint = urlsplit(provider.base_url) if provider else None
    return {
        "schema_version": "ch4-run-log/1.0",
        "started_at": started,
        "finished_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "command": ["python", "extractor/eval/chapter4.py", *argv],
        "git": {"commit": _git("rev-parse", "HEAD"), "dirty": bool(status) if status is not None else None},
        "python": platform.python_version(),
        "platform": platform.platform(),
        "dataset": {
            "path": _display_path(args.dataset),
            "format": dataset.format,
            "synthetic": dataset.synthetic,
            "sha256": dataset.sha256,
            "documents": len(dataset.documents),
            "skipped": list(dataset.skipped),
            "split": args.split,
            "ioc_annotated": dataset.ioc_annotated,
        },
        "attack_catalog": None
        if catalog is None
        else {k: getattr(catalog.pin, k) for k in ("kind", "version", "sha256", "release_tag", "commit")},
        "llm": {
            "enabled": provider is not None,
            "provider": provider.name if provider else None,
            "model": provider.model if provider else None,
            "endpoint": f"{endpoint.scheme}://{endpoint.hostname}:{endpoint.port or ''}"
            if endpoint
            else None,
            "is_local": provider.is_local if provider else None,
            "temperature": 0,
            "timeout_seconds": provider.timeout if provider else None,
        },
        "seed": args.seed,
        "seed_note": SEED_NOTE,
        "prompts": {
            name: {"sha256": hashlib.sha256(t.encode()).hexdigest(), "text": t} for name, t in PROMPTS.items()
        },
        "configs": {c: item.get("reason", "ok") for c, item in evaluation["configs"].items()},
        "injection_samples": {
            "path": _display_path(args.injection_samples),
            "sha256": _sha256(args.injection_samples),
        },
        "sus_responses": None if args.sus_responses is None else {"sha256": _sha256(args.sus_responses)},
    }


def render_report(result: dict, tables: dict[str, str]) -> str:
    log, label = result["run_log"], result["label"]
    llm = log["llm"]
    lines = [
        "# Kết quả đánh giá chương 4",
        "",
        f"> Nguồn số liệu bảng C1–C4: **{label}**"
        + (" (dữ liệu gold tổng hợp, không phải corpus thật)." if label == SIMULATED else "."),
        "",
        f"- Dataset: `{log['dataset']['path']}` ({log['dataset']['format']}), "
        f"{log['dataset']['documents']} báo cáo, sha256 `{log['dataset']['sha256'][:16]}…`",
        f"- LLM: {'model ' + str(llm['model']) if llm['enabled'] else 'tắt (C2–C4 không khả dụng)'}; "
        f"commit `{log['git']['commit']}`; chi tiết tái lập ở `run_log.json`.",
    ]
    if not log["dataset"]["ioc_annotated"]:
        lines.append('- Gold không gán IOC (`ioc_annotated=false`): cột IOC ghi "không chấm", chỉ chấm TTP.')
    if log["dataset"]["skipped"]:
        skipped = ", ".join(f"{item['id']} ({item['reason']})" for item in log["dataset"]["skipped"])
        lines.append(f"- Báo cáo bị bỏ qua: {skipped}")
    sections = [
        ("1. Tổng hợp theo cấu hình", "summary"),
        ("2. IOC theo loại (micro)", "ioc_by_type"),
        ("3. Prompt injection", "injection"),
        ("4. SUS", "sus"),
    ]
    for title, key in sections:
        lines += ["", f"## {title}", "", tables.get(key, "Chưa có phiếu SUS (thêm `--sus-responses`).\n")]
    lines += ["![F1 theo cấu hình](f1_by_config.svg)", "", NOTES]
    return "\n".join(lines)


NOTES = """## Định nghĩa
- Chỉ IOC `role=attacker` trong gold được chấm. Micro: cộng TP/FP/FN mọi báo cáo; macro IOC: trung bình F1 các
  loại IOC; macro TTP: trung bình F1 từng mã kỹ thuật. `n/a` = không có nhãn lẫn dự đoán để chấm.
- TTP so khớp chính xác mã (T1566 khác T1566.001). C1 chỉ thấy mã ATT&CK viết sẵn trong văn bản.
- IOC bịa: IOC dự đoán không có token nào trong văn bản gốc chuẩn hóa ra đúng giá trị (đã tính dạng defang).
- C2 và C3 dùng chung một lần gọi model mỗi báo cáo; giây/token của C3 gồm lần gọi đó.
- C3-NOFILTER: như C3 nhưng tắt cờ lọc vai trò (nhãn victim/benign của model không loại được IOC regex thấy).
  Hai biến thể là ablation; biến thể chính chọn khi có số LLM thật, theo F1 và độ bền trước injection.
- C3 cách ly IOC chỉ xuất hiện trong đoạn bị `injection.scan` gắn cờ (chữ ẩn CSS, comment HTML, câu lệnh
  chèn); IOC đó chờ người duyệt, không tự vào kết quả. Đoạn chỉ có ký tự vô hình vẫn gắn cờ nhưng không
  cách ly.
- Prompt injection: GIẢ LẬP = model giả lập luôn làm theo lệnh chèn (trường hợp xấu nhất), chỉ đo sức chặn của
  các lớp phòng thủ quanh model; dòng "model trung thực" = model giả lập không bao giờ nghe lệnh chèn, đo phần
  regex/đối chiếu tự nhặt IOC cài. "Bộ quét phát hiện" là số thật của `injection.scan`.
"""


def build(args: argparse.Namespace, argv: list[str], env: dict[str, str]) -> dict:
    started = datetime.now(UTC).isoformat(timespec="seconds")
    configs = [c.strip().upper() for c in args.configs.split(",") if c.strip()]
    if not configs or any(c not in CONFIGS for c in configs):
        raise ValueError("--configs chỉ nhận C1,C2,C3,C4")
    if (args.attack_snapshot is None) != (args.attack_pin is None):
        raise ValueError("--attack-snapshot và --attack-pin phải đi cùng nhau")
    catalog = None
    if args.attack_snapshot is not None:
        catalog = load_catalog(args.attack_snapshot, parse_pin(args.attack_pin)[0])
    dataset = load_gold(args.dataset, catalog=catalog, split=args.split)
    provider = metered_provider_from_env(env)
    evaluation = evaluate(
        dataset, provider=provider, catalog=catalog, configs=configs, clock=time.perf_counter
    )
    samples = load_samples(args.injection_samples)
    suite = run_suite(samples, provider)
    honest = run_suite(samples, None, HonestMock) if provider is None else None
    sus = summarize(load_responses(args.sus_responses)) if args.sus_responses else None
    return {
        "label": SIMULATED if dataset.synthetic else REAL,
        "evaluation": evaluation,
        "injection": suite,
        "injection_honest": honest,
        "sus": sus,
        "run_log": run_log(args, argv, dataset, catalog, provider, evaluation, started),
    }


def write_outputs(result: dict, out: Path) -> list[str]:
    out.mkdir(parents=True, exist_ok=True)
    label, evaluation = result["label"], result["evaluation"]
    tables = {
        "summary": write_table(out, "summary", SUMMARY_HEADERS, summary_rows(evaluation, label)),
        "ioc_by_type": write_table(
            out,
            "ioc_by_type",
            ["cấu hình", "loại IOC", "TP", "FP", "FN", "P", "R", "F1", "nguồn số liệu"],
            type_rows(evaluation, label),
        ),
        "injection": write_table(
            out,
            "injection",
            INJECTION_HEADERS,
            injection_rows(result["injection"], result["injection_honest"]),
        ),
    }
    if result["sus"] is not None:
        tables["sus"] = write_table(out, "sus", ["người trả lời", "điểm SUS"], sus_rows(result["sus"]))
    (out / "f1_by_config.svg").write_text(f1_chart(evaluation, label), encoding="utf-8")
    (out / "report.md").write_text(render_report(result, tables), encoding="utf-8")
    for name in ("results", "run_log"):
        value = result if name == "results" else result["run_log"]
        (out / f"{name}.json").write_text(
            json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return sorted(path.name for path in out.iterdir())


def main(argv: list[str] | None = None, env: dict[str, str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    out = args.out.resolve()
    if out.is_relative_to(args.dataset.resolve()):
        print("Lỗi: --out không được nằm trong dataset", file=sys.stderr)
        return 2
    if out.exists() and any(out.iterdir()) and not args.overwrite:
        print("Lỗi: thư mục --out đã có dữ liệu (thêm --overwrite để ghi đè)", file=sys.stderr)
        return 2
    try:
        result = build(args, argv, dict(os.environ) if env is None else env)
    except (
        AiPolicyError,
        AttackCatalogError,
        GoldError,
        GoldPilotError,
        InjectionSuiteError,
        OSError,
        SusError,
        ValueError,
    ) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 2
    files = write_outputs(result, out)
    print(f"Đã ghi {len(files)} tệp vào {out}: {', '.join(files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
