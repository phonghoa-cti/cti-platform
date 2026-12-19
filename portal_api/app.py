"""FastAPI factory cho API duyệt W05, tra cứu IOC W02 và đọc CVE W03."""

from __future__ import annotations

import json
import re
from dataclasses import asdict
from datetime import timedelta
from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import ValidationError

from portal_api.assets import (
    AssetConflict,
    AssetExists,
    AssetNotFound,
    AssetStore,
    AssetsUnavailable,
    InvalidAsset,
)
from portal_api.audit_log import AuditLog
from portal_api.auth import (
    AccessJwtVerifier,
    AuthenticationError,
    AuthenticationUnavailable,
    Principal,
)
from portal_api.cves import (
    CveReadPort,
    CveReadService,
    CveSnapshotChanged,
    CvesUnavailable,
    CveTechnologyNotFound,
    InvalidCveQuery,
    parse_cve_query,
)
from portal_api.cves_status import (
    CveStatusService,
    CveStatusStore,
    InvalidStatusRequest,
    StatusContextChanged,
    StatusRelationNotFound,
    StatusSnapshotChanged,
    StatusUnavailable,
    StatusVersionConflict,
    validate_status_request_body,
)
from portal_api.cves_status_view import (
    CveStatusSnapshotChanged,
    CveStatusTechnologyNotFound,
    CveStatusViewService,
    CveStatusViewUnavailable,
    InvalidCveStatusQuery,
    parse_cve_status_query,
)
from portal_api.dashboard import register_dashboard_routes
from portal_api.dissemination import DisseminationStore
from portal_api.enrichment_api import register_enrichment_routes
from portal_api.export_api import register_export_routes
from portal_api.governance_api import is_governance_path, register_governance_routes
from portal_api.ioc_lookup import (
    InvalidIoc,
    IocLookupPort,
    LookupService,
    LookupUnavailable,
    PrivateIoc,
)
from portal_api.pir import PirStore, score_cves
from portal_api.reports_api import is_reports_path, register_report_routes
from portal_api.schemas import (
    JSON_SAFE_INTEGER,
    SQLITE_MAX_INTEGER,
    AssetCreateRequest,
    AssetPage,
    AssetUpdateRequest,
    AssetView,
    DecisionRequest,
    DecisionRequestV1,
    DecisionResponse,
    DecisionResponseV1,
    DraftDetail,
    DraftDetailV1,
    DraftPage,
    DraftPageV1,
    IocLookupResponse,
    SelectionSaveRequest,
    SelectionView,
    TechnologyCreateRequest,
    TechnologyPage,
    TechnologyUpdateRequest,
    TechnologyView,
)
from portal_api.senders import MessageSender
from portal_api.service import ApiFailure, ReviewService
from portal_api.settings import Settings
from portal_api.snapshot_lookup import SnapshotLookupPort
from portal_api.technologies import (
    InvalidTechnology,
    TechnologiesUnavailable,
    TechnologyConflict,
    TechnologyExists,
    TechnologyNotFound,
    TechnologyStore,
)

JWT_HEADER = "Cf-Access-Jwt-Assertion"
# Nguồn /api/ioc cho nhãn trang tra cứu: "snapshot" (ảnh chụp F07 từ OpenCTI), "fixture" (nguồn khác).
DATA_SOURCE_HEADER = "X-Phonghoa-Data-Source"
ALLOWED_ROLES = {"analyst", "admin"}
LOOKUP_ROLES = {"it", "analyst", "admin"}
POSITIVE_INTEGER = re.compile(r"[1-9][0-9]*\Z")
V1_BODY_LIMIT = 65_536
ASSET_BODY_LIMIT = 8_192
STATUS_BODY_LIMIT = 16_384


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def _is_review_path(path: str) -> bool:
    return path.startswith("/api/drafts") or path.startswith("/api/v1/drafts")


def _is_lookup_path(path: str) -> bool:
    return path == "/api/ioc"


def _is_cves_path(path: str) -> bool:
    return path == "/api/cves" or path.startswith("/api/cves/")


def _is_assets_path(path: str) -> bool:
    return path == "/api/assets" or path.startswith("/api/assets/")


def _parse_positive_integer(value: str, label: str, *, maximum: int = SQLITE_MAX_INTEGER) -> int:
    if not isinstance(value, str) or not POSITIVE_INTEGER.fullmatch(value):
        raise ApiFailure(422, "invalid_request", f"{label} không hợp lệ")
    if len(value) > len(str(maximum)):
        raise ApiFailure(422, "invalid_request", f"{label} không hợp lệ")
    parsed = int(value)
    if parsed > maximum:
        raise ApiFailure(422, "invalid_request", f"{label} không hợp lệ")
    return parsed


def _parse_asset_positive_integer(value: str) -> int:
    try:
        return _parse_positive_integer(value, "asset", maximum=JSON_SAFE_INTEGER)
    except ApiFailure as exc:
        raise ApiFailure(422, "invalid_asset", "Tài sản không hợp lệ") from exc


