"""B42: service token Cloudflare Access cho firewall/SIEM, và biến môi trường F03/F07 trong Settings.

Dạng claim của service token theo tài liệu Cloudflare "Application token" (sub rỗng, common_name = Client ID,
type = app). Token người dùng phải được kiểm y như trước.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from phonghoa_extractor import store
from portal_api.app import create_app
from portal_api.auth import SERVICE_ROLE, AccessJwtVerifier, AuthenticationError
from portal_api.export_api import COLLECTION_ID, TAXII_MEDIA
from portal_api.settings import Settings, SettingsError
from portal_api.tests.test_w05_api import (
    AUDIENCE,
    ISSUER,
    JWKS_URL,
    PORTAL_ORIGIN,
    LocalJwksClient,
    assert_error,
    auth_headers,
    make_settings,
    rsa_keys,  # noqa: F401 - fixture dùng chung
    sign_token,
    sign_with_wrong_rsa_key,
)

CLIENT_ID = "e367826f93b8d71185e03fe518aff3b4.access"
F07_FIXTURE = Path(__file__).with_name("fixtures") / "f07-export-snapshot.json"


def service_token(private_key, *, client_id: str = CLIENT_ID, **kwargs) -> str:
    extra = {"type": "app", "common_name": client_id, **kwargs.pop("extra", {})}
    return sign_token(private_key, subject="", extra=extra, **kwargs)


@pytest.fixture
def verifier(tmp_path: Path, rsa_keys):  # noqa: F811
    private_key, jwk = rsa_keys
    settings = replace(make_settings(tmp_path / "db.sqlite"), service_client_ids=frozenset({CLIENT_ID}))
    return AccessJwtVerifier(settings, jwks_client=LocalJwksClient(jwk)), private_key


def test_allowlisted_service_token_gets_only_the_service_role(verifier) -> None:
    check, key = verifier

    principal = check.verify(service_token(key))

    assert principal.subject == f"service:{CLIENT_ID}"
    assert principal.roles == frozenset({SERVICE_ROLE})


@pytest.mark.parametrize(
    "factory",
    [
        lambda key: service_token(key, client_id="unknown.access"),
        lambda key: service_token(key, extra={"type": "org"}),
        lambda key: service_token(key, extra={"common_name": None}),
        lambda key: sign_token(key, subject="", extra={"type": "app"}),
        lambda key: sign_token(key, subject="   ", extra={"type": "app", "common_name": CLIENT_ID}),
        lambda key: service_token(key, audience="other-application"),
        lambda key: service_token(key, expires=timedelta(seconds=-5)),
        lambda key: service_token(key, omit={"sub"}),
        lambda key: sign_with_wrong_rsa_key(subject="", extra={"type": "app", "common_name": CLIENT_ID}),
    ],
)
def test_service_token_outside_allowlist_or_badly_signed_is_rejected(verifier, factory) -> None:
    check, key = verifier
    with pytest.raises(AuthenticationError):
        check.verify(factory(key))


def test_service_token_is_rejected_when_allowlist_is_empty(tmp_path: Path, rsa_keys) -> None:  # noqa: F811
    private_key, jwk = rsa_keys
    check = AccessJwtVerifier(make_settings(tmp_path / "db.sqlite"), jwks_client=LocalJwksClient(jwk))
    with pytest.raises(AuthenticationError):
        check.verify(service_token(private_key))


def test_user_tokens_are_checked_exactly_as_before(verifier) -> None:
    check, key = verifier

    assert check.verify(sign_token(key, subject="it-sub")).roles == frozenset({"it"})
    assert check.verify(sign_token(key, subject="nobody")).roles == frozenset()
    # Token người dùng kèm common_name của máy vẫn là người dùng: vai theo sub, không thành service.
    user = check.verify(
        sign_token(key, subject="analyst-sub", extra={"common_name": CLIENT_ID, "type": "app"})
    )
    assert (user.subject, user.roles) == ("analyst-sub", frozenset({"analyst"}))
    for bad in (sign_token(key, subject=""), sign_token(key, omit={"sub"}), sign_with_wrong_rsa_key()):
        with pytest.raises(AuthenticationError):
            check.verify(bad)


def test_service_token_reaches_export_routes_but_never_user_routes(
    tmp_path: Path,
    rsa_keys,  # noqa: F811
    monkeypatch,
) -> None:
    private_key, jwk = rsa_keys
    monkeypatch.setenv("F07_EXPORT_SNAPSHOT_PATH", str(F07_FIXTURE))
    # Cấu hình sai cố ý: gán vai admin cho đúng chuỗi Client ID; service token vẫn không được vai đó.
    settings = replace(
        make_settings(tmp_path / "db.sqlite", {CLIENT_ID: frozenset({"admin"}), "it-sub": frozenset({"it"})}),
        service_client_ids=frozenset({CLIENT_ID}),
    )
    verifier = AccessJwtVerifier(settings, jwks_client=LocalJwksClient(jwk))
    client = TestClient(create_app(settings, store, verifier=verifier), raise_server_exceptions=False)
    headers = {**auth_headers(service_token(private_key)), "Origin": PORTAL_ORIGIN}

    for method, path in (
        ("get", "/api/ioc?value=evil.example"),
        ("get", "/api/drafts"),
        ("get", "/api/audit"),
    ):
        assert_error(client.request(method.upper(), path, headers=headers), 403, "forbidden")
    response = client.post("/api/assets", headers=headers, json={"type": "domain", "value": "corp.example"})
    assert_error(response, 403, "forbidden")

    blocklist = client.get("/api/export/blocklist.txt?type=domain&min_score=20", headers=headers)
    assert blocklist.status_code == 200 and "evil.example" in blocklist.text.splitlines()
    taxii = client.get(
        f"/taxii2/phonghoa/collections/{COLLECTION_ID}/objects/?limit=1",
        headers={**headers, "Accept": TAXII_MEDIA},
    )
    assert taxii.status_code == 200 and len(taxii.json()["objects"]) == 1


def base_env(tmp_path: Path) -> dict[str, str]:
    return {
        "W05_DB_PATH": str(tmp_path / "drafts.sqlite"),
        "CF_ACCESS_ISSUER": ISSUER,
        "CF_ACCESS_AUD": AUDIENCE,
        "CF_ACCESS_JWKS_URL": JWKS_URL,
        "PORTAL_ORIGIN": PORTAL_ORIGIN,
        "W05_ROLES_JSON": json.dumps({"it-sub": ["it"]}),
    }


def test_settings_defaults_keep_f03_off_and_f07_without_snapshot(tmp_path: Path) -> None:
    settings = Settings.from_env(base_env(tmp_path))

    assert settings.service_client_ids == frozenset()
    assert settings.export_snapshot_path is None and settings.export_min_score == 60
    assert settings.enrich_live is False and settings.enrich_db_path is None
    assert settings.enrich_env() == {"PHONGHOA_ENRICH_LIVE": "0"}


def test_settings_read_f03_f07_and_service_ids_and_hide_api_keys(tmp_path: Path) -> None:
    env = {
        **base_env(tmp_path),
        "CF_ACCESS_SERVICE_CLIENT_IDS": f" {CLIENT_ID} , siem.access ,",
        "F07_EXPORT_SNAPSHOT_PATH": str(tmp_path / "f07.json"),
        "F07_EXPORT_MIN_SCORE": "20",
        "PHONGHOA_ENRICH_LIVE": "1",
        "PHONGHOA_ENRICH_DB": str(tmp_path / "enrich.sqlite"),
        "VIRUSTOTAL_API_KEY": "synthetic-vt-key",
        "ABUSEIPDB_API_KEY": "  ",
    }

    settings = Settings.from_env(env)

    assert settings.service_client_ids == frozenset({CLIENT_ID, "siem.access"})
    assert settings.export_snapshot_path == tmp_path / "f07.json"
    assert settings.export_min_score == 20
    assert settings.enrich_db_path == tmp_path / "enrich.sqlite"
    assert settings.enrich_env() == {"PHONGHOA_ENRICH_LIVE": "1", "VIRUSTOTAL_API_KEY": "synthetic-vt-key"}
    assert "synthetic-vt-key" not in repr(settings)


@pytest.mark.parametrize(
    "changes",
    [
        {"F07_EXPORT_MIN_SCORE": "19"},
        {"F07_EXPORT_MIN_SCORE": "101"},
        {"F07_EXPORT_MIN_SCORE": "sixty"},
        {"F07_EXPORT_MIN_SCORE": "٦٠"},
        {"PHONGHOA_ENRICH_LIVE": "yes"},
        {"CF_ACCESS_SERVICE_CLIENT_IDS": "one.access two.access"},
    ],
)
def test_settings_reject_unsafe_f03_f07_values(tmp_path: Path, changes: dict[str, str]) -> None:
    with pytest.raises(SettingsError):
        Settings.from_env({**base_env(tmp_path), **changes})
