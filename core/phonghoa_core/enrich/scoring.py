"""Đưa kết quả làm giàu vào điểm F04, KHÔNG sửa công thức gốc trong `phonghoa_core.scoring`.

Quy tắc (công khai, giải thích được):
- VirusTotal "xác nhận độc hại" khi có ít nhất VT_MALICIOUS_MIN engine báo malicious.
- AbuseIPDB "xác nhận độc hại" khi abuseConfidenceScore ≥ ABUSEIPDB_CONFIDENCE_MIN.
- Mỗi xác nhận như vậy được tính thêm 1 nguồn xác nhận độc lập, độ tin cậy Admiralty C (0.6).
  Độ tin cậy chung = trung bình cộng theo số nguồn (giống cách portal gộp nhiều nguồn feed).
- RDAP, GeoIP, Shodan chỉ là ngữ cảnh cho analyst, không cộng điểm.
"""

from __future__ import annotations

from dataclasses import replace

from phonghoa_core.enrich.engine import EnrichmentReport
from phonghoa_core.scoring import ADMIRALTY_RELIABILITY, ScoreInput, ScoreResult, score

VT_MALICIOUS_MIN = 3
ABUSEIPDB_CONFIDENCE_MIN = 75
EXTERNAL_RELIABILITY = ADMIRALTY_RELIABILITY["C"]


def external_confirmations(report: EnrichmentReport) -> tuple[str, ...]:
    """Tên các provider bên ngoài đang xác nhận IOC là độc hại."""
    names = []
    vt = report.get("virustotal")
    if vt is not None and vt.status == "ok" and vt.data.get("malicious", 0) >= VT_MALICIOUS_MIN:
        names.append("VirusTotal")
    abuse = report.get("abuseipdb")
    if (
        abuse is not None
        and abuse.status == "ok"
        and abuse.data.get("confidence", 0) >= ABUSEIPDB_CONFIDENCE_MIN
    ):
        names.append("AbuseIPDB")
    return tuple(names)


def score_with_enrichment(inp: ScoreInput, report: EnrichmentReport) -> ScoreResult:
    """Điểm F04 có tính thêm xác nhận từ làm giàu; không có xác nhận thì bằng đúng score(inp)."""
    names = external_confirmations(report)
    if inp.allowlisted or not names:
        return score(inp)
    total = inp.confirmations + len(names)
    reliability = (inp.reliability * inp.confirmations + EXTERNAL_RELIABILITY * len(names)) / total
    days = inp.days_since_last_seen if inp.confirmations else 0.0  # chỉ có nguồn ngoài: dữ liệu vừa tra
    result = score(replace(inp, reliability=reliability, confirmations=total, days_since_last_seen=days))
    reason = f"{result.reason} (có {len(names)} xác nhận từ làm giàu: {', '.join(names)})"
    return ScoreResult(result.score, result.parts, reason)
