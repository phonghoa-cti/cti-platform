from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from test_gold_pilot import make_inputs

from phonghoa_extractor.attack_catalog import load_catalog
from phonghoa_extractor.eval_gold import GoldError, load_gold
from phonghoa_extractor.gold_pilot import parse_pin

ROOT = Path(__file__).parents[2]
SMOKE = ROOT / "extractor" / "dataset" / "synthetic-smoke"


def catalog_for(snapshot: Path, pin: Path):
    return load_catalog(snapshot, parse_pin(pin)[0])


def test_labels_v0_synthetic_smoke_is_marked_synthetic() -> None:
    dataset = load_gold(SMOKE)
    assert dataset.format == "labels-v0"
    assert dataset.synthetic is True
    assert [d.id for d in dataset.documents] == ["en-02", "en-04", "en-06", "vn-01", "vn-03", "vn-05"]
    assert len(dataset.sha256) == 64


def test_labels_v0_real_flag_and_bad_type(tmp_path: Path) -> None:
    dataset = tmp_path / "ds"
    shutil.copytree(SMOKE, dataset)
    for meta in (dataset / "raw").glob("*.meta.json"):
        value = json.loads(meta.read_text(encoding="utf-8"))
        meta.write_text(json.dumps({**value, "synthetic": False}), encoding="utf-8")
    assert load_gold(dataset).synthetic is False
    label = dataset / "labels" / "vn-01.json"
    label.write_text(
        json.dumps({"id": "vn-01", "iocs": [{"type": "url", "value": "xau.example", "role": "attacker"}]})
    )
    with pytest.raises(GoldError):
        load_gold(dataset)


def test_gold_pilot_single_annotation_is_gold(tmp_path: Path) -> None:
    dataset, snapshot, pin = make_inputs(tmp_path, annotations=1)
    gold = load_gold(dataset, catalog=catalog_for(snapshot, pin))
    assert gold.format == "gold-pilot-v1" and gold.synthetic is True
    assert len(gold.documents) == 5 and gold.skipped == ()
    first = gold.documents[0]
    assert first.iocs == ({"type": "domain", "value": "evil0.example", "role": "attacker"},)
    assert first.ttps == ("T1000",) and "\r" not in first.text


def test_gold_pilot_two_annotators_need_adjudication_unless_adjudicated(tmp_path: Path) -> None:
    dataset, snapshot, pin = make_inputs(tmp_path, annotations=2)
    catalog = catalog_for(snapshot, pin)
    gold = load_gold(dataset, catalog=catalog)
    assert gold.documents == ()
    assert {item["reason"] for item in gold.skipped} == {"NEEDS_ADJUDICATION"}
    source = json.loads((dataset / "annotations" / "doc-0.ann-0.json").read_text(encoding="utf-8"))
    source.update(annotator_id="adjudicated", ttps=[])
    (dataset / "annotations" / "doc-0.adjudicated.json").write_text(json.dumps(source), encoding="utf-8")
    gold = load_gold(dataset, catalog=catalog)
    assert [d.id for d in gold.documents] == ["doc-0"] and gold.documents[0].ttps == ()


def test_gold_pilot_requires_catalog_and_valid_raw(tmp_path: Path) -> None:
    dataset, snapshot, pin = make_inputs(tmp_path, annotations=1)
    with pytest.raises(GoldError, match="attack-snapshot"):
        load_gold(dataset)
    (dataset / "raw" / "doc-1.txt").write_text("đã bị sửa", encoding="utf-8")
    with pytest.raises(GoldError, match="invalid_raw"):
        load_gold(dataset, catalog=catalog_for(snapshot, pin))


def test_gold_pilot_accepts_dev_test_split_and_filters(tmp_path: Path) -> None:
    dataset, snapshot, pin = make_inputs(tmp_path, annotations=1)
    record = dataset / "records" / "doc-2.meta.json"
    value = json.loads(record.read_text(encoding="utf-8"))
    record.write_text(json.dumps({**value, "split": "test"}), encoding="utf-8")
    catalog = catalog_for(snapshot, pin)
    assert [d.id for d in load_gold(dataset, catalog=catalog, split="test").documents] == ["doc-2"]
    assert len(load_gold(dataset, catalog=catalog, split="pilot").documents) == 4
    record.write_text(json.dumps({**value, "split": "train"}), encoding="utf-8")
    with pytest.raises(GoldError, match="invalid_record"):
        load_gold(dataset, catalog=catalog)
