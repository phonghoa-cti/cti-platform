"""Test F06 dashboard (offline, dữ liệu giả lập): đếm IOC, lọc TLP theo vai, khối CVE, trạng thái lỗi."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from portal_api.app import create_app
from portal_api.assets import AssetSnapshot, SnapshotAsset
from portal_api.auth import AccessJwtVerifier
from portal_api.cves import CveReadService, FixtureCveReadPort
from portal_api.dashboard import DashboardSnapshotPort, summarize_cves, summarize_iocs, tactic_of
from portal_api.schemas import DashboardResponse
from portal_api.technologies import TechnologyStore
from portal_api.tests import test_w02_ioc_api as w02_test_api
from portal_api.tests.test_w02_ioc_api import LocalJwksClient, _auth, _settings

FIXTURES = Path(__file__).parent / "fixtures"
SNAPSHOT = FIXTURES / "f06-dashboard-snapshot.json"
WEB_FIXTURE = Path(__file__).parents[2] / "portal" / "web" / "data" / "fixtures" / "f06-dashboard.json"
HIDDEN_FROM_IT = (
    "AmberRAT",
    "Synthetic Group Amber",
    "Secret Amber Feed",
    "Amber Partner Feed",
    "Red Incident Feed",
    "T1059.001",
    "amber-only",
)


@pytest.fixture(scope="session")
def rsa_keys():
    return w02_test_api.rsa_keys.__wrapped__()


class _Assets:
    """Kho tài sản giả: doanh nghiệp sở hữu congty.example."""

    def snapshot(self) -> AssetSnapshot:
        return AssetSnapshot((SnapshotAsset(1, "domain", "congty.example"),))


class _BrokenCves:
    def list_candidates(self):
        raise RuntimeError("synthetic CVE outage")


def _technologies(tmp_path) -> TechnologyStore:
    store = TechnologyStore(tmp_path / "technologies.sqlite", timeout=0.01)
    store.initialize()
    store.create("Fortinet", "FortiOS", "7.2", "", "seed-sub")
    return store


def _client(tmp_path, rsa_keys, monkeypatch, *, snapshot: Path | None = SNAPSHOT, cve_port=None):
    monkeypatch.delenv("F07_EXPORT_SNAPSHOT_PATH", raising=False)
    monkeypatch.delenv("F07_EXPORT_MIN_SCORE", raising=False)
    if snapshot is not None:
        monkeypatch.setenv("F07_EXPORT_SNAPSHOT_PATH", str(snapshot))
    _, jwk = rsa_keys
    settings = _settings(tmp_path)
    app = create_app(
        settings,
        object(),
        verifier=AccessJwtVerifier(settings, jwks_client=LocalJwksClient(jwk)),
        asset_store=_Assets(),
        cve_port=cve_port,
        technology_store=_technologies(tmp_path) if cve_port is not None else None,
    )
    return TestClient(app, raise_server_exceptions=False)


def _get(client, rsa_keys, subject="it-sub", path="/api/dashboard"):
    private_key, _ = rsa_keys
    return client.get(path, headers=_auth(private_key, subject))


def _counts(items) -> dict[str, int]:
    return {item.get("name", item.get("type")): item["count"] for item in items}


def test_it_counts_only_shareable_iocs_by_type_source_and_time(tmp_path, rsa_keys, monkeypatch):
    response = _get(_client(tmp_path, rsa_keys, monkeypatch), rsa_keys)

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["vary"] == "Cf-Access-Jwt-Assertion"
    iocs = response.json()["iocs"]
    assert iocs["generated_at"].startswith("2026-12-19T00:00:00")
    assert (iocs["total"], iocs["new_24h"], iocs["window_days"]) == (6, 1, 30)
    assert _counts(iocs["by_type"]) == {"ip": 1, "domain": 3, "url": 1, "hash": 1, "email": 0}
    assert iocs["by_source"] == [
        {"name": "Synthetic Alpha", "count": 4},
        {"name": "Synthetic Beta", "count": 2},
        {"name": "Synthetic Gamma", "count": 2},
    ]
    assert 0 <= iocs["high"] <= iocs["total"]
    timeline = {day["date"]: day for day in iocs["timeline"]}
    assert len(timeline) == 30 and iocs["timeline"][-1]["date"] == "2026-12-19"
    assert iocs["timeline"][0]["date"] == "2026-11-20"
    # Ngày theo giờ Việt Nam: hash thấy lúc 12:00Z ngày 18 = 19:00 ngày 18 giờ VN.
    assert (timeline["2026-12-10"]["ip"], timeline["2026-12-18"]["hash"]) == (1, 1)
    assert (
        sum(sum(day[key] for key in ("ip", "domain", "url", "hash", "email")) for day in iocs["timeline"])
        == 5
    )


def test_malware_actors_and_attack_heatmap_use_visible_relations_in_window(tmp_path, rsa_keys, monkeypatch):
    iocs = _get(_client(tmp_path, rsa_keys, monkeypatch), rsa_keys).json()["iocs"]

    assert iocs["malware"] == [
        {"name": "SyntheticLoader", "count": 2},
        {"name": "SyntheticStealer", "count": 1},
    ]  # OldMalware ngoài 30 ngày; mã độc gắn IOC allowlist/tài sản không được đếm
    assert iocs["actors"] == [{"name": "Synthetic Group Green", "count": 1}]
    assert iocs["techniques"] == [
        {"technique": "T1071.001", "tactic": "command-and-control", "count": 2},
        {"technique": "T1204.002", "tactic": "execution", "count": 1},
        {"technique": "T1566.002", "tactic": "initial-access", "count": 1},
        {"technique": "T9999", "tactic": "other", "count": 1},
    ]


@pytest.mark.parametrize("subject", ["it-sub", "leader-sub"])
def test_it_and_leader_never_see_amber_or_red_records_sources_or_relations(
    tmp_path, rsa_keys, monkeypatch, subject
):
    response = _get(_client(tmp_path, rsa_keys, monkeypatch), rsa_keys, subject)

    assert response.status_code == 200
    for hidden in HIDDEN_FROM_IT:
        assert hidden not in response.text


def test_analyst_sees_every_tlp(tmp_path, rsa_keys, monkeypatch):
    client = _client(tmp_path, rsa_keys, monkeypatch)
    _get(client, rsa_keys, "it-sub")  # bộ nhớ đệm theo mức TLP không được lẫn giữa các vai
    iocs = _get(client, rsa_keys, "analyst-sub").json()["iocs"]

    assert (iocs["total"], iocs["new_24h"]) == (8, 3)  # amber-only thấy đúng mốc -24h, vẫn tính
    assert _counts(iocs["by_type"])["ip"] == 2
    assert {"Secret Amber Feed", "Amber Partner Feed", "Red Incident Feed"} <= set(_counts(iocs["by_source"]))
    assert {"name": "AmberRAT", "count": 1} in iocs["malware"]
    assert {"name": "Synthetic Group Amber", "count": 1} in iocs["actors"]
    assert {"technique": "T1059.001", "tactic": "execution", "count": 1} in iocs["techniques"]
    assert _get(client, rsa_keys, "it-sub").json()["iocs"]["total"] == 6


def test_missing_token_is_401_and_admin_is_allowed(tmp_path, rsa_keys, monkeypatch):
    client = _client(tmp_path, rsa_keys, monkeypatch)

    assert client.get("/api/dashboard").status_code == 401
    assert _get(client, rsa_keys, "admin-sub").status_code == 200


def test_role_outside_dashboard_roles_is_forbidden(tmp_path, rsa_keys, monkeypatch):
    monkeypatch.setenv("F07_EXPORT_SNAPSHOT_PATH", str(SNAPSHOT))
    private_key, jwk = rsa_keys
    settings = replace(_settings(tmp_path), roles_by_subject={"viewer-sub": frozenset({"viewer"})})
    app = create_app(
        settings, object(), verifier=AccessJwtVerifier(settings, jwks_client=LocalJwksClient(jwk))
    )
    response = TestClient(app).get("/api/dashboard", headers=_auth(private_key, "viewer-sub"))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_query_parameters_are_rejected(tmp_path, rsa_keys, monkeypatch):
    response = _get(_client(tmp_path, rsa_keys, monkeypatch), rsa_keys, path="/api/dashboard?tlp=all")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_dashboard_query"


def test_missing_or_broken_snapshot_only_nulls_the_ioc_block(tmp_path, rsa_keys, monkeypatch):
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")

    for snapshot in (None, broken, tmp_path / "missing.json"):
        response = _get(_client(tmp_path, rsa_keys, monkeypatch, snapshot=snapshot), rsa_keys)
        assert response.status_code == 200
        assert response.json() == {"iocs": None, "cves": None}


def test_cve_block_reads_w03_summary_and_fails_independently(tmp_path, rsa_keys, monkeypatch):
    port = FixtureCveReadPort(FIXTURES / "w03-cves-synthetic.json")
    body = _get(_client(tmp_path / "ok", rsa_keys, monkeypatch, cve_port=port), rsa_keys, "leader-sub").json()

    assert body["iocs"]["total"] == 6
    assert body["cves"]["matched"] == 2
    assert [item["cve_id"] for item in body["cves"]["top"]] == ["CVE-2026-1001", "CVE-2026-1002"]
    assert body["cves"]["kev"] == sum(item["kev"] for item in body["cves"]["top"])

    failed = _get(_client(tmp_path / "bad", rsa_keys, monkeypatch, cve_port=_BrokenCves()), rsa_keys).json()
    assert failed["cves"] is None and failed["iocs"]["total"] == 6


def test_new_snapshot_is_recounted(tmp_path, rsa_keys, monkeypatch):
    path = tmp_path / "snapshot.json"
    data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    path.write_text(json.dumps(data), encoding="utf-8")
    client = _client(tmp_path, rsa_keys, monkeypatch, snapshot=path)
    assert _get(client, rsa_keys).json()["iocs"]["total"] == 6

    data["generated_at"] = "2026-12-19T01:00:00Z"
    data["iocs"] = data["iocs"][:1]
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")

    assert _get(client, rsa_keys).json()["iocs"]["total"] == 1


def test_snapshot_port_keeps_relations_and_skips_broken_rows():
    records = DashboardSnapshotPort(SNAPSHOT).snapshot().records
    values = {record.ioc.value for record in records}

    assert "broken-row.example" not in values and "bad-related.example" not in values
    first = next(record for record in records if record.ioc.value == "45.137.21.9")
    assert {(item.kind, item.value) for item in first.related} >= {("malware", "SyntheticLoader")}


def test_empty_snapshot_gives_zero_counts_and_full_timeline():
    snapshot = DashboardSnapshotPort(SNAPSHOT).snapshot()
    empty = summarize_iocs(type(snapshot)(snapshot.generated_at, ()), frozenset({"it"}))

    assert empty.total == 0 and empty.malware == [] and empty.techniques == []
    assert len(empty.timeline) == 30 and all(day.ip == 0 for day in empty.timeline)


@pytest.mark.parametrize(
    ("technique", "tactic"),
    [("T1566", "initial-access"), ("T1486", "impact"), ("T1059.003", "execution"), ("Phishing", "other")],
)
def test_attack_tactic_mapping(technique, tactic):
    assert tactic_of(technique) == tactic


def test_portal_sample_fixture_matches_api_contract():
    """Fixture của trang mẫu portal phải đúng hợp đồng API (giữ hai phía đồng bộ)."""
    wrapper = json.loads(WEB_FIXTURE.read_text(encoding="utf-8"))
    assert "GIẢ LẬP" in wrapper["note"]
    DashboardResponse.model_validate_json(json.dumps(wrapper["response"]))


def test_portal_taxii_guide_uses_real_collection_id():
    from portal_api.export_api import COLLECTION_ID

    source = (WEB_FIXTURE.parents[1] / "export.ts").read_text(encoding="utf-8")
    assert f'TAXII_COLLECTION_ID = "{COLLECTION_ID}"' in source


def test_dashboard_carries_what_is_needed_to_explain_zero_figures(tmp_path, rsa_keys, monkeypatch):
    port = FixtureCveReadPort(FIXTURES / "w03-cves-synthetic.json")
    body = _get(_client(tmp_path, rsa_keys, monkeypatch, cve_port=port), rsa_keys).json()

    assert (body["iocs"]["high"] > 0) == (body["iocs"]["max_score"] >= 70)
    assert 0 < body["iocs"]["max_score"] <= 100
    assert body["cves"]["has_technologies"] is True

    empty = TechnologyStore(tmp_path / "none.sqlite")
    empty.initialize()
    cves = summarize_cves(CveReadService(port, empty))
    assert (cves.matched, cves.has_technologies) == (0, False)
