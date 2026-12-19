"""B42: cấu hình lab (compose KEV, lock image) và phần F07 của smoke đầu-cuối, chạy ngoại tuyến."""

import json
import re
import shutil
from pathlib import Path

from core.tests.test_demo_compose_preflight import ADMIN_TOKEN, core_config, run_preflight
from scripts import smoke_e2e

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "deploy" / "demo"
F07_FIXTURE = ROOT / "portal_api" / "tests" / "fixtures" / "f07-export-snapshot.json"


def _repository(name: str) -> str:
    """'redis:8.10.1' -> 'docker.io/library/redis'; tên có registry giữ nguyên, bỏ tag."""
    repo = name.rsplit(":", 1)[0]
    if "/" not in repo:
        return f"docker.io/library/{repo}"
    return repo if "." in repo.split("/", 1)[0] else f"docker.io/{repo}"


def test_every_demo_compose_image_is_pinned_by_digest_in_lock() -> None:
    locked = {
        (item["image"], item["index_digest"])
        for item in json.loads((DEMO / "images.lock.json").read_text())["images"]
    }
    refs = [
        ref
        for path in sorted(DEMO.glob("compose*.yml"))
        for ref in re.findall(r"^\s+image:\s*(\S+)\s*$", path.read_text(encoding="utf-8"), re.M)
    ]

    assert any("cisa-known-exploited-vulnerabilities" in ref for ref in refs)
    for ref in refs:
        name, digest = ref.split("@")
        assert (_repository(name), digest) in locked, ref


def test_preflight_checks_kev_connector_identity_like_other_connectors() -> None:
    config = core_config()
    config["services"]["connector-cisa-kev"] = {
        "environment": {"CONNECTOR_ID": "44444444-4444-4444-8444-444444444444", "OPENCTI_TOKEN": "kev-token"}
    }
    assert run_preflight(json.dumps(config)).returncode == 0

    config["services"]["connector-cisa-kev"]["environment"]["OPENCTI_TOKEN"] = ADMIN_TOKEN
    result = run_preflight(json.dumps(config))
    assert result.returncode != 0
    assert "connector-cisa-kev.OPENCTI_TOKEN" in result.stderr


def test_read_env_ignores_comments_and_quotes(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    path.write_text(
        "# chú thích\nOPENCTI_PORT=8080\nOPENCTI_ADMIN_TOKEN='synthetic'\n\nBROKEN\n", encoding="utf-8"
    )

    assert smoke_e2e.read_env(path) == {"OPENCTI_PORT": "8080", "OPENCTI_ADMIN_TOKEN": "synthetic"}


def test_export_checks_serve_blocklist_and_taxii_from_snapshot(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("F07_EXPORT_SNAPSHOT_PATH", "restored-after-test")
    monkeypatch.setenv("F07_EXPORT_MIN_SCORE", "60")
    snapshot = tmp_path / "f07.json"
    shutil.copyfile(F07_FIXTURE, snapshot)

    exported = smoke_e2e.export_checks(snapshot, tmp_path)

    assert set(exported["statuses"].values()) == {200}
    assert "evil.example" in exported["blocklist"]["domain"]
    assert exported["taxii_status"] == 200 and exported["taxii_objects"]
    assert all(item["type"] == "indicator" for item in exported["taxii_objects"])
