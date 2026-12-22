"""B55: ThreatFox/URLhaus qua scheduler (ngoại tuyến, fixture GIẢ LẬP): khóa, quan hệ, hạn, allowlist."""

import json
import logging
from datetime import timedelta
from pathlib import Path

import pytest
from stix2validator import ValidationOptions, validate_instance

from connectors.scheduler import run as scheduler
from connectors.scheduler.jobs import JOBS, Job
from connectors.scheduler.tests.test_opencti import FakeOpenCti, step
from connectors.scheduler.tests.test_scheduler import NOW, FakeSource, config, merged
from phonghoa_core import normalize
from portal_api.dashboard import DashboardSnapshotPort
from portal_api.export import JsonSnapshotPort, select_iocs
from portal_api.snapshot_lookup import SnapshotLookupPort

ROOT = Path(__file__).resolve().parents[2]
NAMES = ("threatfox", "urlhaus")


def fixture_jobs() -> dict[str, Job]:
    """Chạy "live" trên fixture để Indicator không mang nhãn synthetic."""
    jobs = {}
    for name in NAMES:
        path = ROOT / name / "tests" / "fixtures" / f"{name}_synthetic.json"
        jobs[name] = Job(lambda _v, _d, path=path: (path.read_bytes(), {}), JOBS[name].parse, merges=True)
    return jobs


@pytest.mark.parametrize("value", [None, "", "  "])
def test_missing_key_skips_abusech_with_log_and_runs_other_sources(tmp_path, monkeypatch, caplog, value):
    monkeypatch.delenv("ABUSECH_AUTH_KEY", raising=False)
    if value is not None:
        monkeypatch.setenv("ABUSECH_AUTH_KEY", value)
    jobs = {
        name: Job(lambda *_: pytest.fail("không được gọi mạng"), JOBS[name].parse, True, JOBS[name].key_env)
        for name in NAMES
    }
    jobs["other"] = FakeSource("other", ["45.137.21.9"]).job()
    with caplog.at_level(logging.WARNING):
        results = scheduler.run_once(config(*jobs), tmp_path, live=True, now=NOW, jobs=jobs)
    assert results == {"threatfox": "skipped_no_key", "urlhaus": "skipped_no_key", "other": "ok"}
    assert caplog.text.count("chưa đặt ABUSECH_AUTH_KEY") == 2


def test_urlhaus_stays_off_live_until_owner_confirms_terms():
    terms = {source.name: source.terms_confirmed for source in scheduler.load_config()}
    assert (terms["threatfox"], terms["urlhaus"]) == (True, False)


def test_relations_and_valid_until_reach_bundle_and_snapshot(tmp_path):
    jobs, snapshot = fixture_jobs(), tmp_path / "f07.json"
    fake = FakeOpenCti()
    results = scheduler.run_once(
        config(*jobs), tmp_path / "state", live=True, now=NOW, jobs=jobs, after=step(fake, snapshot)
    )
    assert results["opencti_publish"] == "published" and results["opencti_sync"] == "ok"
    bundle = merged(tmp_path / "state")
    assert validate_instance(bundle, ValidationOptions(version="2.1", enforce_refs=True)).is_valid

    by_id = {item["id"]: item for item in bundle["objects"]}
    pairs = {
        (by_id[item["source_ref"]]["name"], by_id[item["target_ref"]]["name"])
        for item in bundle["objects"]
        if item["type"] == "relationship" and item["relationship_type"] == "indicates"
    }
    shared = "http://dl.synthetic.example/payload.bin"
    assert {
        ("c2.synthetic.example", "SyntheticBot"),
        (shared, "SyntheticLoader"),
        (shared, "Agent Tesla"),
    } <= pairs

    indicators = {item["name"]: item for item in bundle["objects"] if item["type"] == "indicator"}
    assert indicators["c2.synthetic.example"]["valid_until"] == "2027-06-19T08:00:00.000Z"  # +180 ngày
    assert (
        indicators["http://iot.synthetic.invalid/bin.sh"]["valid_until"] == "2027-03-21T09:00:00.000Z"
    )  # +90
    assert indicators[shared]["valid_until"] == "2027-06-18T10:00:00.000Z"  # hai nguồn: lấy hạn muộn nhất
    values = {row["value"] for row in json.loads(snapshot.read_text(encoding="utf-8"))["iocs"]}
    assert {"c2.synthetic.example", shared} <= values


def test_sources_without_published_expiry_have_no_valid_until(tmp_path):
    jobs = {"a": FakeSource("a", ["45.137.21.9"]).job()}
    scheduler.run_once(config("a"), tmp_path, live=True, now=NOW, jobs=jobs)
    assert all("valid_until" not in item for item in merged(tmp_path)["objects"])


def test_research_scanner_ip_is_not_in_merged_bundle(tmp_path):
    jobs = {"a": FakeSource("a", ["162.142.125.10", "85.217.140.1", "45.137.21.9"]).job()}
    scheduler.run_once(config("a"), tmp_path, live=True, now=NOW, jobs=jobs)
    names = [item["name"] for item in merged(tmp_path)["objects"] if item["type"] == "indicator"]
    assert names == ["45.137.21.9"]


def test_compromised_sites_stay_searchable_but_are_never_exported(tmp_path):
    base = {
        "confidence_level": 75,
        "first_seen": "2026-12-19 07:00:00 UTC",
        "malware_printable": "SyntheticBot",
    }
    rows = [
        {"ioc": "shop.victim.example", "ioc_type": "domain", "is_compromised": True},
        {"ioc": "https://shop.victim.example/wp/x.js", "ioc_type": "url", "is_compromised": False},
        {"ioc": "www.shop.victim.example", "ioc_type": "domain", "is_compromised": False},
        {"ioc": "victim.example", "ioc_type": "domain", "is_compromised": False},
        {"ioc": "notshop.synthetic.example", "ioc_type": "domain", "is_compromised": False},
        {"ioc": "c2.synthetic.example", "ioc_type": "domain", "is_compromised": False},
    ]
    raw = json.dumps({"query_status": "ok", "data": [{**base, **row} for row in rows]}).encode()
    jobs = {"threatfox": Job(lambda _v, _d: (raw, {}), JOBS["threatfox"].parse, merges=True)}
    snapshot = tmp_path / "f07.json"
    scheduler.run_once(
        config(*jobs), tmp_path / "state", live=True, now=NOW, jobs=jobs, after=step(FakeOpenCti(), snapshot)
    )
    objects = merged(tmp_path / "state")["objects"]
    labels = {i["name"]: i.get("labels") for i in objects if i["type"] == "indicator"}
    relations = [i for i in objects if i["type"] == "relationship"]
    assert len(relations) == len(rows) and not any("labels" in i for i in relations)
    assert labels == {row["ioc"]: ["compromised"] if row["is_compromised"] else None for row in rows}

    exported = select_iocs(JsonSnapshotPort(snapshot).snapshot().records, min_score=20)
    assert [item.ioc.value for item in exported] == ["c2.synthetic.example", "notshop.synthetic.example"]
    lookup = SnapshotLookupPort(snapshot, max_age=timedelta(hours=1), clock=lambda: NOW)
    assert all(lookup.lookup(normalize(row["ioc"]), frozenset({"TLP:CLEAR"})) for row in rows)
    assert len(DashboardSnapshotPort(snapshot).snapshot().records) == len(rows)
