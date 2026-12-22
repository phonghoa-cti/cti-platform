"""Test F07 (offline, dữ liệu giả lập): bộ lọc chung, blocklist, Suricata, Sigma, TAXII 2.1."""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from stix2validator import ValidationOptions, validate_instance

from phonghoa_core import normalize
from portal_api.app import create_app
from portal_api.assets import AssetSnapshot, SnapshotAsset
from portal_api.audit_log import AuditLog
from portal_api.auth import AccessJwtVerifier
from portal_api.export import (
    SURICATA_SID_BASE,
    SURICATA_SID_LAST,
    ExportItem,
    JsonSnapshotPort,
    render_csv,
    render_sigma,
    render_suricata,
    render_txt,
    select_iocs,
    stix_indicator,
)
from portal_api.export_api import COLLECTION_ID, TAXII_MEDIA
from portal_api.tests import test_w02_ioc_api as w02_test_api
from portal_api.tests.test_w02_ioc_api import LocalJwksClient, _auth, _settings

FIXTURE = Path(__file__).parent / "fixtures" / "f07-export-snapshot.json"
NOW = datetime(2026, 12, 19, tzinfo=UTC)
HASH256 = "0123456789abcdef" * 4
HASH_MD5 = "0123456789abcdef" * 2
DEFAULT_EXPORT = {
    "45.137.21.9",
    "evil.example",
    "http://evil.example/dl;jsessionid=1",
    "https://cdn.evil.example/payload.bin",
    HASH256,
}
OBJECTS = "/taxii2/phonghoa/collections/" + COLLECTION_ID + "/objects/"


@pytest.fixture(scope="session")
def rsa_keys():
    return w02_test_api.rsa_keys.__wrapped__()


class _Assets:
    """Kho tài sản giả: doanh nghiệp sở hữu congty.example."""

    def snapshot(self) -> AssetSnapshot:
        return AssetSnapshot((SnapshotAsset(1, "domain", "congty.example"),))


ASSETS = _Assets().snapshot()


class _BrokenAssets:
    def snapshot(self):
        raise RuntimeError("synthetic asset store outage")


def _records():
    return JsonSnapshotPort(FIXTURE).snapshot().records


def _values(items) -> set[str]:
    return {item.ioc.value for item in items}


def _item(raw: str, *, sources=("Synthetic Alpha",), tlp="TLP:GREEN") -> ExportItem:
    return ExportItem(normalize(raw), 80, tlp, sources, NOW, NOW)


def _client(
    tmp_path,
    rsa_keys,
    monkeypatch,
    *,
    snapshot: Path | None = FIXTURE,
    min_score: str | None = None,
    assets: object | None = None,
):
    monkeypatch.delenv("F07_EXPORT_SNAPSHOT_PATH", raising=False)
    monkeypatch.delenv("F07_EXPORT_MIN_SCORE", raising=False)
    if snapshot is not None:
        monkeypatch.setenv("F07_EXPORT_SNAPSHOT_PATH", str(snapshot))
    if min_score is not None:
        monkeypatch.setenv("F07_EXPORT_MIN_SCORE", min_score)
    _, jwk = rsa_keys
    settings = _settings(tmp_path)
    audit_log = AuditLog(tmp_path / "audit.sqlite", timeout=0.01, clock=lambda: NOW)
    audit_log.initialize()
    app = create_app(
        settings,
        object(),
        verifier=AccessJwtVerifier(settings, jwks_client=LocalJwksClient(jwk)),
        asset_store=assets or _Assets(),
        audit_log=audit_log,
    )
    return TestClient(app, raise_server_exceptions=False), audit_log


def _get(client, private_key, path, subject="it-sub", **headers):
    return client.get(path, headers={**_auth(private_key, subject), **headers})


# --- Bộ lọc chung -------------------------------------------------------------------------


