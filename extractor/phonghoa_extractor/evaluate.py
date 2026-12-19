"""Task 7 của X01: chấm Precision / Recall / F1 so với nhãn thủ công (chương 4).

- Precision: trong những gì máy trích ra, bao nhiêu phần đúng.
- Recall: trong những gì đúng (nhãn), máy tìm được bao nhiêu phần.
- F1: trung bình điều hòa của hai số trên.
- Micro: cộng dồn TP/FP/FN rồi mới tính; macro: tính F1 từng lớp (loại IOC, mã TTP) rồi lấy trung bình.
- Tỉ lệ bịa (hallucination): phần IOC dự đoán không xuất hiện trong văn bản gốc.
"""

from __future__ import annotations

from dataclasses import dataclass

from phonghoa_core.ioc import normalize
from phonghoa_extractor.evidence import find_ioc_occurrences


@dataclass(frozen=True)
class Score:
    tp: int
    fp: int
    fn: int

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else 0.0

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p + r else 0.0


def _norm_ioc(value: str) -> str:
    try:
        return normalize(value).value
    except ValueError:
        return value.strip().lower()


def score_sets(predicted: set[str], gold: set[str]) -> Score:
    return Score(tp=len(predicted & gold), fp=len(predicted - gold), fn=len(gold - predicted))


def score_iocs(predicted: list[str], gold: list[dict], attacker_only: bool = True) -> Score:
    """gold: danh sách nhãn theo GUIDELINE ({"type", "value", "role"}).

    Mặc định chỉ chấm IOC của kẻ tấn công.
    """
    gold_vals = {
        _norm_ioc(g["value"]) for g in gold if not attacker_only or g.get("role", "attacker") == "attacker"
    }
    return score_sets({_norm_ioc(p) for p in predicted}, gold_vals)


def score_techniques(predicted: list[str], gold: list[str]) -> Score:
    return score_sets({p.upper() for p in predicted}, {g.upper() for g in gold})


def micro_average(scores: list[Score]) -> Score:
    """Cộng dồn TP/FP/FN trên mọi báo cáo rồi mới tính — cách báo cáo chuẩn cho bảng tổng."""
    return Score(sum(s.tp for s in scores), sum(s.fp for s in scores), sum(s.fn for s in scores))


def score_iocs_by_type(predicted: list[str], gold: list[dict]) -> dict[str, Score]:
    """Chấm riêng từng loại IOC; giá trị dự đoán không chuẩn hóa được xếp vào loại "invalid"."""
    by_type: dict[str, list[str]] = {}
    for value in predicted:
        try:
            ioc_type = normalize(value).type.value
        except (TypeError, ValueError):
            ioc_type = "invalid"
        by_type.setdefault(ioc_type, []).append(value)
    attacker = [g for g in gold if g.get("role", "attacker") == "attacker"]
    types = set(by_type) | {g["type"] for g in attacker}
    return {
        ioc_type: score_iocs(by_type.get(ioc_type, []), [g for g in attacker if g["type"] == ioc_type])
        for ioc_type in sorted(types)
    }


def macro_average(scores: dict[str, Score]) -> dict[str, float] | None:
    """Trung bình P/R/F1 trên các lớp có dữ liệu (TP+FP+FN > 0); None nếu không có lớp nào."""
    used = [s for s in scores.values() if s.tp + s.fp + s.fn]
    if not used:
        return None
    return {
        "precision": sum(s.precision for s in used) / len(used),
        "recall": sum(s.recall for s in used) / len(used),
        "f1": sum(s.f1 for s in used) / len(used),
        "classes": len(used),
    }


def find_hallucinations(predicted: list[str], source_text: str) -> tuple[int, list[str]]:
    """Trả (số IOC dự đoán khác nhau, danh sách IOC bịa).

    IOC bịa = không chuẩn hóa được, hoặc không có token nào trong văn bản gốc chuẩn hóa ra đúng giá trị đó
    (đã tính cả dạng defang như evil[.]com).
    """
    unique: dict[str, str] = {}
    for value in predicted:
        unique.setdefault(_norm_ioc(value), value)
    invented = []
    for value in unique.values():
        try:
            ioc = normalize(value)
        except (TypeError, ValueError):
            invented.append(value)
            continue
        if not find_ioc_occurrences(source_text, ioc):
            invented.append(value)
    return len(unique), invented
