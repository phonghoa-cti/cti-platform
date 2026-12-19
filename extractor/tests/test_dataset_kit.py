from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

from extractor.dataset import annoctr, corpus, labeling
from phonghoa_extractor.gold_pilot import validate_gold_pilot

ROOT = Path(__file__).parents[2]
MANIFEST = ROOT / "extractor" / "dataset" / "corpus" / "manifest.csv"
CATALOG = ROOT / "extractor" / "attack" / "fixtures" / "synthetic-catalog.json"
REPORT = (
    "Mã độc kết nối evil[.]example và 45.137.21.9.\n"
    "Kẻ tấn công gửi email lừa đảo có tệp đính kèm (T1566.001).\n"
)


def _entry(**values: str) -> dict[str, str]:
    columns, _ = corpus.read_manifest(MANIFEST)
    entry = dict.fromkeys(columns, "")
    entry.update(id="vi-99", language="vi", url="https://example.invalid/bai", **values)
    return entry


def _sheet_rows(doc_id: str, text: str, first: dict[str, str], second: dict[str, str]):
    rows = labeling.candidate_rows(doc_id, text)
    for row in rows:
        row["nguoi_1"] = first.get(row["gia_tri"], "khong")
        row["nguoi_2"] = second.get(row["gia_tri"], "khong")
        row["_where"] = f"{doc_id}.csv"
    return rows


# --- corpus.py -------------------------------------------------------------------------------------------


def test_html_to_text_keeps_largest_article_and_page_title() -> None:
    html = (
        "<html><head><title> Bài  phân tích </title><script>var x = 'menu';</script></head><body>"
        "<nav>Trang chủ | Tin tức</nav><article>Bài liên quan</article>"
        "<article><h1>Chiến dịch APT</h1><p>Mã độc kết nối evil[.]example &amp; gửi dữ liệu.</p></article>"
        "<footer>Bản quyền</footer></body></html>"
    )

    title, text = corpus.html_to_text(html)

    assert title == "Bài phân tích"
    assert text == "Chiến dịch APT\n\nMã độc kết nối evil[.]example & gửi dữ liệu.\n"


def test_html_title_ignores_svg_titles_and_keeps_aspnet_form_content() -> None:
    html = (
        "<title>Cảnh báo</title><body><svg><title>icons/chevron</title></svg>"
        "<form id='aspnetForm'><div>Nội dung cảnh báo nằm trong form ASP.NET</div></form></body>"
    )

    title, text = corpus.html_to_text(html)

    assert title == "Cảnh báo"
    assert "Nội dung cảnh báo nằm trong form ASP.NET" in text


def test_normalize_text_uses_lf_and_collapses_blank_lines() -> None:
    assert corpus.normalize_text("a  b \r\n\r\n\r\n\fc\rd\x00") == "a b\n\nc\nd\n"


def test_process_entry_downloads_html_and_fills_manifest(tmp_path: Path, monkeypatch) -> None:
    body = ("<title>Tiêu đề</title><main>" + "Nội dung báo cáo. " * 20 + "</main>").encode()
    monkeypatch.setattr(corpus, "download", lambda url: (200, body))
    entry = _entry()

    corpus.process_entry(entry, tmp_path, network=True)

    text = (tmp_path / "text" / "vi-99.txt").read_text(encoding="utf-8")
    assert (tmp_path / "raw" / "vi-99.html").read_bytes() == body
    assert entry["fetch_result"] == "ok" and entry["format"] == "html" and entry["title"] == "Tiêu đề"
    assert entry["text_sha256"] == hashlib.sha256(text.encode()).hexdigest()
    assert entry["text_chars"] == str(len(text)) and entry["http_status"] == "200" and entry["retrieved_at"]


def test_process_entry_without_network_never_downloads(tmp_path: Path, monkeypatch) -> None:
    def forbidden(url: str):
        raise AssertionError("không được gọi mạng")

    monkeypatch.setattr(corpus, "download", forbidden)
    entry = _entry()

    corpus.process_entry(entry, tmp_path, network=False)

    assert entry["fetch_result"] == "chua-tai"
    assert not (tmp_path / "text").exists()


