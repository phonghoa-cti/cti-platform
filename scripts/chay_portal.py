"""Demo portal trên dữ liệu thật: portal_api + gateway loopback đọc ảnh chụp F07 do scheduler ghi.

    python scripts/chay_portal.py --snapshot data/f07-snapshot.json --cve-feed data/cve-feed.json
    python scripts/chay_portal.py --smoke     # tự kiểm ngoại tuyến trên ảnh chụp GIẢ LẬP, in PASS/FAIL

Xác thực không có đường vòng: mỗi lần chạy sinh một khóa RSA tạm và ký đúng một JWT (vai ``--vai``, hết hạn
sau ``--phut``); API xác minh bằng ``AccessJwtVerifier`` như production. Gateway ``tools/local_integration``
thay header JWT phía trình duyệt bằng JWT đó trên ``/api/*``. Mọi listener chỉ nghe 127.0.0.1.
Ảnh chụp IOC hoặc snapshot CVE (nếu truyền) thiếu, hỏng thì từ chối khởi động. Nháp, tài sản, công nghệ và
trạng thái CVE nằm trong một SQLite ở thư mục tạm, mất khi dừng.
"""

from __future__ import annotations

import argparse
import contextlib
import gc
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "core"), str(ROOT / "extractor")]

import httpx  # noqa: E402
import jwt  # noqa: E402
import uvicorn  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402

from phonghoa_extractor import store  # noqa: E402
from portal_api.app import create_app  # noqa: E402
from portal_api.assets import AssetStore  # noqa: E402
from portal_api.auth import AccessJwtVerifier  # noqa: E402
from portal_api.cves import CveReadPort, FixtureCveReadPort  # noqa: E402
from portal_api.cves_status import CveStatusStore  # noqa: E402
from portal_api.export import _utc, stix_time  # noqa: E402
from portal_api.feeds.import_cves import ImportedCveReadPort  # noqa: E402
from portal_api.ioc_lookup import LookupUnavailable  # noqa: E402
from portal_api.settings import IOC_SNAPSHOT_MAX_AGE_HOURS, IOC_SNAPSHOT_MAX_AGE_LIMIT  # noqa: E402
from portal_api.snapshot_lookup import SnapshotLookupPort  # noqa: E402
from portal_api.technologies import TechnologyStore  # noqa: E402
from tools.local_integration.local_settings import make_local_settings  # noqa: E402
from tools.local_integration.runner import (  # noqa: E402
    LocalJwksClient,
    _b64uint,
    _free_port,
    _require_available_port,
    _wait_port,
)

ROLES = ("it", "analyst", "admin", "leader")
GATEWAY = ROOT / "tools" / "local_integration" / "gateway.mjs"
SMOKE_FIXTURE = ROOT / "portal_api" / "tests" / "fixtures" / "f06-dashboard-snapshot.json"
SMOKE_CVE_FIXTURE = ROOT / "tools" / "local_integration" / "fixtures" / "w03-cves-synthetic.json"
JWT_HEADER = "Cf-Access-Jwt-Assertion"
# Route GET mà /duyet, /tai-san (2 tab), /tong-quan và /lo-hong gọi khi mở trang.
PAGE_ROUTES = (
    "/api/v1/drafts",
    "/api/assets",
    "/api/assets/technologies",
    "/api/cves",
    "/api/cves/status-view",
)


@dataclass(frozen=True)
class Demo:
    url: str
    api_url: str
    role: str
    generated_at: datetime
    ioc_count: int


