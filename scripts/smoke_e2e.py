"""Smoke đầu-cuối trên lab (B42): scheduler -> OpenCTI -> ảnh chụp F07 -> blocklist/TAXII.

CẢNH BÁO: GHI dữ liệu vào OpenCTI lab (Indicator giả lập gắn nhãn "synthetic" và IOC thật từ các nguồn live).
Chỉ chạy trên lab, qua `SMOKE_E2E=1 bash scripts/smoke_opencti.sh` (hoặc `make smoke-e2e`).
Token đọc trong tiến trình từ .env của lab (CONNECTOR_PHONGHOA_TOKEN nếu có, nếu không là token admin
của lab), không bao giờ in ra. Mỗi dòng stdout là "PASS ..." hoặc "FAIL ..."; số liệu chi tiết ghi vào
<thư mục làm việc>/evidence.json (chỉ IOC TLP:CLEAR/GREEN, không có token).

Dùng: python scripts/smoke_e2e.py <tệp .env của lab> <cổng OpenCTI> [thư mục làm việc]
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from collections import Counter
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "core"), str(ROOT / "extractor")]

from connectors.scheduler import opencti  # noqa: E402
from connectors.scheduler import run as scheduler  # noqa: E402
from connectors.scheduler.jobs import SOURCE_RELIABILITY  # noqa: E402

SOURCES = ("feodo", "certfr", "ipsum")
SAMPLE = 10  # số ID đầu và cuối mỗi bundle dùng để kiểm Indicator đã vào OpenCTI
POLL_SECONDS = 10
STABLE_POLLS = 3
WAIT_LIMIT_SECONDS = 1800  # IPsum thêm khoảng 4.300 Indicator mỗi lần
FIND = "query Find($id: String!) { indicator(id: $id) { standard_id } }"
TAXII_ACCEPT = "application/taxii+json;version=2.1"


def read_env(path: Path) -> dict[str, str]:
    env = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if raw and not raw.startswith("#") and "=" in raw:
            key, value = raw.split("=", 1)
            env[key.strip()] = value.strip().strip("\"'")
    return env


def collect(client, state_dir: Path, *, live: bool, publish: bool, snapshot: Path | None = None) -> dict:
    step = partial(
        opencti.run_step,
        client=client,
        publish_bundle=publish,
        dry_run=False,
        snapshot=snapshot,
        connector_id=os.environ.get("PHONGHOA_CONNECTOR_ID") or opencti.DEFAULT_CONNECTOR_ID,
        reliability_by_source=SOURCE_RELIABILITY,
    )
    sources = scheduler.load_config()
    return scheduler.run_once(sources, state_dir, live=live, now=datetime.now(UTC), only=SOURCES, after=step)


def wait_for_ingestion(client, before: int) -> tuple[int, float]:
    """Worker nhập bất đồng bộ: chờ số Indicator đứng yên STABLE_POLLS lần liên tiếp."""
    started = time.monotonic()
    last, stable = before, 0
    while time.monotonic() - started < WAIT_LIMIT_SECONDS:
        time.sleep(POLL_SECONDS)
        count = opencti.count_indicators(client)
        stable = stable + 1 if count == last else 0
        last = count
        if stable >= STABLE_POLLS and (count > before or time.monotonic() - started > 60):
            break
    return last, round(time.monotonic() - started)


def check_ids(client, bundles: list[Path]) -> tuple[int, int, int]:
    """(số ID mẫu, số tìm thấy trong OpenCTI, số có standard_id trùng ID tất định của F02)."""
    sampled = found = same = 0
    for path in bundles:
        ids = [o["id"] for o in json.loads(path.read_text("utf-8"))["objects"] if o["type"] == "indicator"]
        for stix_id in dict.fromkeys(ids[:SAMPLE] + ids[-SAMPLE:]):
            sampled += 1
            hit = client.query(FIND, {"id": stix_id}).get("indicator")
            found += hit is not None
            same += bool(hit) and hit.get("standard_id") == stix_id
    return sampled, found, same


def export_checks(snapshot: Path, work: Path) -> dict:
    """Gọi route F07 thật của portal_api (ASGI, JWT ký tạm trong tiến trình) trên ảnh chụp vừa đồng bộ."""
    os.environ["F07_EXPORT_SNAPSHOT_PATH"] = str(snapshot)
    os.environ["F07_EXPORT_MIN_SCORE"] = "20"  # lab: 1 nguồn Admiralty B tối đa 40 điểm, ngưỡng 60 sẽ rỗng
    from fastapi.testclient import TestClient

    from phonghoa_extractor import store
    from portal_api.app import create_app
    from portal_api.export_api import COLLECTION_ID
    from tools.local_integration.local_settings import make_local_settings
    from tools.local_integration.runner import LocalRun

    with tempfile.TemporaryDirectory(prefix="smoke-e2e-", dir=work) as tmp:
        settings = make_local_settings(
            Path(tmp) / "drafts.sqlite", Path(tmp), 8443, {"it-sub": frozenset({"it"})}
        )
        token, verifier = LocalRun("w03-it", 60, start_ui=False)._token_and_verifier(settings)
        client = TestClient(create_app(settings, store, verifier=verifier))
        headers = {"Cf-Access-Jwt-Assertion": token}
        lines: dict[str, list[str]] = {}
        statuses: dict[str, int] = {}
        for kind in ("ipv4", "domain", "url", "hash"):
            response = client.get(f"/api/export/blocklist.txt?type={kind}&min_score=20", headers=headers)
            statuses[kind] = response.status_code
            lines[kind] = response.text.splitlines() if response.status_code == 200 else []
        taxii = client.get(
            f"/taxii2/phonghoa/collections/{COLLECTION_ID}/objects/?limit=1000",
            headers={**headers, "Accept": TAXII_ACCEPT},
        )
    objects = taxii.json().get("objects", []) if taxii.status_code == 200 else []
    return {
        "blocklist": lines,
        "statuses": statuses,
        "taxii_status": taxii.status_code,
        "taxii_objects": objects,
    }


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("FAIL dùng: smoke_e2e.py <.env> <cổng> [thư mục]")
        return 2
    env = read_env(Path(argv[0]))
    work = Path(argv[2]) if len(argv) > 2 else ROOT / "data" / "smoke-e2e"
    work.mkdir(parents=True, exist_ok=True)
    token_kind = "connector" if env.get("CONNECTOR_PHONGHOA_TOKEN") else "admin (lab)"
    os.environ["OPENCTI_URL"] = f"http://127.0.0.1:{int(argv[1])}"
    os.environ["OPENCTI_TOKEN"] = env.get("CONNECTOR_PHONGHOA_TOKEN") or env.get("OPENCTI_ADMIN_TOKEN", "")
    client = opencti.OpenCti.from_env()
    evidence: dict = {"token": token_kind}
    fails = 0

    def result(ok: bool, message: str) -> None:
        nonlocal fails
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} {message}", flush=True)

    before = opencti.count_indicators(client)
    fixture = collect(client, work / "fixture", live=False, publish=True)
    live = collect(client, work / "live", live=True, publish=True)
    evidence.update(fixture_run=fixture, live_run=live)
    published = {fixture.get("opencti_publish"), live.get("opencti_publish")}
    errors = [name for run in (fixture, live) for name, status in run.items() if status == "error"]
    result(
        not errors and published <= {"published", "unchanged"},
        f"scheduler --publish: fixture={fixture.get('opencti_publish')}, live={live.get('opencti_publish')}"
        + (f", lỗi: {errors}" if errors else ""),
    )

    after, waited = wait_for_ingestion(client, before)
    bundles = [work / mode / "bundles" / "merged-iocs.json" for mode in ("fixture", "live")]
    sampled, found, same = check_ids(client, [path for path in bundles if path.exists()])
    evidence.update(
        before=before, after=after, waited_seconds=waited, sampled=sampled, found=found, same=same
    )
    result(
        sampled > 0 and found == sampled and after >= before,
        f"OpenCTI Indicator {before} -> {after} (+{after - before}, chờ {waited}s); "
        f"mẫu {found}/{sampled} ID có trong OpenCTI, {same} trùng standard_id",
    )

    snapshot = work / "f07-snapshot.json"
    snapshot.unlink(missing_ok=True)
    sync = collect(client, work / "live", live=True, publish=False, snapshot=snapshot)
    rows = json.loads(snapshot.read_text("utf-8"))["iocs"] if snapshot.exists() else []
    from phonghoa_core import normalize

    by_type = Counter(normalize(row["value"]).type.value for row in rows)
    evidence.update(sync=sync.get("opencti_sync"), snapshot_rows=len(rows), snapshot_by_type=by_type)
    result(
        sync.get("opencti_sync") == "ok" and len(rows) > 0,
        f"sync: ảnh chụp F07 có {len(rows)} IOC {dict(by_type)}",
    )

    exported = export_checks(snapshot, work)
    counts = {kind: len(lines) for kind, lines in exported["blocklist"].items()}
    first = [line for lines in exported["blocklist"].values() for line in lines][:5]
    objects = exported["taxii_objects"]
    evidence.update(blocklist_counts=counts, blocklist_first5=first, taxii_count=len(objects))
    evidence["taxii_first_object"] = objects[0] if objects else None
    statuses = set(exported["statuses"].values())
    result(sum(counts.values()) > 0 and statuses == {200}, f"blocklist: {counts}, HTTP {sorted(statuses)}")
    result(
        exported["taxii_status"] == 200 and len(objects) >= 1,
        f"TAXII objects: HTTP {exported['taxii_status']}, {len(objects)} object",
    )
    (work / "evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return 1 if fails else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except Exception as exc:  # noqa: BLE001 - chỉ in tên lỗi, không in traceback có thể chứa cấu hình
        print(f"FAIL e2e dừng giữa chừng ({type(exc).__name__})")
        raise SystemExit(1) from None
