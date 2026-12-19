"""B50: tra cứu W02 đọc ảnh chụp F07 (offline, dữ liệu GIẢ LẬP); fail-closed cả nguồn lẫn xác thực."""

from __future__ import annotations

import json
import os
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from phonghoa_core import normalize
from portal_api.app import create_app
from portal_api.auth import AccessJwtVerifier
from portal_api.export import JsonSnapshotPort, select_iocs
from portal_api.ioc_lookup import ALL_TLPS, IT_TLPS, LookupUnavailable
from portal_api.settings import Settings, SettingsError
from portal_api.snapshot_lookup import SnapshotLookupPort
from portal_api.tests import test_w02_ioc_api as w02_test_api
from portal_api.tests.test_w02_ioc_api import LocalJwksClient, UnavailableJwksClient, _auth, _settings

SNAPSHOT = Path(__file__).parent / "fixtures" / "f06-dashboard-snapshot.json"
GENERATED_AT = datetime(2026, 12, 19, tzinfo=UTC)
MAX_AGE = timedelta(hours=24)


@pytest.fixture(scope="session")
def rsa_keys():
    return w02_test_api.rsa_keys.__wrapped__()


def _port(path: Path = SNAPSHOT, now: datetime = GENERATED_AT) -> SnapshotLookupPort:
    return SnapshotLookupPort(path, max_age=MAX_AGE, clock=lambda: now)


def _client(tmp_path, rsa_keys, *, port=None, jwks_client=None, settings=None):
    private_key, jwk = rsa_keys
    settings = settings or _settings(tmp_path)
    verifier = AccessJwtVerifier(settings, jwks_client=jwks_client or LocalJwksClient(jwk))
    app = create_app(settings, object(), verifier=verifier, lookup_port=port)
    return TestClient(app, raise_server_exceptions=False), private_key


def _ioc(client, private_key, value: str, subject: str = "analyst-sub"):
    return client.get("/api/ioc", params={"value": value}, headers=_auth(private_key, subject))


def _fresh_snapshot(path: Path, generated_at: datetime) -> Path:
    stamp = generated_at.isoformat().replace("+00:00", "Z")
    row = {
        "value": "45.137.21.9",
        "tlp": "TLP:GREEN",
        "sources": [
            {"id": "a", "name": "Synthetic Alpha", "reliability": 0.9}
            | {"first_seen": stamp, "last_seen": stamp, "tlp": "TLP:GREEN"}
        ],
    }
    path.write_text(json.dumps({"generated_at": stamp, "iocs": [row]}), encoding="utf-8")
    return path


def test_lookup_maps_sources_related_tlp_and_scores_like_f07(tmp_path, rsa_keys) -> None:
    client, key = _client(tmp_path, rsa_keys, port=_port())

    analyst = _ioc(client, key, "45.137.21.9").json()
    it = _ioc(client, key, "45.137.21.9", "it-sub").json()

    assert analyst["state"] == "found" and analyst["tlp"] == "TLP:AMBER"  # quan hệ AMBER nâng mức đầu ra
    assert [s["name"] for s in analyst["sources"]] == ["Synthetic Alpha", "Synthetic Beta"]
    assert analyst["related"] == {
        "techniques": ["T1071.001"],
        "malware": ["SyntheticLoader"],
        "actors": ["Synthetic Group Amber"],
    }
    exported = select_iocs(JsonSnapshotPort(SNAPSHOT).snapshot().records, min_score=20)
    f07_score = next(item.score for item in exported if item.ioc.value == "45.137.21.9")
    assert it["score"]["value"] == analyst["score"]["value"] == f07_score


