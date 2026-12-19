"""Tính điểm SUS (System Usability Scale) từ CSV phiếu trả lời.

CSV có cột ``respondent,q1,...,q10``, mỗi câu 1–5. Câu lẻ: điểm − 1; câu chẵn: 5 − điểm; tổng × 2,5 → 0–100.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

QUESTIONS = [f"q{index}" for index in range(1, 11)]


class SusError(ValueError):
    """Phiếu SUS sai định dạng."""


def sus_score(answers: list[int]) -> float:
    if len(answers) != 10 or any(type(a) is not int or not 1 <= a <= 5 for a in answers):
        raise SusError("cần đúng 10 câu, mỗi câu 1–5")
    return 2.5 * sum(a - 1 if index % 2 == 0 else 5 - a for index, a in enumerate(answers))


def load_responses(path: Path) -> list[tuple[str, list[int]]]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames is None or not {"respondent", *QUESTIONS} <= set(reader.fieldnames):
                raise SusError("CSV cần cột respondent,q1..q10")
            rows = [row for row in reader if any((v or "").strip() for v in row.values())]
    except (OSError, UnicodeError, csv.Error) as exc:
        raise SusError("không đọc được CSV phiếu SUS") from exc
    result = []
    for line, row in enumerate(rows, start=2):
        try:
            answers = [int(row[q]) for q in QUESTIONS]
        except (TypeError, ValueError) as exc:
            raise SusError(f"dòng {line}: câu trả lời phải là số 1–5") from exc
        result.append((row["respondent"].strip(), answers))
    return result


def summarize(responses: list[tuple[str, list[int]]]) -> dict:
    scores = [{"respondent": name, "score": sus_score(answers)} for name, answers in responses]
    values = [item["score"] for item in scores]
    return {
        "n": len(values),
        "mean": statistics.fmean(values) if values else None,
        "sd": statistics.stdev(values) if len(values) > 1 else None,
        "min": min(values, default=None),
        "max": max(values, default=None),
        "scores": scores,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--responses", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        summary = summarize(load_responses(args.responses))
    except SusError as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
