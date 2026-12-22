import json
import os
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from stix2validator import ValidationOptions, validate_instance

from connectors.scheduler import run as scheduler
from connectors.scheduler.jobs import JOBS, Job, Parsed
from phonghoa_core import normalize
from phonghoa_core.dedup import Sighting

NOW = datetime(2026, 12, 19, 8, tzinfo=UTC)


class FakeSource:
    """Job giả: đếm số lần gọi, có thể ném lỗi hoặc trả 304."""

    def __init__(self, name: str, ips: list[str], fail: bool = False) -> None:
        self.name, self.ips, self.fail = name, ips, fail
        self.fetches: list[dict] = []

    def fetch(self, validators, _out_dir):
        self.fetches.append(dict(validators))
        if self.fail:
            raise RuntimeError("nguồn lỗi")
        if validators.get("ETag") == '"same"':
            return None, validators
        return json.dumps(self.ips).encode(), {"ETag": '"same"'}

    def parse(self, raw, _synthetic):
        seen = NOW - timedelta(days=1)
        sightings = tuple(
            Sighting(normalize(ip), self.name, 0.8, seen, seen, f"https://{self.name}.example/")
            for ip in json.loads(raw)
        )
        return Parsed(len(sightings), sightings)

    def job(self) -> Job:
        return Job(self.fetch, self.parse, merges=True)


def config(*names: str, minutes: int = 30, terms: bool = True) -> tuple:
    return tuple(scheduler.SourceConfig(n, minutes * 60, terms, None) for n in names)


def run_live(tmp_path: Path, fakes: list[FakeSource], now: datetime = NOW, **kwargs):
    jobs = {f.name: f.job() for f in fakes}
    sources = kwargs.pop("sources", None) or config(*jobs)
    return scheduler.run_once(sources, tmp_path, live=True, now=now, jobs=jobs, **kwargs)


def state(tmp_path: Path) -> dict:
    return json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))["sources"]


def merged(tmp_path: Path) -> dict:
    return json.loads((tmp_path / "bundles" / "merged-iocs.json").read_text(encoding="utf-8"))


def test_first_run_saves_state_and_validators(tmp_path):
    feed = FakeSource("a", ["45.137.21.9"])
    assert run_live(tmp_path, [feed]) == {"a": "ok"}
    entry = state(tmp_path)["a"]
    assert entry["last_run"] == entry["last_success"] == "2026-12-19T08:00:00+00:00"
    assert entry["next_run"] == "2026-12-19T08:30:00+00:00"
    assert entry["validators"] == {"ETag": '"same"'}
    assert entry["records"] == 1 and entry["failures"] == 0


def test_source_not_due_is_skipped(tmp_path):
    feed = FakeSource("a", ["45.137.21.9"])
    run_live(tmp_path, [feed])
    assert run_live(tmp_path, [feed], NOW + timedelta(minutes=29)) == {"a": "not_due"}
    assert len(feed.fetches) == 1
    assert run_live(tmp_path, [feed], NOW + timedelta(minutes=30)) == {"a": "not_modified"}


def test_not_modified_reuses_cache_and_sends_validators(tmp_path):
    feed = FakeSource("a", ["45.137.21.9"])
    run_live(tmp_path, [feed])
    run_live(tmp_path, [feed], NOW + timedelta(hours=1))
    assert feed.fetches[-1] == {"ETag": '"same"'}
    assert state(tmp_path)["a"]["status"] == "not_modified"
    assert len([o for o in merged(tmp_path)["objects"] if o["type"] == "indicator"]) == 1


def test_lock_prevents_overlapping_run(tmp_path):
    feed = FakeSource("a", ["45.137.21.9"])
    (tmp_path / "scheduler.lock").write_text("123")
    assert run_live(tmp_path, [feed]) is None
    assert feed.fetches == []
    assert (tmp_path / "scheduler.lock").exists()


def test_stale_lock_is_taken_over_and_released(tmp_path):
    feed = FakeSource("a", ["45.137.21.9"])
    lock = tmp_path / "scheduler.lock"
    lock.write_text("123")
    old = time.time() - scheduler.LOCK_TTL - 10
    os.utime(lock, (old, old))
    assert run_live(tmp_path, [feed]) == {"a": "ok"}
    assert not lock.exists()


def test_lock_released_after_error(tmp_path, monkeypatch):
    def disk_full(*_):
        raise OSError("đĩa đầy")

    monkeypatch.setattr(scheduler, "_write_merged", disk_full)
    with pytest.raises(OSError):
        run_live(tmp_path, [FakeSource("a", ["45.137.21.9"])])
    assert not (tmp_path / "scheduler.lock").exists()


def test_backoff_doubles_and_success_resets(tmp_path):
    feed = FakeSource("a", ["45.137.21.9"], fail=True)
    assert run_live(tmp_path, [feed]) == {"a": "error"}
    entry = state(tmp_path)["a"]
    assert (entry["failures"], entry["error"]) == (1, "RuntimeError")
    assert entry["next_run"] == "2026-12-19T08:05:00+00:00"
    assert run_live(tmp_path, [feed], NOW + timedelta(minutes=4)) == {"a": "not_due"}
    run_live(tmp_path, [feed], NOW + timedelta(minutes=5))
    assert state(tmp_path)["a"]["next_run"] == "2026-12-19T08:15:00+00:00"
    feed.fail = False
    assert run_live(tmp_path, [feed], NOW + timedelta(minutes=15)) == {"a": "ok"}
    assert state(tmp_path)["a"]["failures"] == 0 and "error" not in state(tmp_path)["a"]


