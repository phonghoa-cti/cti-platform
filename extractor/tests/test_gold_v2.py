"""Gold v2 đầu-cuối: bảng CSV → kappa → phân xử → gold-v2 → chapter4.py ra bảng; và các kiểm của loader v2."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from extractor.dataset import annoctr, labeling
from extractor.eval import chapter4
from phonghoa_extractor.eval_gold import GoldError, load_gold

REPORTS = {
    "vi-01": "Mã độc kết nối evil[.]example và 45.137.21.9.\n"
    "Kẻ tấn công gửi email lừa đảo có tệp đính kèm (T1566.001).\n",
    "en-01": "The loader beacons to c2-relay[.]example.\n"
    "The victim mail server mail.victim-corp.example relayed it.\n"
    "Initial access used spearphishing attachments (T1566.001).\n",
}
# Nhãn hai người: lệch nhau ở 45.137.21.9 (attacker/victim) và T1566.001 của en-01 (co/khong).
FIRST = {"evil[.]example": "attacker", "45[.]137[.]21[.]9": "attacker", "c2-relay[.]example": "attacker"}
SECOND = {**FIRST, "45[.]137[.]21[.]9": "victim"}
VICTIM = "mail[.]victim-corp[.]example"


def csv_rows(path: Path) -> dict[str, list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return {row[0]: row for row in csv.reader(stream)}


def label(row: dict[str, str], person: dict[str, str], ttp_en: str) -> str:
    if row["loai"] == "ttp":
        return ttp_en if row["doc_id"] == "en-01" else "co"
    return "victim" if row["gia_tri"] == VICTIM else person[row["gia_tri"]]


def build_gold(tmp_path: Path, capsys) -> Path:
    text_dir, sheets, adjudication, gold = (tmp_path / n for n in ("text", "sheets", "phan-xu", "gold"))
    text_dir.mkdir()
    for doc_id, text in REPORTS.items():
        (text_dir / f"{doc_id}.txt").write_text(text, encoding="utf-8", newline="\n")
    assert labeling.main(["sheets", "--text-dir", str(text_dir), "--out", str(sheets)]) == 0
    for path in sorted(sheets.glob("*.csv")):
        rows = labeling.read_sheet(path)
        for row in rows:
            row["nguoi_1"], row["nguoi_2"] = label(row, FIRST, "co"), label(row, SECOND, "khong")
        labeling.write_sheet(path, rows)
    capsys.readouterr()

    assert labeling.main(["kappa", "--sheets", str(sheets), "--out", str(adjudication)]) == 0
    agreement = json.loads(capsys.readouterr().out)["tat-ca"]
    assert (agreement["ioc_attacker"]["a"], agreement["ioc_attacker"]["b"]) == (2, 1)
    assert agreement["ioc_attacker"]["kappa"] == 0.5 and agreement["ttp"]["kappa"] == 0.0

    for path in sorted(adjudication.glob("*.csv")):
        rows = labeling.read_sheet(path)
        for row in rows:
            row["phan_xu"] = row["phan_xu"] or ("co" if row["loai"] == "ttp" else "attacker")
        labeling.write_sheet(path, rows)
    split_file = tmp_path / "split.csv"
    split_file.write_text("id,split\nvi-01,dev\n", encoding="utf-8")
    argv = ["gold", "--sheets", str(adjudication), "--text-dir", str(text_dir), "--out", str(gold)]
    argv += ["--attack-version", "enterprise-attack-20.1", "--provenance", "synthetic-fixture"]
    assert labeling.main([*argv, "--split-file", str(split_file), "--date", "2026-12-20"]) == 0
    return gold


def test_csv_to_kappa_to_adjudicated_gold_v2_to_chapter4_tables(tmp_path: Path, capsys) -> None:
    gold = build_gold(tmp_path, capsys)
    assert sorted(p.name for p in (gold / "annotations").iterdir()) == ["en-01.gold.json", "vi-01.gold.json"]
    manifest = json.loads((gold / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "gold-v2" and manifest["ioc_annotated"] is True
    assert [(d["id"], d["language"], d["split"]) for d in manifest["documents"]] == [
        ("en-01", "en", "test"),
        ("vi-01", "vi", "dev"),
    ]

    out = tmp_path / "ch4"
    assert chapter4.main(["--dataset", str(gold), "--out", str(out)], env={}) == 0
    c1 = csv_rows(out / "summary.csv")["C1"]
    # IOC: 3 attacker đúng, mail.victim-corp.example là FP (gold victim). TTP: T1566.001 đúng ở cả hai bài.
    assert c1[1:4] == ["ok", "GIẢ LẬP", "2"]
    assert c1[4:7] == ["0.750", "1.000", "0.857"] and c1[8:11] == ["1.000", "1.000", "1.000"]
    log = json.loads((out / "run_log.json").read_text(encoding="utf-8"))
    assert log["dataset"]["format"] == "gold-v2" and log["dataset"]["ioc_annotated"] is True

    dev = tmp_path / "ch4-dev"
    assert chapter4.main(["--dataset", str(gold), "--out", str(dev), "--split", "dev"], env={}) == 0
    assert csv_rows(dev / "summary.csv")["C1"][3:7] == ["1", "1.000", "1.000", "1.000"]


def test_gold_v2_loader_rejects_mixed_unadjudicated_files_and_tampering(tmp_path: Path, capsys) -> None:
    gold = build_gold(tmp_path, capsys)
    original = (gold / "annotations" / "vi-01.gold.json").read_text(encoding="utf-8")
    (gold / "annotations" / "vi-01.ann-1.json").write_text(original, encoding="utf-8")
    with pytest.raises(GoldError, match="invalid_inventory"):
        load_gold(gold)
    (gold / "annotations" / "vi-01.ann-1.json").unlink()

    value = json.loads(original)
    (gold / "annotations" / "vi-01.gold.json").write_text(json.dumps({**value, "annotator_id": "ann-1"}))
    with pytest.raises(GoldError, match="invalid_annotation"):
        load_gold(gold)
    (gold / "annotations" / "vi-01.gold.json").write_text(original, encoding="utf-8")
    (gold / "raw" / "vi-01.txt").write_text(REPORTS["vi-01"] + "thêm", encoding="utf-8")
    with pytest.raises(GoldError, match="invalid_annotation"):
        load_gold(gold)


def test_gold_command_merges_batches_keeps_pilot_export_and_refuses_other_attack_version(
    tmp_path: Path, capsys
) -> None:
    gold = build_gold(tmp_path, capsys)
    argv = ["gold", "--sheets", str(tmp_path / "phan-xu"), "--text-dir", str(tmp_path / "text")]
    assert labeling.main([*argv, "--out", str(gold), "--attack-version", "khac"]) == 2
    pilot = tmp_path / "pilot"
    pilot_argv = [*argv, "--out", str(pilot), "--attack-version", "v1", "--annotator-id", "ann-1"]
    assert labeling.main([*pilot_argv, "--column", "nguoi_1"]) == 0
    annotation = json.loads((pilot / "annotations" / "vi-01.ann-1.json").read_text(encoding="utf-8"))
    assert annotation["schema_version"] == "gold-pilot-v1" and not (pilot / "manifest.json").exists()

    manifest = json.loads((gold / "manifest.json").read_text(encoding="utf-8"))
    manifest["documents"] = [d for d in manifest["documents"] if d["id"] == "en-01"]
    (gold / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    sheets = tmp_path / "chi-vi"
    sheets.mkdir()
    (sheets / "vi-01.csv").write_bytes((tmp_path / "phan-xu" / "vi-01.csv").read_bytes())
    batch = ["gold", "--sheets", str(sheets), "--text-dir", str(tmp_path / "text"), "--out", str(gold)]
    batch += ["--attack-version", "enterprise-attack-20.1", "--provenance", "synthetic-fixture"]
    assert labeling.main([*batch, "--split", "train"]) == 0
    merged = json.loads((gold / "manifest.json").read_text(encoding="utf-8"))["documents"]
    assert [(d["id"], d["split"]) for d in merged] == [("en-01", "test"), ("vi-01", "train")]


def test_ttp_only_gold_v2_is_not_scored_for_ioc(tmp_path: Path) -> None:
    base = tmp_path / "AnnoCTR" / "all"
    (base / "text").mkdir(parents=True)
    (base / "linking_mitre_only").mkdir()
    (base / "splits.tsv").write_text("doc_a\ttest\n", encoding="utf-8")
    text = "Payloads came from evil.example. The actor sent phishing emails (T1566.001).\n"
    (base / "text" / "doc_a.txt").write_text(text, encoding="utf-8")
    record = {"mention": "sent phishing emails", "entity_type": "TECHNIQUE"}
    record["label_link"] = "https://attack.mitre.org/techniques/T1566/001"
    (base / "linking_mitre_only" / "doc_a.json").write_text(json.dumps(record), encoding="utf-8")
    dataset = tmp_path / "gold"
    annoctr.convert(tmp_path, dataset, attack_version="annoctr-unpinned", today="2026-12-19")

    gold = load_gold(dataset)
    assert (gold.format, gold.synthetic, gold.ioc_annotated) == ("gold-v2", False, False)
    out = tmp_path / "ch4"
    assert chapter4.main(["--dataset", str(dataset), "--out", str(out), "--split", "test"], env={}) == 0
    c1 = csv_rows(out / "summary.csv")["C1"]
    assert c1[2] == "THẬT" and c1[4:8] == ["không chấm"] * 4
    assert c1[8:11] == ["1.000", "1.000", "1.000"] and c1[12] == "0.000"  # IOC bịa vẫn đo được
    assert csv_rows(out / "ioc_by_type.csv").keys() == {"cấu hình"}
    assert "không chấm" in (out / "report.md").read_text(encoding="utf-8")

    annotation_path = dataset / "annotations" / "annoctr-doc-a.gold.json"
    annotation = json.loads(annotation_path.read_text(encoding="utf-8"))
    annotation["iocs"] = [{"type": "domain", "value": "evil.example", "role": "attacker", "evidence": []}]
    annotation_path.write_text(json.dumps(annotation), encoding="utf-8")
    with pytest.raises(GoldError, match="invalid_annotation"):
        load_gold(dataset)
