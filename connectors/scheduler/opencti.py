"""Gọi OpenCTI qua GraphQL bằng thư viện chuẩn: đẩy bundle F02 (--publish) và đồng bộ ảnh chụp F07.

Đẩy bundle dùng mutation `stixBundlePush` (schema OpenCTI 7.261124.0, cùng cách `send_bundle_to_api` của
pycti): OpenCTI tạo một "work" cho connector rồi giao bundle cho worker nhập với update=true. Vì ID Indicator
của F02 là tất định, đẩy lại cùng IOC chỉ cập nhật object cũ, không tạo bản trùng.
"""

import hashlib
import json
import logging
import os
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

LOG = logging.getLogger(__name__)
# UUIDv4 cố định cho connector "Phong Hoa Scheduler"; không phải bí mật, đổi bằng PHONGHOA_CONNECTOR_ID.
DEFAULT_CONNECTOR_ID = "5d1f7c2e-8b4a-4e61-9f3d-2a7c6b9e0f14"
CONNECTOR_NAME = "Phong Hoa Scheduler"
TIMEOUT_SECONDS = 120
SYNC_INTERVAL_SECONDS = 3600  # ảnh chụp F07 cũ hơn 1 giờ thì đồng bộ lại

REGISTER = """
mutation Register($input: RegisterConnectorInput) { registerConnector(input: $input) { id } }
"""
PUSH = """
mutation Push($connectorId: String!, $bundle: String!) {
  stixBundlePush(connectorId: $connectorId, bundle: $bundle)
}
"""
COUNT = "query Count { indicators(first: 1) { pageInfo { globalCount } } }"


class OpenCtiError(RuntimeError):
    """Gọi OpenCTI thất bại; thông điệp không chứa URL hay token."""


STEP_ERRORS = (OpenCtiError, OSError, ValueError, KeyError, TypeError)


def _reason(exc: Exception) -> str:
    # Chỉ OpenCtiError có thông điệp do module này soạn; lỗi khác chỉ ghi tên loại.
    return str(exc) if isinstance(exc, OpenCtiError) else type(exc).__name__