def test_process_entry_records_http_error_without_text(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(corpus, "download", lambda url: (403, b""))
    entry = _entry()

    corpus.process_entry(entry, tmp_path, network=True)

    assert (entry["fetch_result"], entry["http_status"], entry["text_sha256"]) == ("http-403", "403", "")
    assert not (tmp_path / "text").exists()


def test_process_entry_uses_manual_download(tmp_path: Path) -> None:
    (tmp_path / "thu-cong").mkdir()
    (tmp_path / "thu-cong" / "vi-99.txt").write_text("Báo cáo tải tay.\r\n" * 20, encoding="utf-8")
    entry = _entry()

    corpus.process_entry(entry, tmp_path, network=False)

    assert entry["fetch_result"] == "ok-thu-cong" and entry["format"] == "txt"
    assert "\r" not in (tmp_path / "text" / "vi-99.txt").read_text(encoding="utf-8")


def test_download_rejects_non_https() -> None:
    with pytest.raises(ValueError):
        corpus.download("http://example.invalid/")


def test_repo_manifest_lists_44_reports_with_rights_and_hashes() -> None:
    columns, rows = corpus.read_manifest(MANIFEST)

    assert len(rows) == 44 and len({row["id"] for row in rows}) == 44
    assert sum(row["language"] == "vi" for row in rows) == sum(row["language"] == "en" for row in rows) == 22
    for row in rows:
        assert row["url"].startswith("https://") and row["title"] and row["terms_code"]
        assert row["source_license"] in {
            "public-domain",
            "cc-by-4.0",
            "cc-by-sa-4.0",
            "publisher-permission",
            "unknown",
        }
        if row["status"] == "thay-the":
            assert row["b15_url"].startswith("https://") and row["change_note"]
        if row["fetch_result"].startswith("ok"):
            assert len(row["text_sha256"]) == 64 and int(row["text_chars"]) > 0
    assert columns[0] == "id"


# --- labeling.py -----------------------------------------------------------------------------------------


def test_candidate_rows_prefill_defanged_iocs_and_written_attack_ids() -> None:
    rows = labeling.candidate_rows("vi-01", REPORT)
    by_value = {row["gia_tri"]: row for row in rows}

    assert set(by_value) == {"evil[.]example", "45[.]137[.]21[.]9", "T1566.001"}
    domain = by_value["evil[.]example"]
    assert (domain["loai"], domain["nguon"], domain["so_lan"], domain["vi_tri_dau"]) == (
        "domain",
        "regex",
        "1",
        "15",
    )
    assert "[[evil[.]example]]" in domain["ngu_canh"]
    ttp = by_value["T1566.001"]
    assert ttp["loai"] == "ttp" and ttp["bang_chung"].startswith("Kẻ tấn công gửi email")


def test_sheet_roundtrip_accepts_excel_semicolon_csv(tmp_path: Path) -> None:
    rows = labeling.candidate_rows("vi-01", REPORT)
    labeling.write_sheet(tmp_path / "vi-01.csv", rows)
    assert (tmp_path / "vi-01.csv").read_bytes().startswith(b"\xef\xbb\xbf")
    semicolon = tmp_path / "excel" / "vi-01.csv"
    semicolon.parent.mkdir()
    with semicolon.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, labeling.COLUMNS, delimiter=";")
        writer.writeheader()
        writer.writerows(rows)

    again = labeling.read_sheets(semicolon.parent)

    assert [row["gia_tri"] for row in again] == [row["gia_tri"] for row in rows]
    assert again[0]["_where"] == "vi-01.csv:2"


