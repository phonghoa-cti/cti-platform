"""Route F07: blocklist TXT/CSV, luật Suricata/Sigma và TAXII 2.1 chỉ đọc.

Mọi route bắt buộc JWT Cloudflare Access như các API khác (vai it/analyst/admin, hoặc vai ``export`` của
service token cho firewall/SIEM), chỉ xuất TLP:CLEAR/GREEN, luôn áp allowlist và ghi nhật ký F22 mỗi lần
xuất (nếu app có ``audit_log``).
Nguồn dữ liệu: ``F07_EXPORT_SNAPSHOT_PATH`` (ảnh chụp JSON); thiếu thì trả 503 (fail-closed).
Ngưỡng điểm mặc định: ``F07_EXPORT_MIN_SCORE`` (20–100, mặc định 60); client có thể nâng/hạ trong
cùng khoảng bằng ``?min_score=``.
"""

from __future__ import annotations

import base64
import binascii
import os
import re
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, Response

from portal_api.audit_log import AuditLog
from portal_api.auth import (
    SERVICE_ROLE,
    AccessJwtVerifier,
    AuthenticationError,
    AuthenticationUnavailable,
    Principal,
)
from portal_api.export import (
    ALL_TYPES,
    BLOCKLIST_TYPES,
    DEFAULT_MIN_SCORE,
    EXPORT_NAMESPACE,
    MIN_SCORE_FLOOR,
    SIGMA_TYPES,
    SURICATA_TYPES,
    ExportItem,
    IocExportPort,
    JsonSnapshotPort,
    indicator_id,
    render_csv,
    render_sigma,
    render_suricata,
    render_txt,
    select_iocs,
    stix_indicator,
    stix_time,
)
from portal_api.ioc_lookup import AssetStorePort
from portal_api.service import ApiFailure

JWT_HEADER = "Cf-Access-Jwt-Assertion"
EXPORT_ROLES = frozenset({"it", "analyst", "admin", SERVICE_ROLE})
UNAVAILABLE = ("export_unavailable", "Dịch vụ xuất dữ liệu tạm thời không sẵn sàng")
TAXII_MEDIA = "application/taxii+json;version=2.1"
STIX_MEDIA = "application/stix+json;version=2.1"
TAXII_DISCOVERY = "/taxii2/"
TAXII_API_ROOT = "/taxii2/phonghoa/"
COLLECTION_ID = str(EXPORT_NAMESPACE)
TAXII_DEFAULT_LIMIT = 100
TAXII_MAX_LIMIT = 1000
STIX_STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z\Z")
DIGITS = re.compile(r"[0-9]{1,3}\Z")


def is_export_path(path: str) -> bool:
    return path.startswith("/api/export/") or path.startswith("/taxii2/")


def _min_score(raw: str | None, default: int) -> int:
    if raw is None:
        return default
    if not DIGITS.match(raw) or not MIN_SCORE_FLOOR <= int(raw) <= 100:
        raise ApiFailure(422, "invalid_export_query", f"min_score phải trong [{MIN_SCORE_FLOOR}, 100]")
    return int(raw)


def _single_params(request: Request, allowed: set[str], status: int = 422) -> dict[str, str]:
    params = request.query_params
    if set(params) - allowed or any(len(params.getlist(key)) != 1 for key in params):
        raise ApiFailure(status, "invalid_export_query", "Query xuất dữ liệu không hợp lệ")
    return dict(params)


def _default_min_score(env: Mapping[str, str]) -> int:
    raw = env.get("F07_EXPORT_MIN_SCORE", str(DEFAULT_MIN_SCORE))
    if not DIGITS.match(raw) or not MIN_SCORE_FLOOR <= int(raw) <= 100:
        raise ValueError(f"F07_EXPORT_MIN_SCORE phải trong [{MIN_SCORE_FLOOR}, 100]")
    return int(raw)


def _check_accept(request: Request) -> None:
    """TAXII 2.1: client phải chấp nhận application/taxii+json (bản 2.1); trái lại 406."""
    accept = request.headers.get("accept")
    if not accept:
        return
    for part in accept.split(","):
        media, *params = (piece.strip().lower() for piece in part.split(";"))
        if media in ("*/*", "application/*"):
            return
        versions = [param.split("=", 1)[1].strip() for param in params if param.startswith("version=")]
        if media == "application/taxii+json" and (not versions or "2.1" in versions):
            return
    raise ApiFailure(406, "not_acceptable", f"Chỉ hỗ trợ {TAXII_MEDIA}")


