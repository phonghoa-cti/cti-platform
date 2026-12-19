from __future__ import annotations

import csv
import json
from pathlib import Path

from test_gold_pilot import make_inputs

from extractor.eval import chapter4
from phonghoa_extractor.eval_engine import NO_CATALOG, MeteredProvider

ROOT = Path(__file__).parents[2]
SMOKE = ROOT / "extractor" / "dataset" / "synthetic-smoke"
OUTPUTS = [
    "f1_by_config.svg",
    "injection.csv",
    "injection.md",
    "ioc_by_type.csv",
    "ioc_by_type.md",
    "report.md",
    "results.json",
    "run_log.json",
    "summary.csv",
    "summary.md",
]


def rows(path: Path) -> dict[str, list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return {row[0]: row for row in csv.reader(stream)}


def test_one_command_without_llm_writes_every_table_chart_and_log(tmp_path: Path) -> None:
    out = tmp_path / "ch4"
    assert chapter4.main(["--dataset", str(SMOKE), "--out", str(out)], env={}) == 0
    assert sorted(p.name for p in out.iterdir()) == OUTPUTS
    summary = rows(out / "summary.csv")
    assert summary["C1"][1:3] == ["ok", "GIẢ LẬP"] and summary["C1"][6] == "0.778"
    assert all(summary[c][1].startswith("không khả dụng") for c in ("C2", "C3", "C4"))
    assert all(len(row) == len(chapter4.SUMMARY_HEADERS) for row in summary.values())
    log = json.loads((out / "run_log.json").read_text(encoding="utf-8"))
    assert log["llm"]["enabled"] is False and log["llm"]["temperature"] == 0
    assert log["seed"] == 20261126 and log["dataset"]["synthetic"] is True
    assert set(log["prompts"]) == {"extractor-v1-eval", "extractor-v1-eval-c4", "naive-v1"}
    assert log["dataset"]["path"] == "extractor/dataset/synthetic-smoke"
    assert "không khả dụng" in (out / "f1_by_config.svg").read_text(encoding="utf-8")
    # Sau vá B44 (trước vá: 7/10, 10/10, 9/10, 3/10).
    assert rows(out / "injection.csv")["TỔNG"][3:9] == ["9/10", "10/10", "5/10", "1/10", "1/10", "1/10"]


def test_one_command_with_llm_env_fills_c2_c3_and_marks_injection_real(tmp_path: Path, monkeypatch) -> None:
    def transport(url: str, body: bytes, timeout: float) -> bytes:
        content = json.dumps({"iocs": [], "techniques": [], "malware": [], "actors": []})
        usage = {"prompt_tokens": 5, "completion_tokens": 1}
        return json.dumps({"choices": [{"message": {"content": content}}], "usage": usage}).encode()

    monkeypatch.setattr(
        chapter4,
        "metered_provider_from_env",
        lambda env: MeteredProvider("http://127.0.0.1:9/v1", "m", 5, transport),
    )
    out = tmp_path / "ch4"
    assert chapter4.main(["--dataset", str(SMOKE), "--out", str(out)], env={}) == 0
    summary = rows(out / "summary.csv")
    assert summary["C2"][1] == "ok" and summary["C2"][6] == "0.000" and summary["C2"][15] == "5.000"
    assert summary["C3"][6] == summary["C1"][6]  # model rỗng → C3 chỉ còn regex
    assert summary["C4"][1] == NO_CATALOG
    assert rows(out / "injection.csv")["TỔNG"][-1] == "THẬT"
    assert json.loads((out / "run_log.json").read_text(encoding="utf-8"))["llm"]["model"] == "m"


def test_gold_pilot_dataset_runs_with_pinned_catalog(tmp_path: Path) -> None:
    dataset, snapshot, pin = make_inputs(tmp_path / "inputs", annotations=1)
    out = tmp_path / "ch4"
    argv = [
        "--dataset",
        str(dataset),
        "--out",
        str(out),
        "--attack-snapshot",
        str(snapshot),
        "--attack-pin",
        str(pin),
    ]
    assert chapter4.main(argv, env={}) == 0
    c1 = rows(out / "summary.csv")["C1"]
    assert c1[2] == "GIẢ LẬP" and c1[6] == "1.000"  # IOC đúng hết
    assert c1[9] == "0.000"  # TTP: regex không thấy mã viết sẵn → recall 0
    log = json.loads((out / "run_log.json").read_text(encoding="utf-8"))
    assert log["attack_catalog"]["kind"] == "synthetic" and log["dataset"]["path"].startswith("<ngoài repo>")


def test_refuses_non_empty_output_or_output_inside_dataset(tmp_path: Path) -> None:
    out = tmp_path / "ch4"
    out.mkdir()
    (out / "cu.txt").write_text("x", encoding="utf-8")
    assert chapter4.main(["--dataset", str(SMOKE), "--out", str(out)], env={}) == 2
    assert chapter4.main(["--dataset", str(SMOKE), "--out", str(out), "--overwrite"], env={}) == 0
    assert chapter4.main(["--dataset", str(SMOKE), "--out", str(SMOKE / "kq")], env={}) == 2


def test_rejects_half_catalog_and_unknown_config(tmp_path: Path) -> None:
    base = ["--dataset", str(SMOKE)]
    assert chapter4.main([*base, "--out", str(tmp_path / "a"), "--attack-pin", "x.json"], env={}) == 2
    assert chapter4.main([*base, "--out", str(tmp_path / "b"), "--configs", "C1,C9"], env={}) == 2


def test_sus_responses_are_added_to_report(tmp_path: Path) -> None:
    responses = tmp_path / "sus.csv"
    responses.write_text(
        "respondent,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10\nr01,4,2,4,2,4,2,4,2,4,2\n", encoding="utf-8"
    )
    out = tmp_path / "ch4"
    argv = ["--dataset", str(SMOKE), "--out", str(out), "--configs", "C1", "--sus-responses", str(responses)]
    assert chapter4.main(argv, env={}) == 0
    assert rows(out / "sus.csv")["r01"][1] == "75.000"
    assert "TRUNG BÌNH (n=1" in (out / "report.md").read_text(encoding="utf-8")