def test_cohen_kappa_matches_known_answers() -> None:
    assert labeling.cohen_kappa(30, 5, 5, 60) == pytest.approx(0.355 / 0.455)  # ví dụ B15, κ≈0,780
    assert labeling.cohen_kappa(20, 5, 10, 15) == pytest.approx(0.4)  # ví dụ kinh điển P_o=0,7; P_e=0,5
    assert labeling.cohen_kappa(10, 0, 0, 10) == 1.0
    assert labeling.cohen_kappa(0, 0, 0, 0) is None
    assert labeling.cohen_kappa(5, 0, 0, 0) is None  # P_e = 1


def test_compare_treats_unit_missing_at_other_annotator_as_negative() -> None:
    first = {("vi-01", "domain", "a.example"): "attacker", ("vi-01", "domain", "b.example"): "attacker"}
    second = {("vi-01", "domain", "a.example"): "attacker", ("vi-01", "domain", "c.example"): "victim"}

    result = labeling.compare(first, second, "ioc")

    assert (result["a"], result["b"], result["c"], result["d"]) == (1, 1, 0, 1)
    assert result["jaccard"] == 0.5 and result["kappa"] == pytest.approx(0.4)


def test_labels_rejects_blank_regex_rows_and_unknown_labels() -> None:
    rows = _sheet_rows("vi-01", REPORT, {}, {})
    by_type = {row["loai"]: row for row in rows}
    by_type["domain"]["nguoi_1"] = ""
    by_type["ttp"]["nguoi_1"] = "doc-hai"

    with pytest.raises(labeling.SheetError) as caught:
        labeling.labels(rows, "nguoi_1")

    assert "còn trống" in str(caught.value) and "doc-hai" in str(caught.value)
    added = dict(by_type["domain"], nguon="them", nguoi_1="", _where="x")
    assert labeling.labels([added], "nguoi_1") == {("vi-01", "domain", "evil.example"): "khong"}


def test_build_annotation_produces_gold_pilot_evidence() -> None:
    rows = _sheet_rows("vi-01", REPORT, {"evil[.]example": "attacker", "T1566.001": "co"}, {})
    next(row for row in rows if row["loai"] == "ttp")["bang_chung"] = "gửi email   lừa đảo\ncó tệp đính kèm"

    annotation = labeling.build_annotation(
        "vi-01",
        REPORT,
        rows,
        column="nguoi_1",
        annotator_id="ann-1",
        attack_version="v1",
        annotated_at="2026-12-19",
    )

    ioc = annotation["iocs"][0]
    assert (ioc["type"], ioc["value"], ioc["role"]) == ("domain", "evil.example", "attacker")
    assert REPORT[ioc["evidence"][0]["start"] : ioc["evidence"][0]["end"]] == "evil[.]example"
    ttp = annotation["ttps"][0]["evidence"][0]
    assert REPORT[ttp["start"] : ttp["end"]] == "gửi email lừa đảo có tệp đính kèm"
    assert annotation["raw_sha256"] == hashlib.sha256(REPORT.encode()).hexdigest()
    assert annotation["no_findings"] is False


def test_build_annotation_rejects_ioc_absent_from_text() -> None:
    added = dict.fromkeys(labeling.COLUMNS, "")
    added.update(doc_id="vi-01", gia_tri="khong-co.example", nguon="them", phan_xu="attacker", _where="x")

    with pytest.raises(labeling.SheetError, match="không tìm thấy"):
        labeling.build_annotation(
            "vi-01",
            REPORT,
            [added],
            column="phan_xu",
            annotator_id="gold",
            attack_version="v1",
            annotated_at="2026-12-19",
        )