def _parse_technology_positive_integer(value: str) -> int:
    try:
        return _parse_positive_integer(value, "technology", maximum=JSON_SAFE_INTEGER)
    except ApiFailure as exc:
        raise ApiFailure(422, "invalid_technology", "Công nghệ không hợp lệ") from exc


def _parse_list_query(request: Request, *, maximum: int = SQLITE_MAX_INTEGER) -> tuple[int, int | None]:
    allowed = {"limit", "before_id"}
    if set(request.query_params) - allowed:
        raise ApiFailure(422, "invalid_request", "Query không hợp lệ")
    for key in allowed:
        if len(request.query_params.getlist(key)) > 1:
            raise ApiFailure(422, "invalid_request", "Query không hợp lệ")
    raw_limit = request.query_params.get("limit", "20")
    limit = _parse_positive_integer(raw_limit, "limit", maximum=maximum)
    if limit > 100:
        raise ApiFailure(422, "invalid_request", "limit không hợp lệ")
    raw_before = request.query_params.get("before_id")
    before_id = (
        _parse_positive_integer(raw_before, "before_id", maximum=maximum) if raw_before is not None else None
    )
    return limit, before_id


def _require_json(request: Request) -> None:
    content_type = request.headers.get("content-type")
    if not content_type:
        raise ApiFailure(415, "unsupported_media_type", "Chỉ nhận application/json")
    parts = [part.strip() for part in content_type.split(";")]
    if parts[0].lower() != "application/json":
        raise ApiFailure(415, "unsupported_media_type", "Chỉ nhận application/json")
    if len(parts) > 2 or (len(parts) == 2 and parts[1].lower() != "charset=utf-8"):
        raise ApiFailure(415, "unsupported_media_type", "Chỉ nhận application/json")


def _require_origin(request: Request, settings: Settings) -> None:
    if request.headers.get("origin") != settings.portal_origin:
        raise ApiFailure(403, "forbidden", "Origin không được phép")


async def _read_limited_json(request: Request, limit: int) -> Any:
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            raise ApiFailure(413, "request_too_large", "Nội dung yêu cầu quá lớn")
        chunks.append(chunk)
    return json.loads(b"".join(chunks))


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate json key")
        result[key] = value
    return result


async def _read_status_json(request: Request) -> dict[str, object]:
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > STATUS_BODY_LIMIT:
            raise ApiFailure(413, "request_too_large", "Nội dung yêu cầu quá lớn")
        chunks.append(chunk)
    value = json.loads(b"".join(chunks), object_pairs_hook=_reject_duplicate_keys)
    if not isinstance(value, dict):
        raise ValueError("status body must be object")
    return value


async def _read_v1_json(request: Request) -> Any:
    return await _read_limited_json(request, V1_BODY_LIMIT)


def _parse_pir_flag(request: Request) -> bool:
    """``pir=true`` bật sắp xếp theo PIR; mặc định giữ nguyên hành vi W03."""
    raw = request.query_params.get("pir")
    if raw is not None and raw not in {"true", "false"}:
        raise ApiFailure(422, "invalid_cve_query", "Query lỗ hổng không hợp lệ")
    return raw == "true"


def _apply_pir(result: dict[str, object], pir_store: PirStore | None) -> dict[str, object]:
    """Sắp lại trang hiện tại theo hồ sơ PIR; chưa có hồ sơ thì trả nguyên kết quả."""
    profile = None if pir_store is None else pir_store.get()
    if profile is None:
        return {**result, "pir_applied": False}
    return {**result, "items": score_cves(result["items"], profile), "pir_applied": True}