def test_snapshot_port_skips_broken_rows_and_private_ips():
    snapshot = JsonSnapshotPort(FIXTURE).snapshot()

    assert snapshot.generated_at == NOW
    assert len(snapshot.records) == 13
    values = {record.ioc.value for record in snapshot.records}
    assert "broken.example" not in values and "10.0.0.5" not in values
    assert all(record.as_of == NOW for record in snapshot.records)


def test_snapshot_port_rejects_file_without_ioc_list(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"generated_at": "2026-12-19T00:00:00Z"}', encoding="utf-8")
    with pytest.raises(ValueError):
        JsonSnapshotPort(bad).snapshot()


def test_default_filter_keeps_clear_green_above_threshold():
    items = select_iocs(_records(), min_score=60, assets=ASSETS)

    assert _values(items) == DEFAULT_EXPORT
    assert all(item.score >= 60 for item in items)
    assert {item.tlp for item in items} == {"TLP:CLEAR", "TLP:GREEN"}


def test_amber_and_red_are_never_exported_even_at_floor():
    values = _values(select_iocs(_records(), min_score=20))

    assert "amber.example" not in values
    assert "red.example" not in values


def test_amber_sources_do_not_raise_the_exported_score():
    items = {item.ioc.value: item for item in select_iocs(_records(), min_score=20)}

    mixed = items["mixed.example"]
    assert mixed.sources == ("Synthetic Alpha",)
    assert mixed.score == 47  # 1 nguồn GREEN; 2 nguồn AMBER không được tính
    assert "mixed.example" not in _values(select_iocs(_records(), min_score=60))


def test_allowlist_is_always_applied():
    values = _values(select_iocs(_records(), min_score=20))

    assert "mail.google.com" not in values
    assert "8.8.8.8" not in values


def test_research_scanner_ip_is_never_exported(tmp_path):
    text = FIXTURE.read_text(encoding="utf-8")
    assert '"45.137.21.9"' in text
    for scanner in ("162.142.125.10", "85.217.140.1"):  # Censys, modat
        path = tmp_path / f"{scanner}.json"
        path.write_text(text.replace('"45.137.21.9"', f'"{scanner}"'), encoding="utf-8")
        values = _values(select_iocs(JsonSnapshotPort(path).snapshot().records, min_score=20))
        assert "evil.example" in values and scanner not in values


def test_company_assets_are_never_exported():
    assert "portal.congty.example" in _values(select_iocs(_records(), min_score=60))
    assert "portal.congty.example" not in _values(select_iocs(_records(), min_score=60, assets=ASSETS))


def test_threshold_is_configurable_within_bounds():
    low = _values(select_iocs(_records(), min_score=40, assets=ASSETS))
    assert low == DEFAULT_EXPORT | {HASH_MD5, "mixed.example"}
    floor = _values(select_iocs(_records(), min_score=20, assets=ASSETS))
    assert floor == low | {"low.example"}
    for bad in (19, 101, True):
        with pytest.raises(ValueError):
            select_iocs(_records(), min_score=bad)


def test_snapshot_port_reloads_only_when_file_changes(tmp_path):
    path = tmp_path / "snapshot.json"
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    path.write_text(json.dumps(data), encoding="utf-8")
    port = JsonSnapshotPort(path)
    first = port.snapshot()
    assert port.snapshot() is first

    data["generated_at"] = "2026-12-20T00:00:00Z"
    data["iocs"] = data["iocs"][:1]
    path.write_text(json.dumps(data), encoding="utf-8")
    second = port.snapshot()
    assert second.generated_at == datetime(2026, 12, 20, tzinfo=UTC)
    assert len(second.records) == 1


# --- Định dạng ----------------------------------------------------------------------------


def test_txt_is_one_raw_value_per_line():
    text = render_txt([_item("evil[.]example"), _item("45.137.21.9")])

    assert text == "evil.example\n45.137.21.9\n"
    assert render_txt([]) == ""