class OpenCti:
    def __init__(self, url: str, token: str, *, timeout: float = TIMEOUT_SECONDS, opener: Any = None) -> None:
        parts = urlsplit(url)
        if not token or parts.scheme not in ("http", "https") or not parts.hostname or parts.username:
            raise ValueError("Cần OPENCTI_URL (http/https) và OPENCTI_TOKEN hợp lệ")
        self._endpoint = url.rstrip("/") + "/graphql"
        self._token = token
        self._timeout = timeout
        # OpenCTI nằm trong LAN/loopback: không đi qua proxy hệ thống.
        self._opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def __repr__(self) -> str:
        return "OpenCti(<redacted>)"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "OpenCti":
        values = os.environ if env is None else env
        return cls(values.get("OPENCTI_URL", "").strip(), values.get("OPENCTI_TOKEN", "").strip())

    def query(self, gql: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        body = json.dumps({"query": gql, "variables": variables or {}}).encode("utf-8")
        request = urllib.request.Request(self._endpoint, body, {"Content-Type": "application/json"})
        # Header không được chép sang URL khác nếu server chuyển hướng.
        request.add_unredirected_header("Authorization", f"Bearer {self._token}")
        try:
            with self._opener.open(request, timeout=self._timeout) as response:
                payload = json.load(response)
        except (OSError, ValueError) as exc:  # URLError/HTTPError/timeout là OSError
            raise OpenCtiError(f"Không gọi được OpenCTI ({type(exc).__name__})") from None
        if not isinstance(payload, dict):
            raise OpenCtiError("OpenCTI trả dữ liệu không hợp lệ")
        if payload.get("errors"):
            message = str((payload["errors"][0] or {}).get("message", ""))[:200]
            raise OpenCtiError(f"OpenCTI trả lỗi GraphQL: {message}")
        if not isinstance(payload.get("data"), dict):
            raise OpenCtiError("OpenCTI trả dữ liệu không hợp lệ")
        return payload["data"]


def count_indicators(client: OpenCti) -> int:
    return int(client.query(COUNT)["indicators"]["pageInfo"]["globalCount"])


def push_bundle(client: OpenCti, connector_id: str, bundle: dict[str, Any]) -> None:
    """Đăng ký connector (lặp lại không sao) rồi đẩy bundle cho worker OpenCTI nhập."""
    connector = {
        "id": connector_id,
        "name": CONNECTOR_NAME,
        "type": "EXTERNAL_IMPORT",
        "scope": ["indicator"],
        "auto": False,
        "only_contextual": False,
        "playbook_compatible": False,
    }
    client.query(REGISTER, {"input": connector})
    data = client.query(PUSH, {"connectorId": connector_id, "bundle": json.dumps(bundle, ensure_ascii=False)})
    if data.get("stixBundlePush") is not True:
        raise OpenCtiError("OpenCTI không nhận bundle")


def publish(
    bundle_path: Path,
    record: dict[str, Any],
    client: OpenCti | None,
    *,
    connector_id: str,
    dry_run: bool,
    now: datetime,
) -> str:
    """Đẩy merged-iocs.json nếu nội dung khác lần đẩy trước. `record` là state["opencti"]."""
    if not bundle_path.exists():
        return "empty"
    raw = bundle_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    bundle = json.loads(raw)
    indicators = sum(item.get("type") == "indicator" for item in bundle["objects"])
    if indicators == 0:
        return "empty"
    if record.get("published_sha256") == digest:
        return "unchanged"
    if dry_run or client is None:
        LOG.info(
            "dry-run: sẽ đẩy %s object (%s Indicator), sha256=%s", len(bundle["objects"]), indicators, digest
        )
        return "dry_run"
    push_bundle(client, connector_id, bundle)
    published_at = now.astimezone(UTC).isoformat(timespec="seconds")
    record.update(published_sha256=digest, published_at=published_at, indicators=indicators)
    LOG.info("Đã đẩy %s Indicator vào OpenCTI (worker nhập bất đồng bộ)", indicators)
    return "published"


def sync_due(path: Path, now: datetime, *, published: bool) -> bool:
    if published or not path.exists():
        return True
    return now.timestamp() - path.stat().st_mtime >= SYNC_INTERVAL_SECONDS


def run_step(
    state_dir: Path,
    state: dict[str, Any],
    now: datetime,
    *,
    client: OpenCti | None,
    publish_bundle: bool,
    dry_run: bool,
    snapshot: Path | None,
    connector_id: str,
    reliability_by_source: Mapping[str, float],
    sync: Callable[..., dict[str, int]] | None = None,
) -> dict[str, str]:
    """Sau khi thu thập: đẩy bundle rồi đồng bộ ảnh chụp F07. Lỗi chỉ ghi tên loại, không ghi token."""
    results: dict[str, str] = {}
    record = state.setdefault("opencti", {})
    if publish_bundle:
        try:
            results["opencti_publish"] = publish(
                state_dir / "bundles" / "merged-iocs.json",
                record,
                client,
                connector_id=connector_id,
                dry_run=dry_run,
                now=now,
            )
        except STEP_ERRORS as exc:
            LOG.warning("Đẩy OpenCTI lỗi: %s", _reason(exc))
            results["opencti_publish"] = "error"
    if snapshot is not None:
        results["opencti_sync"] = _sync(snapshot, now, client, dry_run, results, reliability_by_source, sync)
    return results


def _sync(snapshot, now, client, dry_run, results, reliability_by_source, sync) -> str:
    if dry_run or client is None:
        return "dry_run"
    if not sync_due(snapshot, now, published=results.get("opencti_publish") == "published"):
        return "not_due"
    if sync is None:
        from connectors.scheduler.opencti_sync import sync_snapshot as sync
    try:
        stats = sync(client.query, snapshot, reliability_by_source=reliability_by_source, now=now)
    except STEP_ERRORS as exc:
        LOG.warning("Đồng bộ ảnh chụp F07 lỗi: %s", _reason(exc))
        return "error"
    LOG.info("Ảnh chụp F07: %s", json.dumps(stats, ensure_ascii=False, sort_keys=True))
    return "ok"
