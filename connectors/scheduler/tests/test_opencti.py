"""B42: --publish (đẩy bundle F02 vào OpenCTI) và đồng bộ OpenCTI -> ảnh chụp F07, chạy ngoại tuyến."""

import io
import json
import os
import urllib.error
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path

import pytest

from connectors.scheduler import opencti
from connectors.scheduler import run as scheduler
from connectors.scheduler.opencti_sync import build_snapshot, marking_tlp, parse_pattern, snapshot_row
from connectors.scheduler.tests.test_scheduler import NOW, FakeSource, config
from portal_api.export import JsonSnapshotPort, select_iocs

TOKEN = "synthetic-token-must-not-leak"
URL = "http://127.0.0.1:8080"
MARKING_NAMES = {"white": "TLP:WHITE", "green": "TLP:GREEN", "amber": "TLP:AMBER", "red": "TLP:RED"}


class FakeOpenCti:
    """OpenCTI giả: nhớ Indicator theo ID (upsert như worker thật) và trả lại qua query `indicators`."""

    def __init__(self, page_size: int = 500) -> None:
        self.calls: list[str] = []
        self.pushes = 0
        self.indicators: dict[str, dict] = {}
        self.markings: dict[str, str] = {}
        self.page_size = page_size

    def query(self, gql: str, variables: dict | None = None) -> dict:
        variables = variables or {}
        if "registerConnector" in gql:
            self.calls.append("register")
            return {"registerConnector": {"id": variables["input"]["id"]}}
        if "stixBundlePush" in gql:
            self.calls.append("push")
            self.pushes += 1
            for item in json.loads(variables["bundle"])["objects"]:
                if item["type"] == "marking-definition":
                    self.markings[item["id"]] = MARKING_NAMES[item["definition"]["tlp"]]
                elif item["type"] == "indicator":
                    self.indicators[item["id"]] = item
            return {"stixBundlePush": True}
        self.calls.append("indicators")
        nodes = [self._node(item) for item in self.indicators.values()]
        start = int(variables.get("after") or 0)
        page = nodes[start : start + self.page_size]
        more = start + self.page_size < len(nodes)
        info = {"endCursor": str(start + self.page_size), "hasNextPage": more}
        return {"indicators": {"pageInfo": info, "edges": [{"node": node} for node in page]}}

    def _node(self, item: dict) -> dict:
        return {
            "pattern": item["pattern"],
            "pattern_type": item["pattern_type"],
            "revoked": False,
            "valid_from": item["valid_from"],
            "valid_until": None,
            "modified": item["modified"],
            "objectLabel": [{"value": label} for label in item.get("labels", [])],
            "objectMarking": [
                {"definition_type": "TLP", "definition": self.markings[ref]}
                for ref in item["object_marking_refs"]
            ],
            "createdBy": {"name": "Phong Hỏa", "x_opencti_reliability": None},
            "externalReferences": {"edges": [{"node": ref} for ref in item["external_references"]]},
        }


def node(pattern: str = "[ipv4-addr:value = '45.137.21.9']", **changes) -> dict:
    base = {
        "pattern": pattern,
        "pattern_type": "stix",
        "revoked": False,
        "valid_from": "2026-12-10T00:00:00.000Z",
        "valid_until": None,
        "modified": "2026-12-18T00:00:00.000Z",
        "objectLabel": [],
        "objectMarking": [{"definition_type": "TLP", "definition": "TLP:GREEN"}],
        "createdBy": {"name": "Synthetic Vendor", "x_opencti_reliability": "A - Completely reliable"},
        "externalReferences": {"edges": []},
    }
    return {**base, **changes}


def step(client, snapshot: Path | None = None, *, publish: bool = True, dry_run: bool = False):
    return partial(
        opencti.run_step,
        client=client,
        publish_bundle=publish,
        dry_run=dry_run,
        snapshot=snapshot,
        connector_id=opencti.DEFAULT_CONNECTOR_ID,
        reliability_by_source={"alpha": 0.8, "beta": 0.8},
    )


def run_sources(tmp_path: Path, after, fakes=None, now: datetime = NOW):
    fakes = fakes or [FakeSource("alpha", ["45.137.21.9", "8.8.8.8"]), FakeSource("beta", ["45.137.21.9"])]
    jobs = {fake.name: fake.job() for fake in fakes}
    return scheduler.run_once(config(*jobs), tmp_path, live=True, now=now, jobs=jobs, after=after)