def _taxii(content: dict, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(content=content, media_type=TAXII_MEDIA, headers=headers)


def _parse_added_after(raw: str | None) -> datetime | None:
    if raw is None:
        return None
    if not STIX_STAMP.match(raw):
        raise ApiFailure(400, "invalid_export_query", "added_after phải là mốc UTC dạng STIX")
    return datetime.fromisoformat(raw).astimezone(UTC)


def _encode_next(key: tuple[str, str]) -> str:
    return base64.urlsafe_b64encode(f"{key[0]}|{key[1]}".encode("ascii")).decode("ascii")


def _decode_next(raw: str | None) -> tuple[str, str] | None:
    if raw is None:
        return None
    try:
        added, object_id = base64.urlsafe_b64decode(raw.encode("ascii")).decode("ascii").split("|")
    except (binascii.Error, UnicodeError, ValueError) as exc:
        raise ApiFailure(400, "invalid_export_query", "next không hợp lệ") from exc
    if not STIX_STAMP.match(added) or not object_id.startswith("indicator--"):
        raise ApiFailure(400, "invalid_export_query", "next không hợp lệ")
    return added, object_id


def taxii_page(
    items: list[ExportItem], *, added_after: datetime | None, after: tuple[str, str] | None, limit: int
) -> tuple[list[tuple[str, dict]], tuple[str, str] | None]:
    """Phân trang theo khóa (date_added, id): ổn định kể cả khi ảnh chụp đổi giữa hai lần gọi.

    ``date_added`` = lúc hệ thống nhận IOC hoặc nhận lần thấy mới (không phải ``modified`` = lần cuối thấy),
    nên IOC nhập muộn vẫn tới client dùng ``added_after``, và IOC được thấy lại xuất hiện như phiên bản mới.
    Trả các cặp (date_added, object).
    """
    keys = ((stix_time(item.added_at), indicator_id(item.ioc)) for item in items)
    keyed = sorted(zip(keys, items, strict=True), key=lambda pair: pair[0])
    if added_after is not None:
        keyed = [(key, item) for key, item in keyed if datetime.fromisoformat(key[0]) > added_after]
    if after is not None:
        keyed = [(key, item) for key, item in keyed if key > after]
    page = keyed[:limit]
    more = len(keyed) > limit
    return [(key[0], stix_indicator(item)) for key, item in page], (page[-1][0] if more else None)


def register_export_routes(
    app: FastAPI,
    *,
    verifier: AccessJwtVerifier,
    audit_log: AuditLog | None,
    asset_store: AssetStorePort | None,
    port: IocExportPort | None = None,
    env: Mapping[str, str] | None = None,
) -> None:
    """Gắn route F07. Cấu hình sai (ngưỡng ngoài khoảng) làm app từ chối khởi tạo."""
    env = os.environ if env is None else env
    default_min_score = _default_min_score(env)
    if port is None and env.get("F07_EXPORT_SNAPSHOT_PATH"):
        port = JsonSnapshotPort(env["F07_EXPORT_SNAPSHOT_PATH"])

    @app.middleware("http")
    async def export_headers(request: Request, call_next):
        response = await call_next(request)
        if is_export_path(request.url.path):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Vary"] = JWT_HEADER
        return response

    def require_export_role(request: Request) -> Principal:
        try:
            principal = verifier.verify(request.headers.get(JWT_HEADER))
        except AuthenticationUnavailable as exc:
            raise ApiFailure(503, *UNAVAILABLE) from exc
        except AuthenticationError as exc:
            raise ApiFailure(401, "authentication_required", "Cần xác thực hợp lệ") from exc
        if not principal.roles.intersection(EXPORT_ROLES):
            raise ApiFailure(403, "forbidden", "Tài khoản chưa được cấp quyền xuất dữ liệu")
        return principal

    def require_taxii(request: Request) -> Principal:
        principal = require_export_role(request)
        _check_accept(request)
        return principal

    # ponytail: nhớ 1 kết quả lọc mỗi tiến trình (100k IOC lọc mất vài giây, TAXII phân trang gọi lại nhiều
    # lần); khóa gồm thời điểm ảnh chụp, ngưỡng và ảnh chụp tài sản nên đổi bất kỳ thứ gì cũng lọc lại.
    memo: dict[tuple, list[ExportItem]] = {}

    def collect(types: frozenset, min_score: int) -> tuple[list[ExportItem], datetime]:
        if port is None:
            raise ApiFailure(503, *UNAVAILABLE)
        try:
            snapshot = port.snapshot()
            assets = None if asset_store is None else asset_store.snapshot()
            key = (snapshot.generated_at, min_score, assets)
            items = memo.get(key)
            if items is None:
                items = select_iocs(snapshot.records, min_score=min_score, assets=assets)
                memo.clear()
                memo[key] = items
        except Exception as exc:
            raise ApiFailure(503, *UNAVAILABLE) from exc
        return [item for item in items if item.ioc.type in types], snapshot.generated_at

    def audit(principal: Principal, action: str, target: str, detail: dict[str, Any]) -> None:
        if audit_log is not None:
            audit_log.record(principal.subject, action, target, "success", detail)

    def text_export(request, principal, fmt, media, render: Callable[[list[ExportItem]], str], types):
        params = _single_params(request, {"min_score"} | ({"type"} if fmt.startswith("blocklist") else set()))
        if fmt == "blocklist.txt" and "type" not in params:
            raise ApiFailure(422, "invalid_export_query", "Blocklist TXT cần type=ipv4|domain|url|hash")
        if "type" in params:
            if params["type"] not in BLOCKLIST_TYPES:
                raise ApiFailure(422, "invalid_export_query", "type phải là ipv4|domain|url|hash")
            types = BLOCKLIST_TYPES[params["type"]]
        min_score = _min_score(params.get("min_score"), default_min_score)
        items, generated_at = collect(types, min_score)
        body = render(items)
        detail = {"type": params.get("type", "all"), "min_score": min_score, "count": len(items)}
        audit(principal, f"export.{fmt}", f"export:{fmt}", detail)
        return Response(body, media_type=media, headers={"X-Generated-At": stix_time(generated_at)})

    export_role = Depends(require_export_role)
    taxii_role = Depends(require_taxii)
    blocklist_types = frozenset().union(*BLOCKLIST_TYPES.values())

    @app.get("/api/export/blocklist.txt")
    def blocklist_txt(request: Request, principal: Principal = export_role):
        return text_export(request, principal, "blocklist.txt", "text/plain", render_txt, blocklist_types)

    @app.get("/api/export/blocklist.csv")
    def blocklist_csv(request: Request, principal: Principal = export_role):
        return text_export(request, principal, "blocklist.csv", "text/csv", render_csv, blocklist_types)

    @app.get("/api/export/suricata.rules")
    def suricata_rules(request: Request, principal: Principal = export_role):
        return text_export(
            request, principal, "suricata.rules", "text/plain", render_suricata, SURICATA_TYPES
        )

    @app.get("/api/export/sigma.yml")
    def sigma_rules(request: Request, principal: Principal = export_role):
        def render(items: list[ExportItem]) -> str:
            return render_sigma(items, today=datetime.now(UTC).date())

        return text_export(request, principal, "sigma.yml", "application/yaml", render, SIGMA_TYPES)

    collection = {
        "id": COLLECTION_ID,
        "title": "Phong Hoa scored indicators",
        "description": "IOC TLP:CLEAR/GREEN, đã loại allowlist, điểm >= ngưỡng mặc định của máy chủ.",
        "can_read": True,
        "can_write": False,
        "media_types": [STIX_MEDIA],
    }

    @app.get(TAXII_DISCOVERY)
    def taxii_discovery(request: Request, principal: Principal = taxii_role):
        _single_params(request, set(), status=400)
        api_root = str(request.base_url).rstrip("/") + TAXII_API_ROOT
        return _taxii(
            {"title": "Phong Hoa TAXII 2.1 (read-only)", "default": api_root, "api_roots": [api_root]}
        )

    @app.get(TAXII_API_ROOT)
    def taxii_api_root(request: Request, principal: Principal = taxii_role):
        _single_params(request, set(), status=400)
        return _taxii({"title": "Phong Hoa", "versions": [TAXII_MEDIA], "max_content_length": 10_485_760})

    @app.get(TAXII_API_ROOT + "collections/")
    def taxii_collections(request: Request, principal: Principal = taxii_role):
        _single_params(request, set(), status=400)
        return _taxii({"collections": [collection]})

    @app.get(TAXII_API_ROOT + "collections/{collection_id}/")
    def taxii_collection(collection_id: str, request: Request, principal: Principal = taxii_role):
        _single_params(request, set(), status=400)
        if collection_id != COLLECTION_ID:
            raise ApiFailure(404, "not_found", "Không có collection này")
        return _taxii(collection)

    @app.get(TAXII_API_ROOT + "collections/{collection_id}/objects/")
    def taxii_objects(collection_id: str, request: Request, principal: Principal = taxii_role):
        params = _single_params(request, {"added_after", "limit", "next", "match[type]"}, status=400)
        if collection_id != COLLECTION_ID:
            raise ApiFailure(404, "not_found", "Không có collection này")
        raw_limit = params.get("limit", str(TAXII_DEFAULT_LIMIT))
        if not raw_limit.isascii() or not raw_limit.isdigit() or not 1 <= int(raw_limit) <= TAXII_MAX_LIMIT:
            raise ApiFailure(400, "invalid_export_query", f"limit phải trong [1, {TAXII_MAX_LIMIT}]")
        added_after = _parse_added_after(params.get("added_after"))
        after = _decode_next(params.get("next"))
        types = {value.strip() for value in params.get("match[type]", "indicator").split(",")}
        items, _ = collect(ALL_TYPES, default_min_score) if "indicator" in types else ([], None)
        page, next_key = taxii_page(items, added_after=added_after, after=after, limit=int(raw_limit))
        envelope: dict[str, Any] = {"more": next_key is not None}
        headers: dict[str, str] = {}
        if next_key is not None:
            envelope["next"] = _encode_next(next_key)
        if page:
            envelope["objects"] = [obj for _, obj in page]
            headers["X-TAXII-Date-Added-First"] = page[0][0]
            headers["X-TAXII-Date-Added-Last"] = page[-1][0]
        detail = {"count": len(page), "added_after": params.get("added_after"), "more": envelope["more"]}
        audit(principal, "export.taxii", f"taxii:{COLLECTION_ID}", detail)
        return _taxii(envelope, headers)