def create_app(
    settings: Settings,
    store: Any,
    *,
    verifier: AccessJwtVerifier | None = None,
    lookup_port: IocLookupPort | None = None,
    asset_store: AssetStore | None = None,
    technology_store: TechnologyStore | None = None,
    cve_port: CveReadPort | None = None,
    cve_status_store: CveStatusStore | None = None,
    cve_status_view_clock: Any | None = None,
    dissemination_store: DisseminationStore | None = None,
    message_senders: dict[str, MessageSender] | None = None,
    report_tenant_name: str = "Doanh nghiệp",
    report_clock: Any | None = None,
    audit_log: AuditLog | None = None,
    pir_store: PirStore | None = None,
) -> FastAPI:
    """Tạo app; cấu hình đã được Settings kiểm fail-closed trước đó."""

    if settings.cve_feed_path is not None:
        from portal_api.feeds.import_cves import ImportedCveReadPort

        if cve_port is not None:
            raise ValueError("CVE provider configured twice")
        cve_port = ImportedCveReadPort(settings.cve_feed_path)
    if settings.ioc_snapshot_path is not None:
        if lookup_port is not None:
            raise ValueError("IOC lookup provider configured twice")
        lookup_port = SnapshotLookupPort(
            settings.ioc_snapshot_path, max_age=timedelta(hours=settings.ioc_snapshot_max_age_hours)
        )
    data_source = None if lookup_port is None else "fixture"
    if isinstance(lookup_port, SnapshotLookupPort):
        data_source = "snapshot"
    app = FastAPI(title="Phong Hỏa W05 API", version="0.1.0")
    jwt_verifier = verifier or AccessJwtVerifier(settings)
    service = ReviewService(settings, store)
    lookup_service = LookupService(lookup_port, asset_store=asset_store)
    cve_service = (
        None if cve_port is None or technology_store is None else CveReadService(cve_port, technology_store)
    )
    cve_status_service = (
        None if cve_port is None or cve_status_store is None else CveStatusService(cve_port, cve_status_store)
    )
    cve_status_view_service = (
        None
        if (
            cve_port is None
            or cve_status_store is None
            or technology_store is None
            or cve_status_store.path.resolve() != technology_store.path.resolve()
        )
        else CveStatusViewService(cve_port, cve_status_store, clock=cve_status_view_clock)
    )

    @app.middleware("http")
    async def review_headers(request: Request, call_next):
        response = await call_next(request)
        if (
            _is_review_path(request.url.path)
            or _is_lookup_path(request.url.path)
            or _is_cves_path(request.url.path)
            or _is_assets_path(request.url.path)
            or is_reports_path(request.url.path)
            or is_governance_path(request.url.path)
        ):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Vary"] = JWT_HEADER
        if data_source is not None and _is_lookup_path(request.url.path) and response.status_code == 200:
            response.headers[DATA_SOURCE_HEADER] = data_source
        return response

    @app.exception_handler(ApiFailure)
    async def api_failure_handler(_request: Request, exc: ApiFailure):
        return _error(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request: Request, _exc: RequestValidationError):
        return _error(422, "invalid_request", "Yêu cầu không hợp lệ")

    @app.exception_handler(Exception)
    async def unexpected_handler(request: Request, _exc: Exception):
        if _is_lookup_path(request.url.path):
            response = _error(
                503,
                "lookup_unavailable",
                "Dịch vụ tra cứu tạm thời không sẵn sàng",
            )
            response.headers["Cache-Control"] = "no-store"
            response.headers["Vary"] = JWT_HEADER
            return response
        if _is_assets_path(request.url.path):
            response = _error(503, "assets_unavailable", "Dịch vụ tài sản tạm thời không sẵn sàng")
            response.headers["Cache-Control"] = "no-store"
            response.headers["Vary"] = JWT_HEADER
            return response
        if _is_cves_path(request.url.path):
            response = _error(503, "cves_unavailable", "Dịch vụ lỗ hổng tạm thời không sẵn sàng")
            response.headers["Cache-Control"] = "no-store"
            response.headers["Vary"] = JWT_HEADER
            return response
        if _is_review_path(request.url.path):
            response = _error(503, "review_unavailable", "Dịch vụ duyệt tạm thời không sẵn sàng")
            response.headers["Cache-Control"] = "no-store"
            response.headers["Vary"] = JWT_HEADER
            return response
        return _error(500, "internal_error", "Lỗi nội bộ")

    def require_review_role(request: Request) -> Principal:
        token = request.headers.get(JWT_HEADER)
        try:
            principal = jwt_verifier.verify(token)
        except AuthenticationUnavailable as exc:
            raise ApiFailure(503, "review_unavailable", "Dịch vụ xác thực tạm thời không sẵn sàng") from exc
        except AuthenticationError as exc:
            raise ApiFailure(401, "authentication_required", "Cần xác thực hợp lệ") from exc
        if not principal.roles.intersection(ALLOWED_ROLES):
            raise ApiFailure(403, "forbidden", "Tài khoản chưa được cấp quyền duyệt")
        return principal

    def require_lookup_role(request: Request) -> Principal:
        token = request.headers.get(JWT_HEADER)
        try:
            principal = jwt_verifier.verify(token)
        except AuthenticationUnavailable as exc:
            raise ApiFailure(
                503,
                "lookup_unavailable",
                "Dịch vụ tra cứu tạm thời không sẵn sàng",
            ) from exc
        except AuthenticationError as exc:
            raise ApiFailure(401, "authentication_required", "Cần xác thực hợp lệ") from exc
        if not principal.roles.intersection(LOOKUP_ROLES):
            raise ApiFailure(
                403,
                "forbidden",
                "Tài khoản chưa được cấp quyền tra cứu IOC",
            )
        return principal

    def require_assets_role(request: Request) -> Principal:
        token = request.headers.get(JWT_HEADER)
        try:
            principal = jwt_verifier.verify(token)
        except AuthenticationUnavailable as exc:
            raise ApiFailure(
                503,
                "assets_unavailable",
                "Dịch vụ tài sản tạm thời không sẵn sàng",
            ) from exc
        except AuthenticationError as exc:
            raise ApiFailure(401, "authentication_required", "Cần xác thực hợp lệ") from exc
        if not principal.roles.intersection(LOOKUP_ROLES):
            raise ApiFailure(403, "forbidden", "Tài khoản chưa được cấp quyền quản lý tài sản")
        return principal

    def require_cves_role(request: Request) -> Principal:
        token = request.headers.get(JWT_HEADER)
        try:
            principal = jwt_verifier.verify(token)
        except AuthenticationUnavailable as exc:
            raise ApiFailure(
                503,
                "cves_unavailable",
                "Dịch vụ lỗ hổng tạm thời không sẵn sàng",
            ) from exc
        except AuthenticationError as exc:
            raise ApiFailure(401, "authentication_required", "Cần xác thực hợp lệ") from exc
        if not principal.roles.intersection(LOOKUP_ROLES | {"leader"}):
            raise ApiFailure(403, "forbidden", "Tài khoản chưa được cấp quyền xem lỗ hổng")
        return principal

    def require_status_role(request: Request) -> Principal:
        token = request.headers.get(JWT_HEADER)
        try:
            principal = jwt_verifier.verify(token)
        except AuthenticationUnavailable as exc:
            raise ApiFailure(503, "status_unavailable", "Dịch vụ trạng thái tạm thời không sẵn sàng") from exc
        except AuthenticationError as exc:
            raise ApiFailure(401, "authentication_required", "Cần xác thực hợp lệ") from exc
        if not principal.roles.intersection(LOOKUP_ROLES):
            raise ApiFailure(403, "forbidden", "Tài khoản chưa được cấp quyền ghi trạng thái")
        return principal

    def configured_asset_store() -> AssetStore:
        if asset_store is None:
            raise ApiFailure(503, "assets_unavailable", "Dịch vụ tài sản tạm thời không sẵn sàng")
        return asset_store

    def configured_technology_store() -> TechnologyStore:
        if technology_store is None:
            raise ApiFailure(503, "assets_unavailable", "Dịch vụ tài sản tạm thời không sẵn sàng")
        return technology_store

    def asset_failure(exc: Exception) -> ApiFailure:
        if isinstance(exc, InvalidAsset):
            return ApiFailure(422, "invalid_asset", "Tài sản không hợp lệ")
        if isinstance(exc, AssetExists):
            return ApiFailure(409, "asset_exists", "Tài sản đã tồn tại")
        if isinstance(exc, AssetNotFound):
            return ApiFailure(404, "asset_not_found", "Không tìm thấy tài sản")
        if isinstance(exc, AssetConflict):
            return ApiFailure(409, "asset_conflict", "Tài sản đã thay đổi")
        if isinstance(exc, AssetsUnavailable):
            return ApiFailure(503, "assets_unavailable", "Dịch vụ tài sản tạm thời không sẵn sàng")
        raise exc

    def as_asset_view(item) -> AssetView:
        return AssetView.model_validate(asdict(item))

    def technology_failure(exc: Exception) -> ApiFailure:
        if isinstance(exc, InvalidTechnology):
            return ApiFailure(422, "invalid_technology", "Công nghệ không hợp lệ")
        if isinstance(exc, TechnologyExists):
            return ApiFailure(409, "technology_exists", "Công nghệ đã tồn tại")
        if isinstance(exc, TechnologyNotFound):
            return ApiFailure(404, "technology_not_found", "Không tìm thấy công nghệ")
        if isinstance(exc, TechnologyConflict):
            return ApiFailure(409, "technology_conflict", "Công nghệ đã thay đổi")
        if isinstance(exc, TechnologiesUnavailable):
            return ApiFailure(503, "assets_unavailable", "Dịch vụ tài sản tạm thời không sẵn sàng")
        raise exc

    def as_technology_view(item) -> TechnologyView:
        return TechnologyView.model_validate(asdict(item))

    def status_failure(exc: Exception, *, put: bool = False) -> ApiFailure:
        if isinstance(exc, InvalidStatusRequest):
            return ApiFailure(422, "invalid_status_request", "Yêu cầu trạng thái không hợp lệ")
        if isinstance(exc, StatusRelationNotFound):
            code = "status_context_changed" if put else "status_relation_not_found"
            return ApiFailure(
                409 if put else 404,
                code,
                "Quan hệ trạng thái đã thay đổi" if put else "Không tìm thấy quan hệ trạng thái",
            )
        if isinstance(exc, StatusContextChanged):
            return ApiFailure(409, "status_context_changed", "Ngữ cảnh trạng thái đã thay đổi")
        if isinstance(exc, StatusVersionConflict):
            return ApiFailure(409, "status_version_conflict", "Phiên bản trạng thái đã thay đổi")
        if isinstance(exc, StatusSnapshotChanged):
            return ApiFailure(409, "status_snapshot_changed", "Lịch sử trạng thái đã thay đổi")
        if isinstance(exc, StatusUnavailable):
            return ApiFailure(503, "status_unavailable", "Dịch vụ trạng thái tạm thời không sẵn sàng")
        raise exc

    @app.get("/api/ioc", response_model=IocLookupResponse)
    def lookup_ioc(
        request: Request,
        principal: Principal = Depends(require_lookup_role),  # noqa: B008
    ):
        if set(request.query_params) != {"value"} or len(request.query_params.getlist("value")) != 1:
            raise ApiFailure(422, "invalid_ioc", "IOC không hợp lệ")
        raw = request.query_params["value"]
        try:
            return lookup_service.lookup(raw, principal.roles)
        except PrivateIoc as exc:
            raise ApiFailure(422, "private_ip", "IP nội bộ không thể tra cứu") from exc
        except InvalidIoc as exc:
            raise ApiFailure(422, "invalid_ioc", "IOC không hợp lệ") from exc
        except LookupUnavailable as exc:
            raise ApiFailure(
                503,
                "lookup_unavailable",
                "Dịch vụ tra cứu tạm thời không sẵn sàng",
            ) from exc

    @app.get("/api/cves")
    def list_cves(
        request: Request,
        principal: Principal = Depends(require_cves_role),  # noqa: B008
    ):
        view = "detail" if principal.roles.intersection(LOOKUP_ROLES) else "summary"
        try:
            query = parse_cve_query(request, view)
        except InvalidCveQuery as exc:
            raise ApiFailure(422, "invalid_cve_query", "Query lỗ hổng không hợp lệ") from exc
        if view == "summary" and query.asset_id is not None:
            raise ApiFailure(403, "forbidden", "Tài khoản chưa được cấp quyền lọc tài sản")
        use_pir = _parse_pir_flag(request)
        if cve_service is None:
            raise ApiFailure(503, "cves_unavailable", "Dịch vụ lỗ hổng tạm thời không sẵn sàng")
        try:
            result = cve_service.read(query, view)
            return _apply_pir(result, pir_store) if use_pir else result
        except InvalidCveQuery as exc:
            raise ApiFailure(422, "invalid_cve_query", "Query lỗ hổng không hợp lệ") from exc
        except CveTechnologyNotFound as exc:
            raise ApiFailure(404, "technology_not_found", "Không tìm thấy công nghệ") from exc
        except CveSnapshotChanged as exc:
            raise ApiFailure(409, "cve_snapshot_changed", "Dữ liệu lỗ hổng đã thay đổi") from exc
        except CvesUnavailable as exc:
            raise ApiFailure(503, "cves_unavailable", "Dịch vụ lỗ hổng tạm thời không sẵn sàng") from exc

    @app.get("/api/cves/status-view")
    def list_cves_status_view(
        request: Request,
        principal: Principal = Depends(require_cves_role),  # noqa: B008
    ):
        view = "detail" if principal.roles.intersection(LOOKUP_ROLES) else "summary"
        if view == "summary" and ("asset_id" in request.query_params or "status" in request.query_params):
            raise ApiFailure(403, "forbidden", "Tài khoản chưa được cấp quyền lọc trạng thái")
        try:
            query = parse_cve_status_query(request, view)
            if cve_status_view_service is None:
                raise CveStatusViewUnavailable("status view not configured")
            return cve_status_view_service.read(query, view)
        except InvalidCveStatusQuery as exc:
            raise ApiFailure(
                422, "invalid_cve_status_query", "Query trạng thái lỗ hổng không hợp lệ"
            ) from exc
        except CveStatusTechnologyNotFound as exc:
            raise ApiFailure(404, "technology_not_found", "Không tìm thấy công nghệ") from exc
        except CveStatusSnapshotChanged as exc:
            raise ApiFailure(409, "status_snapshot_changed", "Dữ liệu trạng thái đã thay đổi") from exc
        except CveStatusViewUnavailable as exc:
            raise ApiFailure(503, "cves_unavailable", "Dịch vụ lỗ hổng tạm thời không sẵn sàng") from exc

    @app.get("/api/cves/{cve_id}/technologies/{technology_id}/status")
    def get_cve_status(
        request: Request,
        cve_id: str,
        technology_id: str,
        _principal: Principal = Depends(require_status_role),  # noqa: B008
    ):
        if request.url.query and len(request.url.query.encode("utf-8")) > 4096:
            raise ApiFailure(422, "invalid_status_request", "Yêu cầu trạng thái không hợp lệ")
        if request.query_params:
            raise ApiFailure(422, "invalid_status_request", "Yêu cầu trạng thái không hợp lệ")
        try:
            parsed_id = _parse_positive_integer(technology_id, "technology", maximum=JSON_SAFE_INTEGER)
            if cve_status_service is None:
                raise StatusUnavailable("status not configured")
            context = cve_status_service.context(cve_id, parsed_id)
            return cve_status_store.get(cve_id, parsed_id, context)
        except ApiFailure as exc:
            if exc.code == "invalid_request":
                raise ApiFailure(422, "invalid_status_request", "Yêu cầu trạng thái không hợp lệ") from exc
            raise
        except Exception as exc:
            raise status_failure(exc) from exc

    @app.put("/api/cves/{cve_id}/technologies/{technology_id}/status")
    async def put_cve_status(
        request: Request,
        cve_id: str,
        technology_id: str,
        principal: Principal = Depends(require_status_role),  # noqa: B008
    ):
        _require_origin(request, settings)
        _require_json(request)
        try:
            parsed_id = _parse_positive_integer(technology_id, "technology", maximum=JSON_SAFE_INTEGER)
            if request.query_params:
                raise InvalidStatusRequest("query not allowed")
            body = await _read_status_json(request)
            if set(body) != {
                "status",
                "note",
                "expected_status_version",
                "expected_technology_record_version",
                "expected_dataset_id",
            }:
                raise InvalidStatusRequest("invalid body keys")
            (
                requested_status,
                requested_note,
                expected_status_version,
                expected_technology_version,
                expected_dataset_id,
            ) = validate_status_request_body(body)
            if cve_status_service is None:
                raise StatusUnavailable("status not configured")
            context = cve_status_service.context(cve_id, parsed_id)
            if (
                expected_technology_version != context["technology_record_version"]
                or expected_dataset_id != context["dataset_id"]
            ):
                raise StatusContextChanged("expected context changed")
            result, _audit_id = cve_status_store.put(
                cve_id,
                parsed_id,
                context,
                requested_status,
                requested_note,
                expected_status_version,
                principal.subject,
            )
            return result
        except ApiFailure:
            raise
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
            if isinstance(exc, (InvalidStatusRequest, StatusContextChanged)):
                raise status_failure(exc, put=True) from exc
            raise ApiFailure(422, "invalid_status_request", "Yêu cầu trạng thái không hợp lệ") from exc
        except Exception as exc:
            raise status_failure(exc, put=True) from exc

    @app.get("/api/cves/{cve_id}/technologies/{technology_id}/status-history")
    def get_cve_status_history(
        request: Request,
        cve_id: str,
        technology_id: str,
        principal: Principal = Depends(require_status_role),  # noqa: B008
    ):
        try:
            if len(request.url.query.encode("utf-8")) > 4096 or set(request.query_params) - {
                "limit",
                "cursor",
            }:
                raise InvalidStatusRequest("invalid history query")
            if any(len(request.query_params.getlist(key)) > 1 for key in ("limit", "cursor")):
                raise InvalidStatusRequest("duplicate history query")
            parsed_id = _parse_positive_integer(technology_id, "technology", maximum=JSON_SAFE_INTEGER)
            raw_limit = request.query_params.get("limit", "25")
            if not re.fullmatch(r"[1-9][0-9]*", raw_limit):
                raise InvalidStatusRequest("invalid limit")
            limit = int(raw_limit)
            if not 1 <= limit <= 100:
                raise InvalidStatusRequest("invalid limit")
            if cve_status_service is None:
                raise StatusUnavailable("status not configured")
            context = cve_status_service.context(cve_id, parsed_id)
            role_key = ",".join(sorted(principal.roles.intersection(LOOKUP_ROLES)))
            return cve_status_store.history(
                cve_id, parsed_id, context, limit, request.query_params.get("cursor"), role_key
            )
        except ApiFailure as exc:
            if exc.code == "invalid_request":
                raise ApiFailure(422, "invalid_status_request", "Yêu cầu trạng thái không hợp lệ") from exc
            raise
        except Exception as exc:
            raise status_failure(exc) from exc

    @app.get("/api/assets/technologies", response_model=TechnologyPage)
    def list_technologies(
        request: Request,
        _principal: Principal = Depends(require_assets_role),  # noqa: B008
    ):
        if request.query_params:
            raise ApiFailure(422, "invalid_technology", "Query công nghệ không hợp lệ")
        store = configured_technology_store()
        try:
            return TechnologyPage(items=[as_technology_view(item) for item in store.list()])
        except Exception as exc:
            raise technology_failure(exc) from exc

    @app.post("/api/assets/technologies", response_model=TechnologyView, status_code=201)
    async def create_technology(
        request: Request,
        principal: Principal = Depends(require_assets_role),  # noqa: B008
    ):
        _require_origin(request, settings)
        _require_json(request)
        try:
            body = TechnologyCreateRequest.model_validate(await _read_limited_json(request, ASSET_BODY_LIMIT))
            store = configured_technology_store()
            return as_technology_view(
                store.create(
                    body.vendor,
                    body.product,
                    body.software_version,
                    body.note,
                    principal.subject,
                )
            )
        except ApiFailure:
            raise
        except (json.JSONDecodeError, UnicodeDecodeError, ValidationError, TypeError, ValueError) as exc:
            if isinstance(exc, InvalidTechnology):
                raise technology_failure(exc) from exc
            raise ApiFailure(422, "invalid_technology", "Công nghệ không hợp lệ") from exc
        except Exception as exc:
            raise technology_failure(exc) from exc

    @app.put("/api/assets/technologies/{technology_id}", response_model=TechnologyView)
    async def update_technology(
        request: Request,
        technology_id: str,
        principal: Principal = Depends(require_assets_role),  # noqa: B008
    ):
        _require_origin(request, settings)
        parsed_id = _parse_technology_positive_integer(technology_id)
        _require_json(request)
        try:
            body = TechnologyUpdateRequest.model_validate(await _read_limited_json(request, ASSET_BODY_LIMIT))
            store = configured_technology_store()
            return as_technology_view(
                store.update(
                    parsed_id,
                    body.vendor,
                    body.product,
                    body.software_version,
                    body.note,
                    body.expected_version,
                    principal.subject,
                )
            )
        except ApiFailure:
            raise
        except (json.JSONDecodeError, UnicodeDecodeError, ValidationError, TypeError, ValueError) as exc:
            if isinstance(exc, InvalidTechnology):
                raise technology_failure(exc) from exc
            raise ApiFailure(422, "invalid_technology", "Công nghệ không hợp lệ") from exc
        except Exception as exc:
            raise technology_failure(exc) from exc

    @app.delete("/api/assets/technologies/{technology_id}", status_code=204)
    def delete_technology(
        request: Request,
        technology_id: str,
        principal: Principal = Depends(require_assets_role),  # noqa: B008
    ):
        _require_origin(request, settings)
        parsed_id = _parse_technology_positive_integer(technology_id)
        if (
            set(request.query_params) != {"expected_version"}
            or len(request.query_params.getlist("expected_version")) != 1
        ):
            raise ApiFailure(422, "invalid_technology", "Query công nghệ không hợp lệ")
        expected_version = _parse_technology_positive_integer(request.query_params["expected_version"])
        store = configured_technology_store()
        try:
            store.delete(parsed_id, expected_version, principal.subject)
        except Exception as exc:
            raise technology_failure(exc) from exc
        return Response(status_code=204)

    @app.get("/api/assets", response_model=AssetPage)
    def list_assets(
        request: Request,
        _principal: Principal = Depends(require_assets_role),  # noqa: B008
    ):
        store = configured_asset_store()
        if set(request.query_params) - {"type"} or len(request.query_params.getlist("type")) > 1:
            raise ApiFailure(422, "invalid_asset", "Query tài sản không hợp lệ")
        asset_type = request.query_params.get("type")
        if asset_type is not None and asset_type not in {"domain", "ip_range"}:
            raise ApiFailure(422, "invalid_asset", "Query tài sản không hợp lệ")
        try:
            return AssetPage(items=[as_asset_view(item) for item in store.list(asset_type)])
        except Exception as exc:
            raise asset_failure(exc) from exc

    @app.post("/api/assets", response_model=AssetView, status_code=201)
    async def create_asset(
        request: Request,
        principal: Principal = Depends(require_assets_role),  # noqa: B008
    ):
        store = configured_asset_store()
        _require_origin(request, settings)
        _require_json(request)
        try:
            body = AssetCreateRequest.model_validate(await _read_limited_json(request, ASSET_BODY_LIMIT))
            return as_asset_view(store.create(body.type, body.value, body.note, principal.subject))
        except ApiFailure:
            raise
        except (json.JSONDecodeError, UnicodeDecodeError, ValidationError, TypeError, ValueError) as exc:
            if isinstance(exc, InvalidAsset):
                raise asset_failure(exc) from exc
            raise ApiFailure(422, "invalid_asset", "Tài sản không hợp lệ") from exc
        except Exception as exc:
            raise asset_failure(exc) from exc

    @app.put("/api/assets/{asset_id}", response_model=AssetView)
    async def update_asset(
        request: Request,
        asset_id: str,
        principal: Principal = Depends(require_assets_role),  # noqa: B008
    ):
        store = configured_asset_store()
        parsed_id = _parse_asset_positive_integer(asset_id)
        _require_origin(request, settings)
        _require_json(request)
        try:
            body = AssetUpdateRequest.model_validate(await _read_limited_json(request, ASSET_BODY_LIMIT))
            return as_asset_view(
                store.update(
                    parsed_id,
                    body.type,
                    body.value,
                    body.note,
                    body.expected_version,
                    principal.subject,
                )
            )
        except ApiFailure:
            raise
        except (json.JSONDecodeError, UnicodeDecodeError, ValidationError, TypeError, ValueError) as exc:
            if isinstance(exc, InvalidAsset):
                raise asset_failure(exc) from exc
            raise ApiFailure(422, "invalid_asset", "Tài sản không hợp lệ") from exc
        except Exception as exc:
            raise asset_failure(exc) from exc

    @app.delete("/api/assets/{asset_id}", status_code=204)
    def delete_asset(
        request: Request,
        asset_id: str,
        principal: Principal = Depends(require_assets_role),  # noqa: B008
    ):
        store = configured_asset_store()
        parsed_id = _parse_asset_positive_integer(asset_id)
        _require_origin(request, settings)
        if (
            set(request.query_params) != {"expected_version"}
            or len(request.query_params.getlist("expected_version")) != 1
        ):
            raise ApiFailure(422, "invalid_asset", "Query tài sản không hợp lệ")
        expected_version = _parse_asset_positive_integer(request.query_params["expected_version"])
        try:
            store.delete(parsed_id, expected_version, principal.subject)
        except Exception as exc:
            raise asset_failure(exc) from exc
        return Response(status_code=204)

    @app.get("/api/drafts", response_model=DraftPage)
    def list_drafts(
        request: Request,
        _principal: Principal = Depends(require_review_role),  # noqa: B008
    ):
        limit, before_id = _parse_list_query(request)
        return service.list(limit=limit, before_id=before_id)

    @app.get("/api/drafts/{draft_id}", response_model=DraftDetail)
    def get_draft(
        draft_id: str,
        _principal: Principal = Depends(require_review_role),  # noqa: B008
    ):
        return service.detail(_parse_positive_integer(draft_id, "draft_id"))

    @app.post(
        "/api/drafts/{draft_id}/decision",
        response_model=DecisionResponse,
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/DecisionRequest"}}},
            }
        },
    )
    async def decide_draft(
        request: Request,
        draft_id: str,
        principal: Principal = Depends(require_review_role),  # noqa: B008
    ):
        parsed_id = _parse_positive_integer(draft_id, "draft_id")
        _require_origin(request, settings)
        _require_json(request)
        try:
            raw = await request.json()
            body = DecisionRequest.model_validate(raw)
        except (json.JSONDecodeError, UnicodeDecodeError, ValidationError, TypeError, ValueError) as exc:
            raise ApiFailure(422, "invalid_request", "Yêu cầu không hợp lệ") from exc
        return service.decide(parsed_id, principal, body)

    @app.get("/api/v1/drafts", response_model=DraftPageV1)
    def list_drafts_v1(
        request: Request,
        _principal: Principal = Depends(require_review_role),  # noqa: B008
    ):
        limit, before_id = _parse_list_query(request, maximum=JSON_SAFE_INTEGER)
        return service.list_v1(limit=limit, before_id=before_id)

    @app.get("/api/v1/drafts/{draft_id}", response_model=DraftDetailV1)
    def get_draft_v1(
        draft_id: str,
        _principal: Principal = Depends(require_review_role),  # noqa: B008
    ):
        parsed_id = _parse_positive_integer(draft_id, "draft_id", maximum=JSON_SAFE_INTEGER)
        return service.detail_v1(parsed_id)

    @app.post(
        "/api/v1/drafts/{draft_id}/selection",
        response_model=SelectionView,
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {"schema": {"$ref": "#/components/schemas/SelectionSaveRequest"}}
                },
            }
        },
    )
    async def save_selection_v1(
        request: Request,
        draft_id: str,
        principal: Principal = Depends(require_review_role),  # noqa: B008
    ):
        parsed_id = _parse_positive_integer(draft_id, "draft_id", maximum=JSON_SAFE_INTEGER)
        _require_origin(request, settings)
        _require_json(request)
        try:
            body = SelectionSaveRequest.model_validate(await _read_v1_json(request))
        except ApiFailure:
            raise
        except (json.JSONDecodeError, UnicodeDecodeError, ValidationError, TypeError, ValueError) as exc:
            raise ApiFailure(422, "invalid_request", "Yêu cầu không hợp lệ") from exc
        return service.save_selection_v1(parsed_id, principal, body)

    @app.post(
        "/api/v1/drafts/{draft_id}/decision",
        response_model=DecisionResponseV1,
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {"schema": {"$ref": "#/components/schemas/DecisionRequestV1"}}
                },
            }
        },
    )
    async def decide_draft_v1(
        request: Request,
        draft_id: str,
        principal: Principal = Depends(require_review_role),  # noqa: B008
    ):
        parsed_id = _parse_positive_integer(draft_id, "draft_id", maximum=JSON_SAFE_INTEGER)
        _require_origin(request, settings)
        _require_json(request)
        try:
            body = DecisionRequestV1.model_validate(await _read_v1_json(request))
        except ApiFailure:
            raise
        except (json.JSONDecodeError, UnicodeDecodeError, ValidationError, TypeError, ValueError) as exc:
            raise ApiFailure(422, "invalid_request", "Yêu cầu không hợp lệ") from exc
        return service.decide_v1(parsed_id, principal, body)

    register_report_routes(
        app,
        settings=settings,
        verifier=jwt_verifier,
        cve_service=cve_service,
        store=dissemination_store,
        senders=message_senders or {},
        tenant_name=report_tenant_name,
        clock=report_clock,
        audit_log=audit_log,
    )
    register_governance_routes(
        app, settings=settings, verifier=jwt_verifier, audit_log=audit_log, pir_store=pir_store
    )
    register_export_routes(app, verifier=jwt_verifier, audit_log=audit_log, asset_store=asset_store)
    register_dashboard_routes(app, verifier=jwt_verifier, asset_store=asset_store, cve_service=cve_service)
    register_enrichment_routes(app, verifier=jwt_verifier, lookup_port=lookup_port, asset_store=asset_store)

    default_openapi = app.openapi

    def openapi_with_manual_body_schema():
        schema = default_openapi()
        schema.setdefault("components", {}).setdefault("schemas", {})["DecisionRequest"] = (
            DecisionRequest.model_json_schema(ref_template="#/components/schemas/{model}")
        )
        schema["components"]["schemas"]["DecisionRequestV1"] = DecisionRequestV1.model_json_schema(
            ref_template="#/components/schemas/{model}"
        )
        schema["components"]["schemas"]["SelectionSaveRequest"] = SelectionSaveRequest.model_json_schema(
            ref_template="#/components/schemas/{model}"
        )
        return schema

    app.openapi = openapi_with_manual_body_schema
    return app