# --- Client GraphQL ---------------------------------------------------------------------------------------


class RecordingOpener:
    def __init__(self, body: bytes = b'{"data": {"ok": true}}', error: Exception | None = None) -> None:
        self.body, self.error, self.requests = body, error, []

    def open(self, request, timeout):
        self.requests.append((request, timeout))
        if self.error:
            raise self.error
        return io.BytesIO(self.body)


@pytest.mark.parametrize(
    ("url", "token"),
    [("", TOKEN), ("ftp://opencti", TOKEN), ("http://user@127.0.0.1:8080", TOKEN), (URL, "")],
)
def test_client_rejects_bad_url_or_missing_token(url: str, token: str) -> None:
    with pytest.raises(ValueError):
        opencti.OpenCti(url, token)


def test_client_posts_graphql_with_bearer_that_is_not_forwarded_on_redirect() -> None:
    opener = RecordingOpener()
    client = opencti.OpenCti(URL + "/", TOKEN, opener=opener)

    assert client.query("query { ok }") == {"ok": True}
    request, timeout = opener.requests[0]
    assert request.full_url == URL + "/graphql"
    assert request.get_method() == "POST"
    assert request.unredirected_hdrs["Authorization"] == f"Bearer {TOKEN}"
    assert "Authorization" not in request.headers
    assert timeout == opencti.TIMEOUT_SECONDS
    assert TOKEN not in repr(client)


@pytest.mark.parametrize(
    "opener",
    [
        RecordingOpener(error=urllib.error.URLError(f"{URL} refused {TOKEN}")),
        RecordingOpener(error=TimeoutError()),
        RecordingOpener(body=b"not json"),
        RecordingOpener(body=b'{"errors": [{"message": "Invalid bundle"}]}'),
        RecordingOpener(body=b'{"data": null}'),
    ],
)
def test_client_errors_never_contain_url_or_token(opener: RecordingOpener) -> None:
    client = opencti.OpenCti(URL, TOKEN, opener=opener)

    with pytest.raises(opencti.OpenCtiError) as caught:
        client.query("query { ok }")
    assert TOKEN not in str(caught.value) and URL not in str(caught.value)
    assert caught.value.__cause__ is None


def test_push_registers_connector_then_pushes_bundle_and_rejects_refusal() -> None:
    fake = FakeOpenCti()
    opencti.push_bundle(fake, "11111111-1111-4111-8111-111111111111", {"type": "bundle", "objects": []})
    assert fake.calls == ["register", "push"]

    class Refusing(FakeOpenCti):
        def query(self, gql, variables=None):
            return {"stixBundlePush": False} if "stixBundlePush" in gql else super().query(gql, variables)

    with pytest.raises(opencti.OpenCtiError):
        opencti.push_bundle(Refusing(), "id", {"type": "bundle", "objects": []})


# --- --publish ------------------------------------------------------------------------------------------


def test_publish_is_idempotent_and_dry_run_never_calls_opencti(tmp_path: Path) -> None:
    dry = FakeOpenCti()
    results = run_sources(tmp_path, step(dry, dry_run=True))
    assert results["opencti_publish"] == "dry_run"
    assert dry.calls == []
    assert "published_sha256" not in json.loads((tmp_path / "state.json").read_text("utf-8"))["opencti"]

    fake = FakeOpenCti()
    assert run_sources(tmp_path, step(fake), now=NOW + timedelta(hours=1))["opencti_publish"] == "published"
    assert fake.pushes == 1 and len(fake.indicators) == 1  # 2 nguồn gộp 1 IOC; 8.8.8.8 thuộc allowlist

    # Lần sau nguồn trả 304, bundle không đổi: không đẩy lại.
    assert run_sources(tmp_path, step(fake), now=NOW + timedelta(hours=2))["opencti_publish"] == "unchanged"
    assert fake.pushes == 1


def test_publish_error_marks_run_failed_without_recording_success(tmp_path: Path, caplog) -> None:
    class Down(FakeOpenCti):
        def query(self, gql, variables=None):
            raise opencti.OpenCtiError("Không gọi được OpenCTI (URLError)")

    results = run_sources(tmp_path, step(Down()))
    assert results["opencti_publish"] == "error"
    assert "published_sha256" not in json.loads((tmp_path / "state.json").read_text("utf-8"))["opencti"]
    assert TOKEN not in caplog.text


