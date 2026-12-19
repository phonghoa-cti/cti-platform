"""Route F03 cho khối "Làm giàu" của trang tra cứu W02: ``GET /api/ioc/enrichment?value=...``.

Gọi ``LookupService.lookup_enriched`` (B37): mức TLP để chặn gửi ra ngoài lấy từ toàn bộ bản ghi, IOC
allowlist không làm giàu, cache 24 giờ và hạn mức nằm trong ``phonghoa_core.enrich``.
Bật bằng ``PHONGHOA_ENRICH_DB`` (tệp SQLite cache/hạn mức). Thiếu biến này, hoặc mọi provider đều tắt
(thiếu khóa, chưa đặt ``PHONGHOA_ENRICH_LIVE=1``), thì trả ``status: "disabled"``: giao diện ghi "chưa bật",
không coi là lỗi. ``/api/ioc`` giữ nguyên hợp đồng cũ; khối này là route riêng, chỉ gọi khi người dùng bấm.

IOC bị chặn vì TLP: analyst/admin thấy trạng thái ``blocked_tlp``. Vai IT nhận đúng phản hồi của một IOC mà
nguồn chưa có dữ liệu (hoặc nguồn chưa bật), để không suy ra được là kho có dữ liệu AMBER/RED về IOC đó, kể cả
nhãn "từ cache" khi tra lại trong 24 giờ.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping

from fastapi import Depends, FastAPI, Request

from phonghoa_core import Ioc
from phonghoa_core.enrich import PROVIDERS, Enricher, EnrichStore, ProviderResult, external_confirmations
from phonghoa_core.enrich.engine import LIVE_ENV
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
KEY_ENVS = {provider.name: provider.key_env for provider in PROVIDERS}
SEES_TLP_REASON = frozenset({"analyst", "admin"})
# Phải trùng từng chữ với phonghoa_core.enrich.engine (test so phản hồi giống hệt sẽ báo nếu lệch).
NO_DATA_MESSAGE = "nguồn chưa có dữ liệu về IOC này"
# Không nêu mức TLP trong thông báo: vai IT không được biết IOC có dữ liệu AMBER/RED ở mức nào.
BLOCKED_MESSAGE = "Không gửi IOC này ra dịch vụ bên ngoài theo quy tắc TLP"
# Khóa riêng trong bảng cache để nhớ kết quả trung tính, không đè lên cache thật của provider.
NEUTRAL_PREFIX = "neutral:"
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


def neutral_result(
    env: Mapping[str, str], store: EnrichStore | None = None
) -> Callable[[ProviderResult, Ioc], ProviderResult]:
    """Kết quả thay cho ``blocked_tlp`` với vai IT: như khi IOC thường gặp nguồn chưa có dữ liệu.

    Lặp lại đúng thứ tự kiểm của ``Enricher._run`` (thiếu khóa, rồi tắt gọi mạng, rồi cache) để nguồn chưa bật
    vẫn hiện "chưa bật" như mọi IOC khác. Enricher ở đây luôn dựng từ ``env``, nên gọi mạng bật khi và chỉ khi
    ``PHONGHOA_ENRICH_LIVE=1``. Có ``store`` thì nhớ lần trả kết quả trung tính trong cùng bảng cache
    (cùng hạn 24 giờ): lần tra sau trả "từ cache" y như ``Enricher`` trả cho một kết quả ``not_found`` đã lưu.
    """
    # ponytail: không giả lập hạn mức; IOC thường hết hạn mức thì báo rate_limited, IOC bị chặn vẫn not_found.

    def neutral(item: ProviderResult, ioc: Ioc) -> ProviderResult:
        key_env = KEY_ENVS.get(item.provider)
        if key_env and not (env.get(key_env) or "").strip():
            return ProviderResult(item.provider, "disabled", message=f"thiếu biến môi trường {key_env}")
        if env.get(LIVE_ENV) != "1":
            return ProviderResult(item.provider, "disabled", message=f"gọi mạng thật đang tắt ({LIVE_ENV}=1)")
        if store is not None:
            if store.get(NEUTRAL_PREFIX + item.provider, ioc) is not None:
                return ProviderResult(item.provider, "not_found", cached=True)
            store.put(NEUTRAL_PREFIX + item.provider, ioc, "not_found", {})
        return ProviderResult(item.provider, "not_found", message=NO_DATA_MESSAGE)

    return neutral


def enrichment_view(
    result: EnrichedLookup, *, mask_blocked: Callable[[ProviderResult, Ioc], ProviderResult] | None = None
) -> IocEnrichmentResponse:
    """Chuyển kết quả ``lookup_enriched`` thành hợp đồng JSON của khối "Làm giàu".

    ``mask_blocked`` (vai IT) thay mọi kết quả ``blocked_tlp`` bằng kết quả trung tính.
    """
    report = result.enrichment
    results = () if report is None else report.results
    if mask_blocked is not None:
        results = tuple(
            mask_blocked(item, report.ioc) if item.status == "blocked_tlp" else item for item in results
        )
    providers = [_provider_view(item) for item in results]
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
    store = None
    if enricher is None and env.get(DB_ENV):
        store = EnrichStore(env[DB_ENV])
        enricher = Enricher(store, env=env)
    service = LookupService(lookup_port, asset_store=asset_store, enricher=enricher)
    mask_for_it = neutral_result(env, store)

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
        hide_reason = not principal.roles.intersection(SEES_TLP_REASON)
        return enrichment_view(result, mask_blocked=mask_for_it if hide_reason else None)