def _mint(settings, subject: str, minutes: int) -> tuple[str, AccessJwtVerifier]:
    """JWT RS256 ký bằng khóa tạm; verifier chỉ tin đúng khóa công khai đó (cơ chế của local_integration)."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = private_key.public_key().public_numbers()
    jwk = {"kty": "RSA", "kid": "demo-portal", "use": "sig", "alg": "RS256"}
    jwk |= {"n": _b64uint(public.n), "e": _b64uint(public.e)}
    now = datetime.now(UTC)
    claims = {
        "sub": subject,
        "iss": settings.access_issuer,
        "aud": settings.access_audience,
        "iat": now,
        "nbf": now - timedelta(seconds=1),
        "exp": now + timedelta(minutes=minutes),
    }
    token = jwt.encode(claims, private_key, algorithm="RS256", headers={"kid": jwk["kid"]})
    return token, AccessJwtVerifier(settings, jwks_client=LocalJwksClient(jwk))


@contextlib.contextmanager
def run_demo(
    snapshot: Path,
    *,
    role: str,
    gateway_port: int,
    ui_port: int,
    minutes: int,
    max_age_hours: int,
    cve_port: CveReadPort | None = None,
) -> Iterator[Demo]:
    """Dựng API + gateway; thoát khối ``with`` là dừng cả hai và xóa thư mục tạm."""
    if role not in ROLES:
        raise ValueError("vai không hợp lệ")
    snapshot = snapshot.resolve()
    generated_at, count = SnapshotLookupPort(snapshot, max_age=timedelta(hours=max_age_hours)).check()
    if cve_port is not None:
        cve_port.list_candidates()  # snapshot CVE hỏng thì dừng trước khi mở listener
    _require_available_port(gateway_port)
    with tempfile.TemporaryDirectory(prefix="phonghoa-demo-") as tmp:
        root = Path(tmp)
        db_path = root / "drafts.sqlite"
        subject = f"demo-{role}"
        settings = make_local_settings(
            db_path,
            root,
            gateway_port,
            {subject: frozenset({role})},
            ioc_snapshot_path=snapshot,
            ioc_snapshot_max_age_hours=max_age_hours,
        )
        token, verifier = _mint(settings, subject, minutes)
        os.environ["F07_EXPORT_SNAPSHOT_PATH"] = str(snapshot)  # F06/F07 đọc cùng ảnh chụp
        os.environ.setdefault("PHONGHOA_ENRICH_DB", str(root / "enrich.sqlite"))
        asset_store = AssetStore(db_path)
        asset_store.initialize()
        store.migrate_store(db_path)  # /duyet: hàng chờ rỗng thay vì 503
        technology_store = TechnologyStore(db_path)
        technology_store.initialize()
        cve_status_store = CveStatusStore(db_path)
        cve_status_store.initialize()
        app = create_app(
            settings,
            store,
            verifier=verifier,
            asset_store=asset_store,
            technology_store=technology_store,
            cve_port=cve_port,
            cve_status_store=cve_status_store,
        )
        api_port = _free_port()
        server = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=api_port, log_level="warning", lifespan="off")
        )
        thread = threading.Thread(target=server.run, name="demo-uvicorn", daemon=True)
        thread.start()
        gateway = None
        try:
            _wait_port(api_port, timeout=10)
            env = os.environ | {
                "W05_API_PORT": str(api_port),
                "W05_UI_PORT": str(ui_port),
                "W05_GATEWAY_PORT": str(gateway_port),
                "W05_GATEWAY_JWT": token,
                "W05_REQUEST_TIMEOUT_MS": "30000",  # xuất 100k IOC lần đầu mất vài giây
            }
            gateway = subprocess.Popen(["node", str(GATEWAY)], cwd=GATEWAY.parent, env=env)
            _wait_port(gateway_port, gateway, timeout=10)
            yield Demo(
                f"http://127.0.0.1:{gateway_port}", f"http://127.0.0.1:{api_port}", role, generated_at, count
            )
        finally:
            if gateway is not None:
                gateway.terminate()
                gateway.wait(timeout=5)
            server.should_exit = True
            thread.join(timeout=5)
            del (
                server,
                app,
                asset_store,
                technology_store,
                cve_status_store,
            )  # Windows chỉ xóa được SQLite tạm khi mọi kết nối đã đóng
            gc.collect()


def _shifted_fixture(target: Path) -> Path:
    """Sao ảnh chụp GIẢ LẬP, dời mọi mốc thời gian sao cho generated_at = bây giờ (điểm giữ nguyên)."""
    data = json.loads(SMOKE_FIXTURE.read_text(encoding="utf-8"))
    delta = datetime.now(UTC).replace(microsecond=0) - _utc(data["generated_at"])
    data["generated_at"] = stix_time(_utc(data["generated_at"]) + delta)
    for row in data["iocs"]:
        for source in row.get("sources", ()):
            for key in ("first_seen", "last_seen"):
                source[key] = stix_time(_utc(source[key]) + delta)
    target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return target


def smoke() -> int:
    """Khởi động thật trên ảnh chụp giả lập, gọi qua gateway như trình duyệt; dòng cuối SMOKE PASS/FAIL."""
    with tempfile.TemporaryDirectory(prefix="phonghoa-demo-smoke-") as tmp:
        snapshot = _shifted_fixture(Path(tmp) / "f07-snapshot.json")
        params = {"role": "analyst", "gateway_port": _free_port(), "ui_port": _free_port()}
        params |= {"minutes": 5, "max_age_hours": IOC_SNAPSHOT_MAX_AGE_HOURS}
        with run_demo(snapshot, **params, cve_port=FixtureCveReadPort(SMOKE_CVE_FIXTURE)) as demo:
            with httpx.Client(timeout=30, trust_env=False) as client:
                results = _smoke_checks(client, demo)
    for ok, line in results:
        print(("PASS " if ok else "FAIL ") + line)
    passed = all(ok for ok, _ in results)
    print("SMOKE PASS" if passed else "SMOKE FAIL")
    return 0 if passed else 1


def _smoke_checks(client: httpx.Client, demo: Demo) -> list[tuple[bool, str]]:
    ioc = client.get(f"{demo.url}/api/ioc", params={"value": "45.137.21.9"})
    dash = client.get(f"{demo.url}/api/dashboard")
    blocklist = client.get(f"{demo.url}/api/export/blocklist.txt", params={"type": "ipv4", "min_score": "20"})
    enrich = client.get(f"{demo.url}/api/ioc/enrichment", params={"value": "45.137.21.9"})
    no_jwt = client.get(f"{demo.api_url}/api/ioc", params={"value": "45.137.21.9"})
    ioc_state = ioc.json().get("state") if ioc.status_code == 200 else None
    total = (dash.json().get("iocs") or {}).get("total") if dash.status_code == 200 else None
    lines = blocklist.text.splitlines() if blocklist.status_code == 200 else []
    enrich_status = enrich.json().get("status") if enrich.status_code == 200 else None
    pages = [client.get(demo.url + path) for path in PAGE_ROUTES]
    return [
        *((page.status_code == 200, f"{page.url.path} HTTP {page.status_code}") for page in pages),
        (ioc_state == "found", f"/api/ioc HTTP {ioc.status_code} state={ioc_state}"),
        (bool(total), f"/api/dashboard HTTP {dash.status_code} iocs.total={total}"),
        ("45.137.21.9" in lines, f"/api/export/blocklist.txt HTTP {blocklist.status_code} dòng={len(lines)}"),
        (enrich_status is not None, f"/api/ioc/enrichment HTTP {enrich.status_code} status={enrich_status}"),
        (no_jwt.status_code == 401, f"gọi thẳng API không JWT HTTP {no_jwt.status_code} (phải 401)"),
    ]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Chạy demo portal_api trên ảnh chụp F07 (chỉ loopback).")
    parser.add_argument("--snapshot", type=Path, help="tệp ảnh chụp do scheduler --sync-snapshot ghi")
    parser.add_argument("--cve-feed", type=Path, help="snapshot KEV/NVD do portal_api.feeds.import_cves ghi")
    parser.add_argument("--vai", choices=ROLES, default="analyst", help="vai của tài khoản demo")
    parser.add_argument("--cong", type=int, default=8790, help="cổng gateway mở trên trình duyệt")
    parser.add_argument("--cong-ui", type=int, default=3002, help="cổng portal/web (next) đang chạy")
    parser.add_argument("--phut", type=int, default=120, help="JWT demo hết hạn sau số phút này (1-480)")
    parser.add_argument("--tuoi-toi-da-gio", type=int, default=IOC_SNAPSHOT_MAX_AGE_HOURS)
    parser.add_argument("--smoke", action="store_true", help="tự kiểm trên ảnh chụp giả lập rồi thoát")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.smoke:
        return smoke()
    if args.snapshot is None:
        print("FAIL thiếu --snapshot (tệp scheduler --sync-snapshot ghi)", file=sys.stderr)
        return 2
    if not 1 <= args.phut <= 480 or not 1 <= args.tuoi_toi_da_gio <= IOC_SNAPSHOT_MAX_AGE_LIMIT:
        print(f"FAIL --phut phải 1-480, --tuoi-toi-da-gio 1-{IOC_SNAPSHOT_MAX_AGE_LIMIT}", file=sys.stderr)
        return 2
    try:
        demo_ctx = run_demo(
            args.snapshot,
            role=args.vai,
            gateway_port=args.cong,
            ui_port=args.cong_ui,
            minutes=args.phut,
            max_age_hours=args.tuoi_toi_da_gio,
            cve_port=None if args.cve_feed is None else ImportedCveReadPort(args.cve_feed),
        )
        with demo_ctx as demo:
            print(
                f"READY {demo.url}  (vai {demo.role}, {demo.ioc_count} IOC, ảnh chụp {demo.generated_at})",
                flush=True,
            )
            if args.cve_feed is None:
                print(
                    "Chưa truyền --cve-feed: trang /lo-hong sẽ báo dữ liệu lỗ hổng chưa sẵn sàng.", flush=True
                )
            print(
                f"Portal web cần ở 127.0.0.1:{args.cong_ui}. Dừng: Ctrl+C, tự dừng sau {args.phut} phút.",
                flush=True,
            )
            deadline = time.monotonic() + args.phut * 60
            with contextlib.suppress(KeyboardInterrupt):
                while time.monotonic() < deadline:
                    time.sleep(1)
    except LookupUnavailable:
        print(
            f"FAIL ảnh chụp {args.snapshot} thiếu, hỏng hoặc cũ hơn {args.tuoi_toi_da_gio} giờ",
            file=sys.stderr,
        )
        return 2
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL không khởi động được demo: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print("STOPPED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