def test_csv_has_header_and_blocks_formula_injection():
    rows = render_csv([_item(HASH_MD5, sources=("=cmd|' /C calc'!A0", "Synthetic Beta"))]).splitlines()

    assert rows[0] == "type,value,score,tlp,first_seen,last_seen,sources"
    assert rows[1].startswith(f"md5,{HASH_MD5},80,TLP:GREEN,2026-12-19T00:00:00.000Z,")
    assert rows[1].endswith(",'=cmd|' /C calc'!A0; Synthetic Beta")


RULE = re.compile(r"alert (ip|dns|http) \S+ any (->|<>) \S+ any \((.*)\)\Z")
OPTION = re.compile(r' ?([a-z][a-z._]*)(?::("[^"]*"|[^;"]*))?;')


def _parse_rule(line: str) -> list[tuple[str, str]]:
    """Kiểm cú pháp tối thiểu: header đúng dạng, mọi option kết thúc bằng ';', chuỗi trong ngoặc kép
    không chứa '"' hay ';' trần (đã chuyển hex)."""
    match = RULE.match(line)
    assert match, line
    body = match.group(3)
    options = OPTION.findall(body)
    assert "".join(m.group(0) for m in OPTION.finditer(body)) == body, line
    for _, value in options:
        if value.startswith('"'):
            assert ";" not in value and "\\" not in value
    return options


def test_suricata_rules_have_required_fields_and_private_sids():
    items = select_iocs(_records(), min_score=60, assets=ASSETS)
    lines = render_suricata(items).splitlines()

    assert len(lines) == 3  # ipv4 + domain + URL http; HTTPS và hash không có luật Suricata
    sids = []
    for line in lines:
        options = dict(_parse_rule(line))
        assert options["msg"].startswith('"PHONGHOA F07 ')
        assert "src=Synthetic Alpha" in options["msg"]
        assert options["rev"] == "1"
        sids.append(int(options["sid"]))
    assert len(set(sids)) == len(sids)
    assert all(SURICATA_SID_BASE <= sid <= SURICATA_SID_LAST for sid in sids)


def test_suricata_escapes_content_and_skips_https_and_hashes():
    items = [
        _item("http://evil.example/a;b|c", sources=('Feed"; drop', "Ok")),
        _item("https://cdn.evil.example/x"),
        _item(HASH256),
        _item("evil.example"),
    ]
    lines = render_suricata(items).splitlines()

    assert len(lines) == 2
    http = next(line for line in lines if line.startswith("alert http"))
    _parse_rule(http)
    assert 'http.uri; content:"/a|3B|b|7C|c"; startswith;' in http
    assert 'msg:"PHONGHOA F07 url http://evil.example/abc score=80 src=Feed drop,Ok"' in http
    dns = next(line for line in lines if line.startswith("alert dns"))
    assert 'dns.query; dotprefix; content:".evil.example"; nocase; endswith;' in dns


def _load_yaml_subset(text: str) -> dict:
    """Đọc đúng tập con YAML mà F07 sinh ra (khối thụt 2 dấu cách, giá trị là chuỗi JSON).

    Môi trường lock không có PyYAML; parser này chặt hơn YAML: dòng nào lệch dạng thì test hỏng.
    """
    root: dict = {}
    stack: list[tuple[int, dict | list]] = [(-1, root)]
    lines = text.splitlines()
    for index, line in enumerate(lines):
        assert "\t" not in line and line.strip(), line
        indent = len(line) - len(line.lstrip(" "))
        assert indent % 2 == 0, line
        body = line.strip()
        while stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if body.startswith("- "):
            assert isinstance(parent, list), line
            parent.append(json.loads(body[2:]))
            continue
        assert isinstance(parent, dict), line
        key, _, rest = body.partition(": ") if ": " in body else (body.rstrip(":"), "", "")
        assert re.fullmatch(r"[A-Za-z_][A-Za-z0-9_|.-]*", key), line
        if rest:
            parent[key] = json.loads(rest)
        else:
            following = lines[index + 1].strip() if index + 1 < len(lines) else ""
            child: dict | list = [] if following.startswith("- ") else {}
            parent[key] = child
            stack.append((indent, child))
    return root