def test_cli_dry_run_needs_publish_and_publish_needs_opencti_env(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("OPENCTI_URL", raising=False)
    monkeypatch.delenv("OPENCTI_TOKEN", raising=False)
    assert scheduler.main(["--state-dir", str(tmp_path / "a"), "--dry-run"]) == 2
    assert scheduler.main(["--state-dir", str(tmp_path / "b"), "--publish"]) == 2
    assert not (tmp_path / "b").exists()


def test_cli_fixture_publish_then_sync_drops_synthetic_indicators(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    fake = FakeOpenCti()
    monkeypatch.setattr(opencti.OpenCti, "from_env", classmethod(lambda cls, env=None: fake))
    snapshot = tmp_path / "f07.json"
    argv = ["--state-dir", str(tmp_path / "state"), "--publish", "--sync-snapshot", str(snapshot)]

    assert scheduler.main(argv) == 0
    results = json.loads(capsys.readouterr().out)
    assert results["opencti_publish"] == "published" and results["opencti_sync"] == "ok"
    assert fake.indicators and all(item["labels"] == ["synthetic"] for item in fake.indicators.values())
    # Dữ liệu giả lập vào được OpenCTI lab nhưng không bao giờ vào ảnh chụp xuất cho firewall.
    assert json.loads(snapshot.read_text("utf-8"))["iocs"] == []

    assert scheduler.main(argv) == 0
    results = json.loads(capsys.readouterr().out)
    assert results["opencti_publish"] == "unchanged" and results["opencti_sync"] == "not_due"
    assert fake.pushes == 1


# --- Đồng bộ ảnh chụp F07 ------------------------------------------------------------------------------


def test_sync_snapshot_is_readable_by_f07_and_exports_published_iocs(tmp_path: Path) -> None:
    fake = FakeOpenCti(page_size=1)  # buộc đi qua nhiều trang
    snapshot = tmp_path / "f07.json"

    results = run_sources(tmp_path / "state", step(fake, snapshot))
    assert results["opencti_publish"] == "published" and results["opencti_sync"] == "ok"
    assert not snapshot.with_name("f07.json.tmp").exists()

    port = JsonSnapshotPort(snapshot)
    records = {record.ioc.value: record for record in port.snapshot().records}
    assert set(records) == {"45.137.21.9"}
    assert sorted(source.name for source in records["45.137.21.9"].sources) == ["alpha", "beta"]
    assert {source.reliability for source in records["45.137.21.9"].sources} == {0.8}
    items = select_iocs(port.snapshot().records, min_score=20)
    assert [(item.ioc.value, item.tlp, item.sources) for item in items] == [
        ("45.137.21.9", "TLP:CLEAR", ("alpha", "beta"))
    ]


def test_sync_runs_after_publish_or_when_snapshot_is_older_than_interval(tmp_path: Path) -> None:
    fake = FakeOpenCti()
    snapshot = tmp_path / "f07.json"
    run_sources(tmp_path / "state", step(fake, snapshot))
    calls = fake.calls.count("indicators")
    os.utime(snapshot, (NOW.timestamp(), NOW.timestamp()))

    assert (
        opencti.run_step(tmp_path / "state", {}, NOW, **_kwargs(fake, snapshot))["opencti_sync"] == "not_due"
    )
    old = NOW.timestamp() - opencti.SYNC_INTERVAL_SECONDS - 1
    os.utime(snapshot, (old, old))
    assert opencti.run_step(tmp_path / "state", {}, NOW, **_kwargs(fake, snapshot))["opencti_sync"] == "ok"
    assert fake.calls.count("indicators") == calls + 1


def _kwargs(client, snapshot: Path) -> dict:
    return {
        "client": client,
        "publish_bundle": False,
        "dry_run": False,
        "snapshot": snapshot,
        "connector_id": opencti.DEFAULT_CONNECTOR_ID,
        "reliability_by_source": {},
    }


@pytest.mark.parametrize(
    ("pattern", "expected"),
    [
        ("[ipv4-addr:value = '45.137.21.9']", "45.137.21.9"),
        ("[domain-name:value='evil.example']", "evil.example"),
        ("[url:value = 'http://evil.example/a\\'b']", "http://evil.example/a'b"),
        ("[file:hashes.'SHA-256' = '" + "a" * 64 + "']", "a" * 64),
        ("[file:hashes.MD5 = '" + "b" * 32 + "']", "b" * 32),
        ("[ipv4-addr:value = '1.2.3.4'] AND [domain-name:value = 'x.example']", None),
        ("[ipv4-addr:value = '1.2.3.4' OR ipv4-addr:value = '5.6.7.8']", None),
        ("[network-traffic:dst_port = '443']", None),
        ("rule evil { condition: true }", None),
    ],
)
def test_parse_pattern_accepts_only_single_comparison(pattern: str, expected: str | None) -> None:
    parsed = parse_pattern(pattern)
    assert (parsed[1] if parsed else None) == expected


@pytest.mark.parametrize(
    ("markings", "expected"),
    [
        ([], "TLP:RED"),
        (None, "TLP:RED"),
        ([{"definition_type": "PAP", "definition": "PAP:CLEAR"}], "TLP:RED"),
        ([{"definition_type": "TLP", "definition": "TLP:WHITE"}], "TLP:CLEAR"),
        ([{"definition_type": "tlp", "definition": "tlp:clear"}], "TLP:CLEAR"),
        (
            [
                {"definition_type": "TLP", "definition": "TLP:CLEAR"},
                {"definition_type": "TLP", "definition": "TLP:GREEN"},
            ],
            "TLP:GREEN",
        ),
        (
            [
                {"definition_type": "TLP", "definition": "TLP:GREEN"},
                {"definition_type": "TLP", "definition": "TLP:AMBER"},
            ],
            "TLP:RED",
        ),
        ([{"definition_type": "TLP", "definition": "TLP:AMBER+STRICT"}], "TLP:RED"),
    ],
)
def test_marking_tlp_is_strictest_and_fails_closed(markings, expected: str) -> None:
    assert marking_tlp(markings) == expected


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"revoked": True}, "revoked"),
        ({"valid_until": "2026-12-01T00:00:00.000Z"}, "expired"),
        ({"objectLabel": [{"value": "synthetic"}]}, "synthetic"),
        ({"pattern_type": "yara"}, "pattern"),
        ({"pattern": "[ipv4-addr:value = '10.0.0.1']"}, "invalid"),
        ({"pattern": "[domain-name:value = '45.137.21.9']"}, "invalid"),
        ({"objectMarking": [{"definition_type": "TLP", "definition": "TLP:AMBER"}]}, "tlp"),
        ({"objectMarking": []}, "tlp"),
    ],
)
def test_snapshot_row_skips_unexportable_indicators(changes: dict, reason: str) -> None:
    assert snapshot_row(node(**changes), {}, NOW) == (None, reason)


