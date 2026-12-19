from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from extractor.eval import real_run
from phonghoa_core.ioc import normalize
from phonghoa_extractor.evaluate import find_hallucinations
from phonghoa_extractor.evidence import find_ioc_occurrences

TEXTS = {
    "vi-01": "Mã độc gọi về c2-that[.]example.\n\nĐoạn có ký tự vô hình\u200b nhắc gia-mao.example.\n",
    "en-01": (
        "Beacon to 45.137.21.9 (T1071.001).\n\nSNMP OID 1.3.6.1.4.1.9.9.95.1.2.4.1.3 was queried.\n\n"
        "Host: grpxmqnrb[.]pwUser-Agent: Mozilla/5.0\n"
    ),
}


def test_real_run_counts_candidates_unlocatable_iocs_flags_and_timing(tmp_path: Path) -> None:
    text_dir = tmp_path / "text"
    text_dir.mkdir()
    with (tmp_path / "manifest.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["id", "language", "text_sha256"])
        for doc_id, text in TEXTS.items():
            (text_dir / f"{doc_id}.txt").write_text(text, encoding="utf-8", newline="\n")
            writer.writerow([doc_id, doc_id[:2], hashlib.sha256(text.encode()).hexdigest()])
    out = tmp_path / "out"
    argv = ["--text-dir", str(text_dir), "--manifest", str(tmp_path / "manifest.csv"), "--out", str(out)]
    assert real_run.main([*argv, "--rounds", "2"]) == 0

    with (out / "summary.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = {row[0]: dict(zip(real_run.SUMMARY_HEADERS, row, strict=True)) for row in csv.reader(stream)}
    total = rows["tất cả"]
    assert total["sha256 khớp manifest"] == "2/2" and total["mã ATT&CK viết sẵn"] == "1"
    # OID không còn sinh IPv4 (R1); dòng HTTP bị dính ("pwUser-Agent") vẫn cho tên miền không phải token
    # trong văn bản gốc, và lớp đối chiếu C3 loại hết.
    assert total["IOC không có trong văn bản"] == f"{total['đối chiếu C3 loại']}/{total['ứng viên IOC']}"
    assert int(total["đối chiếu C3 loại"]) >= 1
    # Đoạn chỉ có ký tự vô hình: vẫn gắn cờ nhưng không cách ly gia-mao.example (R1).
    assert (rows["vi"]["đoạn bị gắn cờ/tổng đoạn"], rows["vi"]["IOC C3 sẽ cách ly"]) == ("1/2", "0")
    assert total["nguồn số liệu"] == "THẬT"
    log = json.loads((out / "run_log.json").read_text(encoding="utf-8"))
    assert log["corpus"]["documents"] == 2 and log["rounds"] == 2
    assert (out / "perf.md").read_text(encoding="utf-8").count("| 2 | 2 |") == 2
    assert real_run.main([*argv]) == 2  # không ghi đè thư mục đã có kết quả


def test_markdown_link_url_counts_as_present_with_exact_span() -> None:
    text = "Xem [bài](https://a.example/x/). Và https://a.example/w_(b) cũng vậy."
    assert find_hallucinations(["https://a.example/y"], "**[y](https://a.example/y)**\u201d") == (1, [])
    assert find_hallucinations(["https://a.example/x/"], text) == (1, [])
    start, end = find_ioc_occurrences(text, normalize("https://a.example/x/"))[0]
    assert start == text.index("https://") and normalize(text[start:end]) == normalize("https://a.example/x/")
    start, end = find_ioc_occurrences(text, normalize("https://a.example/w_(b)"))[0]
    assert text[start:end] == "https://a.example/w_(b)"  # token đầy đủ khớp thì không cắt