def test_sigma_rules_are_valid_yaml_with_required_fields():
    items = select_iocs(_records(), min_score=60, assets=ASSETS)
    documents = render_sigma(items, today=date(2026, 12, 19)).split("---\n")

    rules = [_load_yaml_subset(document) for document in documents]
    assert [rule["logsource"]["category"] for rule in rules] == ["dns", "proxy", "process_creation"]
    for rule in rules:
        assert {"title", "id", "status", "logsource", "detection", "level", "date"} <= set(rule)
        uuid.UUID(rule["id"])
        assert rule["date"] == "2026-12-19"
        assert "condition" in rule["detection"]
    dns, proxy, hashes = rules
    assert dns["detection"]["exact"]["query"] == ["evil.example"]
    assert dns["detection"]["subdomain"]["query|endswith"] == [".evil.example"]
    assert proxy["detection"]["url_1"] == {"cs-host": "evil.example", "c-uri|contains": "/dl;jsessionid=1"}
    assert proxy["detection"]["condition"] == "1 of url_*"
    assert hashes["detection"]["selection"]["Hashes|contains"] == [f"SHA256={HASH256}"]


def test_sigma_skips_empty_categories_and_escapes_values():
    text = render_sigma([_item('http://evil.example/a"b\\c')], today=date(2026, 12, 19))

    assert "---" not in text
    rule = _load_yaml_subset(text)
    assert rule["detection"]["url_1"]["c-uri|contains"] == '/a"b\\c'
    assert render_sigma([], today=date(2026, 12, 19)) == ""


def test_stix_indicators_pass_stix2_validator():
    items = select_iocs(_records(), min_score=20, assets=ASSETS)
    items.append(_item("http://evil.example/it's\\here"))
    options = ValidationOptions(version="2.1")

    for item in items:
        result = validate_instance(stix_indicator(item), options)
        assert result.is_valid, [str(error) for error in result.errors]
    pattern = stix_indicator(items[-1])["pattern"]
    assert pattern == "[url:value = 'http://evil.example/it\\'s\\\\here']"


def test_stix_indicator_ids_are_stable_and_marked():
    first = stix_indicator(_item("evil.example", tlp="TLP:CLEAR"))
    again = stix_indicator(_item("EVIL.example."))

    assert first["id"] == again["id"]
    assert first["object_marking_refs"] == ["marking-definition--613f2e26-407d-48c7-9eca-b8e91df99dc9"]
    assert again["object_marking_refs"] == ["marking-definition--34098fce-860f-48ae-8e50-ebd3cc5e41da"]
    assert first["name"] == "evil[.]example"


# --- HTTP ---------------------------------------------------------------------------------