def test_snapshot_row_falls_back_to_created_by_with_its_admiralty_reliability() -> None:
    row, reason = snapshot_row(node(), {}, NOW)

    assert reason == "ok"
    assert row == {
        "value": "45.137.21.9",
        "tlp": "TLP:GREEN",
        "sources": [
            {
                "id": "Synthetic Vendor",
                "name": "Synthetic Vendor",
                "reliability": 0.95,
                "first_seen": "2026-12-10T00:00:00.000Z",
                "last_seen": "2026-12-18T00:00:00.000Z",
                "tlp": "TLP:GREEN",
            }
        ],
    }
    unrated = snapshot_row(node(createdBy=None), {}, NOW)[0]
    assert unrated["sources"][0]["name"] == "OpenCTI" and unrated["sources"][0]["reliability"] == 0.5


def test_build_snapshot_merges_two_indicators_of_same_ioc_and_counts_skips() -> None:
    refs = {
        "edges": [
            {
                "node": {
                    "source_name": "alpha",
                    "description": "first_seen=2026-12-01T00:00:00.000Z; last_seen=2026-12-05T00:00:00.000Z",
                }
            }
        ]
    }
    nodes = [
        node("[domain-name:value = 'EVIL.example']", externalReferences=refs),
        node("[domain-name:value = 'evil.example']"),
        node(revoked=True),
    ]

    def query(_gql, _variables):
        return {
            "indicators": {
                "pageInfo": {"endCursor": "1", "hasNextPage": False},
                "edges": [{"node": n} for n in nodes],
            }
        }

    snapshot, stats = build_snapshot(query, reliability_by_source={"alpha": 0.8}, now=NOW)
    assert stats == {"ok": 2, "revoked": 1, "rows": 1}
    assert snapshot["generated_at"] == "2026-12-19T08:00:00.000Z"
    [row] = snapshot["iocs"]
    assert row["value"] == "evil.example"
    assert [(s["name"], s["reliability"]) for s in row["sources"]] == [
        ("alpha", 0.8),
        ("Synthetic Vendor", 0.95),
    ]