def test_it_never_receives_amber_or_red_facts(tmp_path, rsa_keys) -> None:
    port = _port()
    shared = port.lookup(normalize("45.137.21.9"), IT_TLPS)
    assert shared is not None and {item.tlp for item in shared.related} <= IT_TLPS
    assert port.lookup(normalize("amber-only.example"), IT_TLPS) is None
    assert port.lookup(normalize("45.137.21.77"), IT_TLPS) is None
    assert port.lookup(normalize("amber-only.example"), ALL_TLPS) is not None

    client, key = _client(tmp_path, rsa_keys, port=port)
    it = _ioc(client, key, "45.137.21.9", "it-sub").json()
    assert it["tlp"] == "TLP:GREEN" and it["related"]["actors"] == []
    for hidden in ("amber-only.example", "45.137.21.77"):
        body = _ioc(client, key, hidden, "it-sub").json()
        assert body["state"] == "not_found" and body["sources"] == [], hidden
        assert _ioc(client, key, hidden).json()["state"] == "found", hidden


@pytest.mark.parametrize(
    ("content", "now"),
    [
        (None, GENERATED_AT),  # tệp không tồn tại
        ("{not json", GENERATED_AT),
        ('{"generated_at": "2026-12-19T00:00:00Z"}', GENERATED_AT),  # thiếu iocs
        ('{"generated_at": "2026-12-19T00:00:00", "iocs": []}', GENERATED_AT),  # thiếu múi giờ
        (SNAPSHOT.read_text(encoding="utf-8"), GENERATED_AT + MAX_AGE + timedelta(seconds=1)),  # quá cũ
        (SNAPSHOT.read_text(encoding="utf-8"), GENERATED_AT - timedelta(hours=1)),  # ở tương lai
    ],
)
def test_missing_corrupt_stale_or_future_snapshot_is_unavailable(tmp_path, rsa_keys, content, now) -> None:
    path = tmp_path / "f07-snapshot.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    port = _port(path, now)

    with pytest.raises(LookupUnavailable):
        port.lookup(normalize("45.137.21.9"), ALL_TLPS)
    with pytest.raises(LookupUnavailable):
        port.check()
    client, key = _client(tmp_path, rsa_keys, port=port)
    response = _ioc(client, key, "45.137.21.9")
    assert response.status_code == 503 and response.json()["error"]["code"] == "lookup_unavailable"


def test_broken_row_of_queried_ioc_is_unavailable_not_not_found() -> None:
    port = _port()
    for broken in ("broken-row.example", "bad-related.example"):
        with pytest.raises(LookupUnavailable):
            port.lookup(normalize(broken), ALL_TLPS)
    assert port.lookup(normalize("never-seen.example"), ALL_TLPS) is None
    assert port.check() == (GENERATED_AT, 10)


def test_snapshot_is_reread_when_scheduler_replaces_file(tmp_path) -> None:
    path = _fresh_snapshot(tmp_path / "f07-snapshot.json", GENERATED_AT)
    port = _port(path)
    assert port.lookup(normalize("45.137.21.9"), ALL_TLPS) is not None

    path.write_text(json.dumps({"generated_at": "2026-12-19T00:00:00Z", "iocs": []}), encoding="utf-8")
    os.utime(path, ns=(1, 1))

    assert port.lookup(normalize("45.137.21.9"), ALL_TLPS) is None


def test_settings_read_w02_snapshot_and_reject_bad_max_age(tmp_path) -> None:
    env = {**w02_base_env(tmp_path), "W02_IOC_SNAPSHOT_PATH": str(tmp_path / "f07.json")}
    settings = Settings.from_env(env)
    assert settings.ioc_snapshot_path == tmp_path / "f07.json"
    assert settings.ioc_snapshot_max_age_hours == 24
    assert Settings.from_env(w02_base_env(tmp_path)).ioc_snapshot_path is None
    blank = Settings.from_env({**env, "W02_IOC_SNAPSHOT_PATH": "", "W02_IOC_SNAPSHOT_MAX_AGE_HOURS": ""})
    assert (
        blank.ioc_snapshot_path is None and blank.ioc_snapshot_max_age_hours == 24
    )  # dòng trống của .env.example

    for bad in ("0", "721", "-1", "1.5", "abc"):
        with pytest.raises(SettingsError):
            Settings.from_env({**env, "W02_IOC_SNAPSHOT_MAX_AGE_HOURS": bad})


