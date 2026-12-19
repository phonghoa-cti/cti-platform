"""B50: lệnh demo portal; smoke khởi động thật uvicorn + gateway Node trên ảnh chụp GIẢ LẬP, không gọi lab."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import chay_portal

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(shutil.which("node") is None, reason="gateway cần Node.js")
def test_smoke_starts_api_and_gateway_and_passes() -> None:
    result = subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT / "scripts" / "chay_portal.py"), "--smoke"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.splitlines()[-1] == "SMOKE PASS"
    assert "PASS gọi thẳng API không JWT HTTP 401" in result.stdout


def test_demo_refuses_to_start_without_usable_snapshot(tmp_path, capsys) -> None:
    stale = tmp_path / "stale.json"
    stale.write_text(json.dumps({"generated_at": "2020-01-01T00:00:00Z", "iocs": []}), encoding="utf-8")
    corrupt = tmp_path / "corrupt.json"
    corrupt.write_text("{", encoding="utf-8")

    assert chay_portal.main([]) == 2
    for path in (tmp_path / "missing.json", stale, corrupt):
        assert chay_portal.main(["--snapshot", str(path), "--cong", "1"]) == 2, path
    assert "READY" not in capsys.readouterr().out
