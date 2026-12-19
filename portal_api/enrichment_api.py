"""Route F03 cho khối "Làm giàu" của trang tra cứu W02: ``GET /api/ioc/enrichment?value=...``.

Gọi ``LookupService.lookup_enriched`` (B37): mức TLP để chặn gửi ra ngoài lấy từ toàn bộ bản ghi, IOC
allowlist không làm giàu, cache 24 giờ và hạn mức nằm trong ``phonghoa_core.enrich``.
Bật bằng ``PHONGHOA_ENRICH_DB`` (tệp SQLite cache/hạn mức). Thiếu biến này, hoặc mọi provider đều tắt
(thiếu khóa, chưa đặt ``PHONGHOA_ENRICH_LIVE=1``), thì trả ``status: "disabled"``: giao diện ghi "chưa bật",
không coi là lỗi. ``/api/ioc`` giữ nguyên hợp đồng cũ; khối này là route riêng, chỉ gọi khi người dùng bấm.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from fastapi import Depends, FastAPI, Request

from phonghoa_core.enrich import PROVIDERS, Enricher, EnrichStore, ProviderResult, external_confirmations
from portal_api.auth import AccessJwtVerifier, AuthenticationError, AuthenticationUnavailable, Principal
from portal_api.ioc_lookup import (
    AssetStorePort,
    EnrichedLookup,
    EnricherPort,
    InvalidIoc,
    IocLookupPort,
    LookupService,
    PrivateIoc,
)
from portal_api.schemas import (
    EnrichmentFact,
    EnrichmentProviderView,
    IocEnrichmentResponse,
    ScoreParts,
    ScoreView,
)
from portal_api.service import ApiFailure

JWT_HEADER = "Cf-Access-Jwt-Assertion"
ENRICHMENT_PATH = "/api/ioc/enrichment"
ENRICH_ROLES = frozenset({"it", "analyst", "admin"})
DB_ENV = "PHONGHOA_ENRICH_DB"
UNAVAILABLE = ("lookup_unavailable", "Dịch vụ tra cứu tạm thời không sẵn sàng")
LABELS = {provider.name: provider.label for provider in PROVIDERS}
# Không nêu mức TLP trong thông báo: vai IT không được biết IOC có dữ liệu AMBER/RED ở mức nào.
BLOCKED_MESSAGE = "Không gửi IOC này ra dịch vụ bên ngoài theo quy tắc TLP"
MAX_FACTS = 20


def _fact_text(value: object) -> str:
    text = ", ".join(map(str, value)) if isinstance(value, (list, tuple)) else str(value)
    return text if len(text) <= 512 else text[:511] + "…"


def _provider_view(item: ProviderResult) -> EnrichmentProviderView:
    facts = [(key, _fact_text(value)) for key, value in item.data.items()]
    return EnrichmentProviderView(
        provider=item.provider,
        label=LABELS.get(item.provider, item.provider),
        status=item.status,
        cached=item.cached,
        message=BLOCKED_MESSAGE if item.status == "blocked_tlp" else item.message[:256],
        facts=[EnrichmentFact(key=key[:64], value=text) for key, text in facts if key and text][:MAX_FACTS],
    )


def enrichment_view(result: EnrichedLookup) -> IocEnrichmentResponse:
    """Chuyển kết quả ``lookup_enriched`` thành hợp đồng JSON của khối "Làm giàu"."""
    report = result.enrichment
    providers = [] if report is None else [_provider_view(item) for item in report.results]
    if result.response.state == "allowlisted":
        status = "allowlisted"
    elif report is None or (providers and all(item.status == "disabled" for item in providers)):
        status = "disabled"
    else:
        status = "ok"
    score = None
    if result.enriched_score is not None:
        value = result.enriched_score.score
        score = ScoreView(
            value=value,
            level="low" if value <= 39 else "medium" if value <= 69 else "high",
            reason=result.enriched_score.reason,
            parts=ScoreParts(**result.enriched_score.parts),
        )
    return IocEnrichmentResponse(
        ioc=result.response.ioc,
        status=status,
        providers=providers,
        confirmations=[] if report is None else list(external_confirmations(report)),
        score=score,
    )


def register_enrichment_routes(
    app: FastAPI,
    *,
    verifier: AccessJwtVerifier,
    lookup_port: IocLookupPort | None,
    asset_store: AssetStorePort | None,
    enricher: EnricherPort | None = None,
    env: Mapping[str, str] | None = None,
) -> None:
    """Gắn route làm giàu cho vai it/analyst/admin (cùng quyền với tra cứu W02)."""
    env = os.environ if env is None else env
    if enricher is None and env.get(DB_ENV):
        enricher = Enricher(EnrichStore(env[DB_ENV]), env=env)
    service = LookupService(lookup_port, asset_store=asset_store, enricher=enricher)

    @app.middleware("http")
    async def enrichment_headers(request: Request, call_next):
        response = await call_next(request)
        if request.url.path == ENRICHMENT_PATH:
            response.headers["Cache-Control"] = "no-store"
            response.headers["Vary"] = JWT_HEADER
        return response

    def require_enrich_role(request: Request) -> Principal:
        try:
            principal = verifier.verify(request.headers.get(JWT_HEADER))
        except AuthenticationUnavailable as exc:
            raise ApiFailure(503, *UNAVAILABLE) from exc
        except AuthenticationError as exc:
            raise ApiFailure(401, "authentication_required", "Cần xác thực hợp lệ") from exc
        if not principal.roles.intersection(ENRICH_ROLES):
            raise ApiFailure(403, "forbidden", "Tài khoản chưa được cấp quyền tra cứu IOC")
        return principal

    enrich_role = Depends(require_enrich_role)

    @app.get(ENRICHMENT_PATH, response_model=IocEnrichmentResponse)
    def enrich_ioc(request: Request, principal: Principal = enrich_role):
        if set(request.query_params) != {"value"} or len(request.query_params.getlist("value")) != 1:
            raise ApiFailure(422, "invalid_ioc", "IOC không hợp lệ")
        try:
            result = service.lookup_enriched(request.query_params["value"], principal.roles)
        except PrivateIoc as exc:
            raise ApiFailure(422, "private_ip", "IP nội bộ không thể tra cứu") from exc
        except InvalidIoc as exc:
            raise ApiFailure(422, "invalid_ioc", "IOC không hợp lệ") from exc
        except Exception as exc:  # LookupUnavailable, lỗi cache SQLite...: không trả dữ liệu dở dang
            raise ApiFailure(503, *UNAVAILABLE) from exc
        return enrichment_view(result)