def test_exported_annotations_pass_gold_pilot_validator(tmp_path: Path) -> None:
    snapshot = tmp_path / "catalog.json"
    snapshot.write_bytes(CATALOG.read_bytes())
    snapshot_hash = hashlib.sha256(snapshot.read_bytes()).hexdigest()
    pin = tmp_path / "pin.json"
    pin.write_text(
        json.dumps(
            {
                "kind": "synthetic",
                "version": "synthetic-1",
                "sha256": snapshot_hash,
                "source_url": None,
                "release_tag": None,
                "commit": None,
                "provenance": "hand-authored-test-fixture",
            }
        ),
        encoding="utf-8",
    )
    dataset = tmp_path / "dataset"
    for folder in ("records", "annotations", "raw"):
        (dataset / folder).mkdir(parents=True)
    (dataset / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "gold-pilot-v1",
                "dataset_id": "kit-five",
                "purpose": "human-annotation-pilot",
                "provenance": "synthetic-fixture",
                "document_count": 5,
            }
        ),
        encoding="utf-8",
    )
    for index in range(5):
        doc_id = f"doc-{index}"
        text = f"Máy nhiễm liên hệ evil{index}[.]example.\nKẻ tấn công thực hiện hành vi thử nghiệm T1000.\n"
        (dataset / "raw" / f"{doc_id}.txt").write_text(text, encoding="utf-8", newline="\n")
        record = {
            "schema_version": "gold-pilot-v1",
            "id": doc_id,
            "source": {
                "url": f"https://example.invalid/{doc_id}",
                "publisher": "Giả lập",
                "published_date": "2026-12-01",
                "retrieved_at": "2026-12-02",
                "source_license": "cc-by-4.0",
                "storage_right": "local-only",
            },
            "language": "vi",
            "tlp": "TLP:CLEAR",
            "raw": {"present": True, "sha256": hashlib.sha256(text.encode()).hexdigest()},
            "duplicate_group": doc_id,
            "split": "pilot",
            "attack": {"version": "synthetic-1", "sha256": snapshot_hash},
        }
        (dataset / "records" / f"{doc_id}.meta.json").write_text(json.dumps(record), encoding="utf-8")
        labels = {f"evil{index}[.]example": "attacker", "T1000": "co"}
        rows = _sheet_rows(doc_id, text, labels, labels if index else {"T1000": "co"})
        for column, annotator in (("nguoi_1", "ann-1"), ("nguoi_2", "ann-2")):
            annotation = labeling.build_annotation(
                doc_id,
                text,
                rows,
                column=column,
                annotator_id=annotator,
                attack_version="synthetic-1",
                annotated_at="2026-12-19",
            )
            target = dataset / "annotations" / f"{doc_id}.{annotator}.json"
            target.write_text(json.dumps(annotation, ensure_ascii=False), encoding="utf-8")

    report = json.loads(validate_gold_pilot(dataset, snapshot, pin).payload)

    assert report["status"] == "READY_FOR_ADJUDICATION"
    assert (
        report["cohort"]["ioc_agreement"]["intersection"] == 4
        and report["cohort"]["ioc_agreement"]["union"] == 5
    )
    assert report["cohort"]["ttp_agreement"]["ratio"] == 1.0


