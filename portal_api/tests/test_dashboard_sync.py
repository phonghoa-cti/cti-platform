"""B45: sync OpenCTI -> ảnh chụp ghi `related`, dashboard F06 có đủ ba khối (offline, GraphQL giả lập)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from connectors.scheduler.opencti_sync import QUERY, build_snapshot, write_snapshot
from portal_api.tests import test_w02_ioc_api as w02_test_api
from portal_api.tests.test_dashboard_api import _client, _get

FIXTURE = Path(__file__).parent / "fixtures" / "f06-opencti-indicators.json"
NOW = datetime(2026, 12, 19, tzinfo=UTC)


@pytest.fixture(scope="session")
def rsa_keys():
    return w02_test_api.rsa_keys.__wrapped__()


def _sync(tmp_path: Path) -> tuple[Path, dict, dict]:
    page = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def query(gql: str, variables: dict) -> dict:
        assert gql == QUERY and variables["after"] is None
        return {"indicators": page["indicators"]}

    snapshot, stats = build_snapshot(query, reliability_by_source={}, now=NOW)
    path = tmp_path / "snapshot.json"
    write_snapshot(path, snapshot)
    return path, {row["value"]: row for row in snapshot["iocs"]}, stats


def test_sync_writes_related_with_strictest_tlp_of_each_chain(tmp_path):
    _, rows, stats = _sync(tmp_path)

    assert stats == {"ok": 3, "rows": 2}
    assert rows["45.137.21.9"]["related"] == [
        {"kind": "actor", "value": "Synthetic Group Amber", "tlp": "TLP:AMBER"},
        {"kind": "malware", "value": "SyntheticLoader", "tlp": "TLP:CLEAR"},  # gộp: giữ TLP thoáng nhất
        {"kind": "malware", "value": "SyntheticStealer", "tlp": "TLP:GREEN"},
        {"kind": "technique", "value": "T1059.001", "tlp": "TLP:AMBER"},  # qua quan hệ AMBER
        {"kind": "technique", "value": "T1071.001", "tlp": "TLP:GREEN"},  # uses của mã độc GREEN
        {"kind": "technique", "value": "T1566.001", "tlp": "TLP:CLEAR"},
    ]  # kỹ thuật thiếu x_mitre_id bị bỏ
    assert rows["evil.example"]["related"] == [
        {"kind": "actor", "value": "Synthetic Group Green", "tlp": "TLP:GREEN"},
        {"kind": "malware", "value": "AmberRAT", "tlp": "TLP:RED"},  # không có marking TLP
    ]


@pytest.mark.parametrize("relations", [None, {"edges": [{"unexpected": 1}]}])
def test_missing_or_broken_relations_keep_the_ioc_without_related(relations):
    page = json.loads(FIXTURE.read_text(encoding="utf-8"))
    node = page["indicators"]["edges"][0]["node"]
    node["stixCoreRelationships"] = relations
    snapshot, _ = build_snapshot(
        lambda gql, variables: {
            "indicators": {"pageInfo": page["indicators"]["pageInfo"], "edges": [{"node": node}]}
        },
        reliability_by_source={},
        now=NOW,
    )

    assert snapshot["iocs"][0]["value"] == "45.137.21.9" and "related" not in snapshot["iocs"][0]


def test_dashboard_from_synced_snapshot_fills_malware_actor_and_attack_blocks(
    tmp_path, rsa_keys, monkeypatch
):
    path, _, _ = _sync(tmp_path)
    client = _client(tmp_path, rsa_keys, monkeypatch, snapshot=path)

    analyst = _get(client, rsa_keys, subject="analyst-sub").json()["iocs"]
    it = _get(client, rsa_keys, subject="it-sub").json()["iocs"]

    assert analyst["malware"] == [
        {"name": "AmberRAT", "count": 1},
        {"name": "SyntheticLoader", "count": 1},
        {"name": "SyntheticStealer", "count": 1},
    ]
    assert analyst["actors"] == [
        {"name": "Synthetic Group Amber", "count": 1},
        {"name": "Synthetic Group Green", "count": 1},
    ]
    assert {item["technique"]: item["tactic"] for item in analyst["techniques"]} == {
        "T1059.001": "execution",
        "T1071.001": "command-and-control",
        "T1566.001": "initial-access",
    }
    assert it["malware"] == [
        {"name": "SyntheticLoader", "count": 1},
        {"name": "SyntheticStealer", "count": 1},
    ]
    assert it["actors"] == [{"name": "Synthetic Group Green", "count": 1}]
    assert [item["technique"] for item in it["techniques"]] == ["T1071.001", "T1566.001"]