def test_export_requires_authentication_and_role(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    client, _ = _client(tmp_path, rsa_keys, monkeypatch)

    for path in ("/api/export/blocklist.txt?type=ipv4", "/api/export/sigma.yml", "/taxii2/", OBJECTS):
        denied = client.get(path)
        assert denied.status_code == 401
        assert denied.headers["cache-control"] == "no-store"
        assert _get(client, private_key, path, "leader-sub").status_code == 403
    response = _get(client, private_key, "/api/export/blocklist.txt?type=ipv4")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-generated-at"] == "2026-12-19T00:00:00.000Z"
    assert response.text == "45.137.21.9\n"


def test_export_query_is_strict(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    client, _ = _client(tmp_path, rsa_keys, monkeypatch)

    for query in (
        "",
        "?type=ipv6",
        "?type=ipv4&min_score=19",
        "?type=ipv4&min_score=abc",
        "?type=ipv4&type=domain",
        "?type=ipv4&tlp=TLP:RED",
    ):
        response = _get(client, private_key, "/api/export/blocklist.txt" + query)
        assert response.status_code == 422, query
        assert response.json()["error"]["code"] == "invalid_export_query"
    assert _get(client, private_key, "/api/export/suricata.rules?type=ipv4").status_code == 422


def test_export_fails_closed_without_or_with_broken_snapshot(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    client, _ = _client(tmp_path, rsa_keys, monkeypatch, snapshot=None)
    assert _get(client, private_key, "/api/export/blocklist.csv").status_code == 503
    assert _get(client, private_key, OBJECTS).status_code == 503

    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    client, _ = _client(tmp_path, rsa_keys, monkeypatch, snapshot=broken)
    response = _get(client, private_key, "/api/export/blocklist.csv")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "export_unavailable"


def test_api_serves_new_snapshot_and_fails_closed_on_asset_outage(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    path = tmp_path / "snapshot.json"
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    path.write_text(json.dumps(data), encoding="utf-8")
    client, _ = _client(tmp_path, rsa_keys, monkeypatch, snapshot=path)
    assert _get(client, private_key, "/api/export/blocklist.txt?type=ipv4").text == "45.137.21.9\n"

    data["generated_at"] = "2026-12-20T00:00:00Z"
    data["iocs"] = data["iocs"][1:]
    path.write_text(json.dumps(data), encoding="utf-8")
    refreshed = _get(client, private_key, "/api/export/blocklist.txt?type=ipv4")
    assert refreshed.text == ""
    assert refreshed.headers["x-generated-at"] == "2026-12-20T00:00:00.000Z"

    client, _ = _client(tmp_path, rsa_keys, monkeypatch, assets=_BrokenAssets())
    assert _get(client, private_key, "/api/export/blocklist.txt?type=ipv4").status_code == 503


def test_invalid_default_threshold_refuses_to_start(tmp_path, rsa_keys, monkeypatch):
    with pytest.raises(ValueError):
        _client(tmp_path, rsa_keys, monkeypatch, min_score="5")


def test_every_export_is_audited(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    client, audit_log = _client(tmp_path, rsa_keys, monkeypatch)

    assert _get(client, private_key, "/api/export/blocklist.txt?type=domain&min_score=20").status_code == 200
    assert _get(client, private_key, OBJECTS).status_code == 200
    assert _get(client, private_key, "/api/export/blocklist.txt?type=bogus").status_code == 422

    rows = audit_log.list_entries()
    assert [(row["actor"], row["action"], row["result"]) for row in rows] == [
        ("it-sub", "export.taxii", "success"),
        ("it-sub", "export.blocklist.txt", "success"),
    ]
    assert rows[1]["detail"] == {"type": "domain", "min_score": 20, "count": 3}
    assert audit_log.verify_chain().ok is True


def test_taxii_discovery_api_root_and_collections(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    client, _ = _client(tmp_path, rsa_keys, monkeypatch)
    accept = {"Accept": TAXII_MEDIA}

    discovery = _get(client, private_key, "/taxii2/", **accept)
    assert discovery.headers["content-type"] == TAXII_MEDIA
    body = discovery.json()
    assert body["default"].endswith("/taxii2/phonghoa/") and body["api_roots"] == [body["default"]]
    api_root = _get(client, private_key, "/taxii2/phonghoa/", **accept).json()
    assert api_root["versions"] == [TAXII_MEDIA] and api_root["max_content_length"] > 0
    collections = _get(client, private_key, "/taxii2/phonghoa/collections/", **accept).json()["collections"]
    assert collections == [_get(client, private_key, OBJECTS.removesuffix("objects/"), **accept).json()]
    collection = collections[0]
    assert collection["id"] == COLLECTION_ID
    assert (collection["can_read"], collection["can_write"]) == (True, False)
    assert collection["media_types"] == ["application/stix+json;version=2.1"]


def test_taxii_objects_envelope_headers_and_added_after(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    client, _ = _client(tmp_path, rsa_keys, monkeypatch)

    response = _get(client, private_key, OBJECTS, Accept=TAXII_MEDIA)
    assert response.headers["content-type"] == TAXII_MEDIA
    envelope = response.json()
    assert envelope["more"] is False and "next" not in envelope
    assert len(envelope["objects"]) == 5
    assert response.headers["x-taxii-date-added-first"] == "2026-11-19T00:00:00.000Z"
    assert response.headers["x-taxii-date-added-last"] == "2026-12-18T00:00:00.000Z"

    recent = _get(client, private_key, OBJECTS + "?added_after=2026-12-17T12:00:00Z").json()
    assert {obj["pattern"] for obj in recent["objects"]} == {
        "[ipv4-addr:value = '45.137.21.9']",
        "[domain-name:value = 'evil.example']",
    }
    assert _get(client, private_key, OBJECTS + "?added_after=2027-01-01T00:00:00Z").json() == {"more": False}
    assert _get(client, private_key, OBJECTS + "?match[type]=malware").json() == {"more": False}


def test_taxii_pagination_walks_every_object_once(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    client, _ = _client(tmp_path, rsa_keys, monkeypatch)

    seen: list[str] = []
    url = OBJECTS + "?limit=2"
    for _ in range(5):
        envelope = _get(client, private_key, url).json()
        seen.extend(obj["id"] for obj in envelope.get("objects", []))
        if not envelope["more"]:
            break
        url = OBJECTS + "?limit=2&next=" + envelope["next"]
    assert len(seen) == 5 and len(set(seen)) == 5


def test_taxii_rejects_bad_accept_query_and_collection(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    client, _ = _client(tmp_path, rsa_keys, monkeypatch)

    assert _get(client, private_key, "/taxii2/", Accept="application/xml").status_code == 406
    assert (
        _get(client, private_key, "/taxii2/", Accept="application/taxii+json;version=2.0").status_code == 406
    )
    for query in ("?limit=0", "?limit=1001", "?added_after=yesterday", "?next=@@", "?bogus=1"):
        assert _get(client, private_key, OBJECTS + query).status_code == 400, query
    missing = "/taxii2/phonghoa/collections/" + str(uuid.uuid4()) + "/objects/"
    assert _get(client, private_key, missing).status_code == 404


def test_end_to_end_all_formats_come_from_one_filter(tmp_path, rsa_keys, monkeypatch):
    """Kịch bản đầu-cuối: ảnh chụp giả lập → create_app → 5 định dạng, cùng một tập IOC."""
    private_key, _ = rsa_keys
    client, _ = _client(tmp_path, rsa_keys, monkeypatch, min_score="60")

    lists = {
        kind: set(_get(client, private_key, f"/api/export/blocklist.txt?type={kind}").text.split())
        for kind in ("ipv4", "domain", "url", "hash")
    }
    assert set().union(*lists.values()) == DEFAULT_EXPORT
    csv_rows = _get(client, private_key, "/api/export/blocklist.csv").text.splitlines()[1:]
    assert {row.split(",")[1] for row in csv_rows} == DEFAULT_EXPORT
    patterns = {obj["pattern"] for obj in _get(client, private_key, OBJECTS).json()["objects"]}
    assert "[domain-name:value = 'evil.example']" in patterns and len(patterns) == len(DEFAULT_EXPORT)
    rules = _get(client, private_key, "/api/export/suricata.rules").text
    assert "45.137.21.9" in rules and '".evil.example"' in rules and "portal.congty" not in rules
    sigma = _get(client, private_key, "/api/export/sigma.yml")
    assert sigma.headers["content-type"].startswith("application/yaml")
    assert "amber.example" not in sigma.text and "google" not in sigma.text
    raised = _get(client, private_key, "/api/export/blocklist.txt?type=hash&min_score=40").text.split()
    assert set(raised) == {HASH256, HASH_MD5}


def _taxii_client(tmp_path, rsa_keys, monkeypatch, rows: list[tuple[str, str, str | None]], as_of: str):
    """Ảnh chụp giả lập: mỗi dòng (giá trị, last_seen, added_at)."""
    iocs = []
    for value, seen, added in rows:
        names = ("alpha", "beta", "gamma")
        base = {"reliability": 0.9, "first_seen": seen, "last_seen": seen, "tlp": "TLP:GREEN"}
        base |= {"added_at": added} if added else {}
        iocs.append(
            {"value": value, "tlp": "TLP:GREEN", "sources": [{"id": n, "name": n, **base} for n in names]}
        )
    path = tmp_path / "snapshot.json"
    path.write_text(json.dumps({"generated_at": as_of, "iocs": iocs}), encoding="utf-8")
    client, _ = _client(tmp_path, rsa_keys, monkeypatch, snapshot=path)
    return client


def test_taxii_added_after_returns_newly_stored_ioc_with_old_last_seen(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    first = ("45.137.21.9", "2026-12-17T00:00:00Z", "2026-12-17T01:00:00Z")
    client = _taxii_client(tmp_path, rsa_keys, monkeypatch, [first], "2026-12-17T02:00:00Z")
    cursor = _get(client, private_key, OBJECTS).headers["x-taxii-date-added-last"]
    assert cursor == "2026-12-17T01:00:00.000Z"

    late = ("45.137.21.10", "2026-12-15T00:00:00Z", "2026-12-18T00:00:00Z")  # thấy trước, nhập sau
    client = _taxii_client(tmp_path, rsa_keys, monkeypatch, [first, late], "2026-12-18T01:00:00Z")
    response = _get(client, private_key, OBJECTS + f"?added_after={cursor}")
    [obj] = response.json()["objects"]
    assert obj["pattern"] == "[ipv4-addr:value = '45.137.21.10']"
    assert obj["modified"] == "2026-12-15T00:00:00.000Z"
    assert response.headers["x-taxii-date-added-last"] == "2026-12-18T00:00:00.000Z"

    # Đồng bộ lại mà IOC không đổi: không gửi lại.
    client = _taxii_client(tmp_path, rsa_keys, monkeypatch, [first, late], "2026-12-18T09:00:00Z")
    again = _get(client, private_key, OBJECTS + "?added_after=2026-12-18T00:00:00Z")
    assert again.json() == {"more": False}


def test_taxii_row_without_added_at_counts_as_added_at_snapshot_time(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    row = ("45.137.21.9", "2026-12-15T00:00:00Z", None)
    client = _taxii_client(tmp_path, rsa_keys, monkeypatch, [row], "2026-12-18T00:00:00Z")
    response = _get(client, private_key, OBJECTS + "?added_after=2026-12-17T00:00:00Z")
    assert len(response.json()["objects"]) == 1
    assert response.headers["x-taxii-date-added-last"] == "2026-12-18T00:00:00.000Z"


def test_taxii_next_survives_a_sync_between_pages(tmp_path, rsa_keys, monkeypatch):
    private_key, _ = rsa_keys
    rows = [(f"45.137.21.{n}", "2026-12-15T00:00:00Z", f"2026-12-16T0{n}:00:00Z") for n in range(1, 4)]
    client = _taxii_client(tmp_path, rsa_keys, monkeypatch, rows, "2026-12-17T00:00:00Z")
    page = _get(client, private_key, OBJECTS + "?limit=2").json()
    rows.append(("45.137.21.4", "2026-12-14T00:00:00Z", "2026-12-17T01:00:00Z"))
    client = _taxii_client(tmp_path, rsa_keys, monkeypatch, rows, "2026-12-17T02:00:00Z")
    rest = _get(client, private_key, OBJECTS + "?limit=2&next=" + page["next"]).json()
    patterns = [obj["pattern"] for obj in page["objects"] + rest["objects"]]
    assert patterns == [f"[ipv4-addr:value = '45.137.21.{n}']" for n in range(1, 5)] and not rest["more"]