@pytest.mark.parametrize(
    "missing", ["CF_ACCESS_ISSUER", "CF_ACCESS_AUD", "CF_ACCESS_JWKS_URL", "W05_ROLES_JSON"]
)
def test_snapshot_without_auth_config_refuses_to_build_settings(tmp_path, missing) -> None:
    env = {**w02_base_env(tmp_path), "W02_IOC_SNAPSHOT_PATH": str(SNAPSHOT)}
    del env[missing]
    with pytest.raises(SettingsError):
        Settings.from_env(env)


def test_create_app_builds_snapshot_port_from_settings(tmp_path, rsa_keys) -> None:
    path = _fresh_snapshot(tmp_path / "f07-snapshot.json", datetime.now(UTC).replace(microsecond=0))
    settings = replace(_settings(tmp_path), ioc_snapshot_path=path)
    client, key = _client(tmp_path, rsa_keys, settings=settings)

    assert _ioc(client, key, "45.137.21.9").json()["state"] == "found"
    with pytest.raises(ValueError, match="configured twice"):
        _client(tmp_path, rsa_keys, settings=settings, port=_port())


def test_auth_stays_fail_closed_with_real_snapshot(tmp_path, rsa_keys) -> None:
    path = _fresh_snapshot(tmp_path / "f07-snapshot.json", datetime.now(UTC).replace(microsecond=0))
    settings = replace(_settings(tmp_path), ioc_snapshot_path=path)
    client, key = _client(tmp_path, rsa_keys, settings=settings)
    other_key = w02_test_api.rsa_keys.__wrapped__()[0]

    responses = {
        "no_token": client.get("/api/ioc", params={"value": "45.137.21.9"}),
        "bad_signature": _ioc(client, other_key, "45.137.21.9"),
        "unknown_subject": _ioc(client, key, "45.137.21.9", "stranger-sub"),
    }
    down, _ = _client(tmp_path, rsa_keys, settings=settings, jwks_client=UnavailableJwksClient())
    responses["jwks_down"] = _ioc(down, key, "45.137.21.9")

    assert {name: r.status_code for name, r in responses.items()} == {
        "no_token": 401,
        "bad_signature": 401,
        "unknown_subject": 403,
        "jwks_down": 503,
    }
    assert all("Synthetic Alpha" not in r.text for r in responses.values())


def w02_base_env(tmp_path: Path) -> dict[str, str]:
    return {
        "W05_DB_PATH": str(tmp_path / "drafts.sqlite"),
        "CF_ACCESS_ISSUER": w02_test_api.ISSUER,
        "CF_ACCESS_AUD": w02_test_api.AUDIENCE,
        "CF_ACCESS_JWKS_URL": w02_test_api.JWKS_URL,
        "PORTAL_ORIGIN": w02_test_api.PORTAL_ORIGIN,
        "W05_ROLES_JSON": json.dumps({"it-sub": ["it"]}),
    }


def test_lookup_reports_its_data_source_header_only_on_success(tmp_path, rsa_keys) -> None:
    path = _fresh_snapshot(tmp_path / "f07-snapshot.json", datetime.now(UTC).replace(microsecond=0))
    snapshot_client, key = _client(
        tmp_path, rsa_keys, settings=replace(_settings(tmp_path), ioc_snapshot_path=path)
    )
    fixture_client, _ = _client(tmp_path, rsa_keys, port=w02_test_api.FixtureLookupPort())
    no_port_client, _ = _client(tmp_path, rsa_keys)

    assert _ioc(snapshot_client, key, "45.137.21.9").headers["x-phonghoa-data-source"] == "snapshot"
    assert _ioc(fixture_client, key, "unknown.example").headers["x-phonghoa-data-source"] == "fixture"
    unauthenticated = snapshot_client.get("/api/ioc", params={"value": "45.137.21.9"})
    assert unauthenticated.status_code == 401 and "x-phonghoa-data-source" not in unauthenticated.headers
    assert "x-phonghoa-data-source" not in _ioc(no_port_client, key, "45.137.21.9").headers