def test_cli_kappa_prefills_agreements_then_gold_requires_full_adjudication(tmp_path: Path, capsys) -> None:
    text_dir, sheets, adjudication, gold = (tmp_path / name for name in ("text", "sheets", "phan-xu", "gold"))
    text_dir.mkdir()
    (text_dir / "vi-01.txt").write_text(REPORT, encoding="utf-8", newline="\n")
    assert labeling.main(["sheets", "--text-dir", str(text_dir), "--out", str(sheets)]) == 0
    capsys.readouterr()
    rows = labeling.read_sheets(sheets)
    for row in rows:
        row["nguoi_1"] = "co" if row["loai"] == "ttp" else "attacker"
        row["nguoi_2"] = "co" if row["loai"] == "ttp" else ("victim" if row["loai"] == "ipv4" else "attacker")
    labeling.write_sheet(sheets / "vi-01.csv", rows)

    assert labeling.main(["kappa", "--sheets", str(sheets), "--out", str(adjudication)]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["tat-ca"]["ioc_attacker"]["a"] == 1 and printed["tat-ca"]["ioc_attacker"]["b"] == 1
    merged = {row["gia_tri"]: row for row in labeling.read_sheets(adjudication)}
    assert merged["evil[.]example"]["phan_xu"] == "attacker" and merged["45[.]137[.]21[.]9"]["phan_xu"] == ""

    gold_args = ["gold", "--sheets", str(adjudication), "--text-dir", str(text_dir), "--out", str(gold)]
    assert labeling.main([*gold_args, "--attack-version", "v1"]) == 2
    adjudicated = list(merged.values())
    adjudicated[[row["gia_tri"] for row in adjudicated].index("45[.]137[.]21[.]9")]["phan_xu"] = "attacker"
    labeling.write_sheet(adjudication / "vi-01.csv", adjudicated)
    assert labeling.main([*gold_args, "--attack-version", "v1", "--date", "2026-12-20"]) == 0
    annotation = json.loads((gold / "annotations" / "vi-01.gold.json").read_text(encoding="utf-8"))
    assert [item["value"] for item in annotation["iocs"]] == ["evil.example", "45.137.21.9"]
    assert (gold / "raw" / "vi-01.txt").read_text(encoding="utf-8") == REPORT


# --- annoctr.py ------------------------------------------------------------------------------------------


def test_annoctr_ids_and_technique_links() -> None:
    long_name = "zscaler_2022-01-01_" + "x" * 80
    assert annoctr.document_id("intel471_2020-03-26_analysis") == "annoctr-intel471-2020-03-26-analysis"
    assert len(annoctr.document_id(long_name)) <= 64
    assert annoctr.document_id(long_name) != annoctr.document_id(long_name + "y")
    assert annoctr.technique_id("https://attack.mitre.org/techniques/T1566/001") == "T1566.001"
    assert annoctr.technique_id("https://attack.mitre.org/techniques/T1566") == "T1566"
    assert annoctr.technique_id("https://attack.mitre.org/tactics/TA0001") is None


def test_annoctr_convert_keeps_linked_splits_and_locates_mentions(tmp_path: Path) -> None:
    base = tmp_path / "AnnoCTR" / "all"
    (base / "text").mkdir(parents=True)
    (base / "linking_mitre_only").mkdir()
    (base / "splits.tsv").write_text("doc_a\ttest\ndoc_b\text\n", encoding="utf-8")
    text = "The actor sent phishing emails. Later the actor sent phishing emails with attachments.\r\n"
    (base / "text" / "doc_a.txt").write_text(text, encoding="utf-8", newline="")
    (base / "text" / "doc_b.txt").write_text("unlabelled", encoding="utf-8")
    records = [
        {
            "mention": "sent phishing emails",
            "_context_left": "Later the actor ",
            "_context_right": " with attachments.",
            "entity_type": "TECHNIQUE",
            "label_link": "https://attack.mitre.org/techniques/T1566/001",
        },
        {
            "mention": "phishing",
            "entity_type": "TACTIC",
            "label_link": "https://attack.mitre.org/tactics/TA0001",
        },
    ]
    (base / "linking_mitre_only" / "doc_a.json").write_text(
        "\n".join(json.dumps(item) for item in records), encoding="utf-8"
    )

    manifest = annoctr.convert(
        tmp_path, tmp_path / "out", attack_version="annoctr-unpinned", today="2026-12-19"
    )

    assert (manifest["documents"], manifest["skipped_without_linking"], manifest["ttp_labels"]) == (1, 1, 1)
    assert manifest["ioc_annotated"] is False and manifest["other_links"] == 1
    annotation = json.loads(
        (tmp_path / "out" / "annotations" / "annoctr-doc-a.annoctr.json").read_text("utf-8")
    )
    evidence = annotation["ttps"][0]["evidence"][0]
    raw = (tmp_path / "out" / "raw" / "annoctr-doc-a.txt").read_text(encoding="utf-8")
    assert annotation["ttps"][0]["attack_id"] == "T1566.001" and annotation["iocs"] == []
    assert (evidence["start"], raw[evidence["start"] : evidence["end"]]) == (48, "sent phishing emails")
    assert annotation["raw_sha256"] == hashlib.sha256(raw.encode()).hexdigest()