@pytest.mark.parametrize(
    ("failures", "seconds"), [(1, 300), (2, 600), (5, 4800), (9, 76800), (10, 86400), (60, 86400)]
)
def test_backoff_seconds(failures, seconds):
    assert scheduler.backoff_seconds(failures) == seconds


def test_error_drops_validators_and_keeps_old_cache(tmp_path):
    feed = FakeSource("a", ["45.137.21.9"])
    run_live(tmp_path, [feed])
    feed.fail = True
    run_live(tmp_path, [feed], NOW + timedelta(hours=1))
    assert "validators" not in state(tmp_path)["a"]
    assert (tmp_path / "cache" / "a.raw").read_bytes() == b'["45.137.21.9"]'


def test_one_failing_source_does_not_block_others(tmp_path):
    results = run_live(tmp_path, [FakeSource("a", [], fail=True), FakeSource("b", ["45.137.21.9"])])
    assert results == {"a": "error", "b": "ok"}


def test_three_sources_merge_into_one_indicator(tmp_path):
    fakes = [FakeSource(n, ["45.137.21.9", "91.215.85.17"]) for n in ("a", "b", "c")]
    run_live(tmp_path, fakes)
    indicators = [o for o in merged(tmp_path)["objects"] if o["type"] == "indicator"]
    assert len(indicators) == 2
    assert all([r["source_name"] for r in o["external_references"]] == ["a", "b", "c"] for o in indicators)


def test_allowlisted_ioc_is_not_exported(tmp_path):
    run_live(tmp_path, [FakeSource("a", ["8.8.8.8", "45.137.21.9"])])
    assert [o["name"] for o in merged(tmp_path)["objects"] if o["type"] == "indicator"] == ["45.137.21.9"]


def test_live_skips_unconfirmed_terms(tmp_path):
    feed = FakeSource("a", ["45.137.21.9"])
    assert run_live(tmp_path, [feed], sources=config("a", terms=False)) == {"a": "skipped_terms"}
    assert feed.fetches == []


def test_fixture_and_live_state_never_mix(tmp_path):
    run_live(tmp_path, [FakeSource("a", ["45.137.21.9"])])
    with pytest.raises(ValueError):
        scheduler.run_once(config("a"), tmp_path, live=False, now=NOW, jobs={"a": FakeSource("a", []).job()})


def test_config_validation(tmp_path):
    path = tmp_path / "sources.toml"
    path.write_text("[sources.feodo]\ninterval_minutes = 4\n", encoding="utf-8")
    with pytest.raises(ValueError):
        scheduler.load_config(path)
    path.write_text("[sources.khong_co]\ninterval_minutes = 60\n", encoding="utf-8")
    with pytest.raises(ValueError):
        scheduler.load_config(path)


def test_repo_config_has_at_least_five_sources_with_jobs():
    sources = scheduler.load_config()
    assert len(sources) >= 5
    assert all(s.fixture is None or s.fixture.exists() for s in sources)


def test_cli_fixture_mode_is_offline_and_idempotent(tmp_path, monkeypatch, capsys):
    for name, job in JOBS.items():
        monkeypatch.setitem(
            JOBS, name, Job(lambda *_: pytest.fail("không được gọi mạng"), job.parse, job.merges)
        )
    assert scheduler.main(["--state-dir", str(tmp_path)]) == 0
    results = json.loads(capsys.readouterr().out)
    assert results == {
        "feodo": "ok",
        "certfr": "ok",
        "ipsum": "ok",
        "threatfox": "skipped_live_only",
        "urlhaus": "skipped_live_only",
        "mst": "ok",
        "vsec": "ok",
        "cve_feed": "skipped_live_only",
    }
    first = merged(tmp_path)
    indicators = {o["name"]: o for o in first["objects"] if o["type"] == "indicator"}
    assert len(indicators) == 6
    shared = indicators["45.137.21.9"]["external_references"]
    assert [r["source_name"] for r in shared] == ["CERT-FR (ANSSI)", "abuse.ch Feodo Tracker"]
    assert validate_instance(first, ValidationOptions(version="2.1", enforce_refs=True)).is_valid
    assert (tmp_path / "bundles" / "mst.json").exists() and (tmp_path / "bundles" / "vsec.json").exists()
    (tmp_path / "state.json").unlink()
    assert scheduler.main(["--state-dir", str(tmp_path)]) == 0
    assert merged(tmp_path) == first  # chạy lại: số object không tăng, nội dung y hệt


def test_cve_job_wires_existing_importer(tmp_path, monkeypatch):
    from portal_api.feeds import import_cves

    def fake_import(path, days, fetch, now):
        assert days == 7 and isinstance(fetch, import_cves.Fetcher)
        path.write_text(json.dumps({"candidates": [{}, {}]}), encoding="utf-8")

    monkeypatch.setattr(import_cves, "import_snapshot", fake_import)
    raw, validators = JOBS["cve_feed"].fetch({}, tmp_path)
    assert JOBS["cve_feed"].parse(raw, False).records == 2
    assert (tmp_path / "cve-feed.json").exists() and validators == {}


def test_loop_sleep_is_clamped(tmp_path):
    assert scheduler._sleep_seconds(tmp_path, NOW) == 3600  # chưa có lịch nào
    run_live(tmp_path, [FakeSource("a", ["45.137.21.9"])])
    assert scheduler._sleep_seconds(tmp_path, NOW) == 1800
    assert scheduler._sleep_seconds(tmp_path, NOW - timedelta(days=1)) == 3600
