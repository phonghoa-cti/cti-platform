"""F06: số liệu tổng hợp cho dashboard portal (``GET /api/dashboard``).

Nguồn dữ liệu (chỉ đọc, không gọi mạng):
- IOC: cùng ảnh chụp JSON của F07 (``F07_EXPORT_SNAPSHOT_PATH``). Mỗi dòng có thể có thêm
  ``related: [{"kind": "malware"|"actor"|"technique", "value": "...", "tlp": "TLP:..."}]``;
  F07 bỏ qua trường này, dashboard dùng nó cho top mã độc/nhóm và heatmap ATT&CK.
- CVE: read model W03 (``CveReadService``), dạng tóm tắt như vai lãnh đạo thấy.

Mọi IOC đi qua đúng ``LookupService`` của W02 với vai của người hỏi: vai IT/lãnh đạo chỉ thấy bản ghi,
nguồn và quan hệ TLP:CLEAR/GREEN; analyst/admin thấy mọi mức. IOC allowlist hoặc trùng tài sản W04 không
được đếm. Lỗi một nguồn chỉ làm khối đó thành ``null``, khối kia vẫn trả bình thường.
"""

from __future__ import annotations

import json
import logging
import os
import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import replace
from datetime import timedelta, timezone

from fastapi import Depends, FastAPI, Request

from phonghoa_core import IocType
from portal_api.auth import AccessJwtVerifier, AuthenticationError, AuthenticationUnavailable, Principal
from portal_api.cves import CveQuery, CveReadService
from portal_api.export import (
    ExportSnapshot,
    IocExportPort,
    JsonSnapshotPort,
    _FrozenAssets,
    _record_from_row,
    _RecordPort,
    _utc,
)
from portal_api.ioc_lookup import (
    AssetSnapshotPort,
    AssetStorePort,
    InvalidIoc,
    LookupService,
    LookupUnavailable,
    RelatedFact,
    _allowed_tlps,
)
from portal_api.schemas import (
    DashboardCount,
    DashboardCve,
    DashboardCves,
    DashboardDay,
    DashboardIocs,
    DashboardResponse,
    DashboardTechnique,
    DashboardTypeCount,
)
from portal_api.service import ApiFailure

LOGGER = logging.getLogger(__name__)

JWT_HEADER = "Cf-Access-Jwt-Assertion"
DASHBOARD_PATH = "/api/dashboard"
DASHBOARD_ROLES = frozenset({"it", "analyst", "admin", "leader"})
UNAVAILABLE = ("dashboard_unavailable", "Dịch vụ dashboard tạm thời không sẵn sàng")
WINDOW_DAYS = 30
TOP_SOURCES = 10
TOP_NAMES = 5
VN_TIME = timezone(timedelta(hours=7))  # giờ Việt Nam, không có giờ mùa hè
TYPE_GROUPS = {
    IocType.IPV4: "ip",
    IocType.IPV6: "ip",
    IocType.DOMAIN: "domain",
    IocType.URL: "url",
    IocType.EMAIL: "email",
    IocType.MD5: "hash",
    IocType.SHA1: "hash",
    IocType.SHA256: "hash",
}
GROUP_ORDER = ("ip", "domain", "url", "hash", "email")
TECHNIQUE_ID = re.compile(r"(T[0-9]{4})(?:\.[0-9]{3})?\Z")
# ponytail: mỗi kỹ thuật cha xếp vào MỘT chiến thuật chính theo MITRE ATT&CK Enterprise; kỹ thuật thuộc
# nhiều chiến thuật (T1078, T1053...) chỉ hiện một cột, mã lạ vào "other".
# Cần đủ ma trận thì nạp enterprise-attack.json.
ATTACK_TACTICS = {
    **dict.fromkeys(("T1595", "T1598", "T1589"), "reconnaissance"),
    **dict.fromkeys(("T1583", "T1584", "T1585", "T1588", "T1608"), "resource-development"),
    **dict.fromkeys(("T1566", "T1190", "T1133", "T1078", "T1189", "T1195", "T1199"), "initial-access"),
    **dict.fromkeys(("T1059", "T1204", "T1047", "T1053", "T1203", "T1106"), "execution"),
    **dict.fromkeys(("T1547", "T1136", "T1505", "T1543", "T1098"), "persistence"),
    **dict.fromkeys(("T1068", "T1548"), "privilege-escalation"),
    **dict.fromkeys(
        ("T1027", "T1218", "T1070", "T1562", "T1036", "T1140", "T1055", "T1112"), "defense-evasion"
    ),
    **dict.fromkeys(("T1555", "T1003", "T1110", "T1056", "T1552", "T1539"), "credential-access"),
    **dict.fromkeys(("T1082", "T1083", "T1016", "T1057", "T1018"), "discovery"),
    **dict.fromkeys(("T1021", "T1570", "T1210"), "lateral-movement"),
    **dict.fromkeys(("T1005", "T1113", "T1560", "T1114"), "collection"),
    **dict.fromkeys(
        ("T1071", "T1105", "T1573", "T1090", "T1095", "T1572", "T1219", "T1102", "T1568"),
        "command-and-control",
    ),
    **dict.fromkeys(("T1041", "T1567", "T1048", "T1020"), "exfiltration"),
    **dict.fromkeys(("T1486", "T1490", "T1489", "T1499", "T1485", "T1491", "T1498"), "impact"),
}


class DashboardSnapshotPort(JsonSnapshotPort):
    """Đọc cùng ảnh chụp với F07 nhưng giữ thêm quan hệ (mã độc, nhóm, kỹ thuật); dòng hỏng bị bỏ."""

    def _load(self) -> ExportSnapshot:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("iocs"), list):
            raise ValueError("snapshot must be an object with an 'iocs' list")
        generated_at = _utc(data["generated_at"])
        records = []
        for row in data["iocs"]:
            try:
                related = tuple(
                    RelatedFact(item["kind"], item["value"], item["tlp"]) for item in row.get("related", ())
                )
                records.append(replace(_record_from_row(row, generated_at), related=related))
            except (AttributeError, KeyError, TypeError, ValueError):
                pass
        if len(records) < len(data["iocs"]):
            LOGGER.warning("F06 snapshot: bỏ %d dòng IOC không hợp lệ", len(data["iocs"]) - len(records))
        return ExportSnapshot(generated_at, tuple(records))


def tactic_of(technique: str) -> str:
    match = TECHNIQUE_ID.match(technique)
    return ATTACK_TACTICS.get(match.group(1), "other") if match else "other"


def _top(counter: Counter, limit: int) -> list[DashboardCount]:
    ranked = sorted(counter.items(), key=lambda pair: (-pair[1], pair[0]))[:limit]
    return [DashboardCount(name=name, count=count) for name, count in ranked]


def summarize_iocs(
    snapshot: ExportSnapshot, roles: frozenset[str], *, assets: AssetSnapshotPort | None = None
) -> DashboardIocs:
    """Đếm IOC người hỏi được thấy: theo loại, nguồn, ngày thấy lần đầu (30 ngày), mã độc/nhóm/kỹ thuật.

    Mã độc, nhóm và kỹ thuật chỉ tính IOC còn được thấy trong 30 ngày gần nhất (theo ``last_seen``).
    """
    by_ioc: dict = {}
    for record in snapshot.records:
        by_ioc.setdefault(record.ioc, record)  # mỗi IOC một dòng, giống F07
    service = LookupService(
        _RecordPort(by_ioc), asset_store=None if assets is None else _FrozenAssets(assets)
    )
    as_of = snapshot.generated_at
    today = as_of.astimezone(VN_TIME).date()
    days = {today - timedelta(days=offset): Counter() for offset in range(WINDOW_DAYS - 1, -1, -1)}
    by_type, by_source, malware, actors, techniques = Counter(), Counter(), Counter(), Counter(), Counter()
    total = high = max_score = new_24h = 0
    for ioc in by_ioc:
        try:
            view = service.lookup(ioc.value, roles)
        except (InvalidIoc, LookupUnavailable):
            continue  # bản ghi hỏng chỉ làm mất IOC đó, không làm hỏng cả dashboard
        if view.state != "found":
            continue
        group = TYPE_GROUPS[ioc.type]
        first_seen = min(source.first_seen for source in view.sources)
        last_seen = max(source.last_seen for source in view.sources)
        total += 1
        high += view.score.level == "high"
        max_score = max(max_score, view.score.value)
        new_24h += first_seen >= as_of - timedelta(hours=24)
        by_type[group] += 1
        by_source.update({source.name for source in view.sources})
        day = days.get(first_seen.astimezone(VN_TIME).date())
        if day is not None:
            day[group] += 1
        if last_seen >= as_of - timedelta(days=WINDOW_DAYS):
            malware.update(set(view.related.malware))
            actors.update(set(view.related.actors))
            techniques.update(set(view.related.techniques))
    ranked_techniques = sorted(techniques.items(), key=lambda pair: (-pair[1], pair[0]))[:200]
    return DashboardIocs(
        generated_at=as_of,
        window_days=WINDOW_DAYS,
        total=total,
        high=high,
        max_score=max_score,
        new_24h=new_24h,
        by_type=[DashboardTypeCount(type=group, count=by_type[group]) for group in GROUP_ORDER],
        by_source=_top(by_source, TOP_SOURCES),
        timeline=[
            DashboardDay(date=day.isoformat(), **{group: counts[group] for group in GROUP_ORDER})
            for day, counts in days.items()
        ],
        malware=_top(malware, TOP_NAMES),
        actors=_top(actors, TOP_NAMES),
        techniques=[
            DashboardTechnique(technique=name, tactic=tactic_of(name), count=count)
            for name, count in ranked_techniques
        ],
    )


def summarize_cves(service: CveReadService) -> DashboardCves:
    """Tổng số CVE khớp công nghệ, số CVE KEV và 5 CVE ưu tiên nhất (dạng tóm tắt)."""
    result = service.read(CveQuery(kev=None, asset_id=None, q=None, limit=TOP_NAMES, cursor=None), "summary")
    return DashboardCves(
        has_technologies=bool(service.store.list()),
        matched=result["summary"]["matched_cves"],
        kev=result["summary"]["kev_cves"],
        top=[
            DashboardCve(
                cve_id=item["cve_id"], title=item["title"], kev=item["kev"], priority=item["priority"]
            )
            for item in result["items"]
        ],
    )


def register_dashboard_routes(
    app: FastAPI,
    *,
    verifier: AccessJwtVerifier,
    asset_store: AssetStorePort | None,
    cve_service: CveReadService | None,
    port: IocExportPort | None = None,
    env: Mapping[str, str] | None = None,
) -> None:
    """Gắn ``GET /api/dashboard`` cho vai it/analyst/admin/leader."""
    env = os.environ if env is None else env
    if port is None and env.get("F07_EXPORT_SNAPSHOT_PATH"):
        port = DashboardSnapshotPort(env["F07_EXPORT_SNAPSHOT_PATH"])

    @app.middleware("http")
    async def dashboard_headers(request: Request, call_next):
        response = await call_next(request)
        if request.url.path == DASHBOARD_PATH:
            response.headers["Cache-Control"] = "no-store"
            response.headers["Vary"] = JWT_HEADER
        return response

    def require_dashboard_role(request: Request) -> Principal:
        try:
            principal = verifier.verify(request.headers.get(JWT_HEADER))
        except AuthenticationUnavailable as exc:
            raise ApiFailure(503, *UNAVAILABLE) from exc
        except AuthenticationError as exc:
            raise ApiFailure(401, "authentication_required", "Cần xác thực hợp lệ") from exc
        if not principal.roles.intersection(DASHBOARD_ROLES):
            raise ApiFailure(403, "forbidden", "Tài khoản chưa được cấp quyền xem dashboard")
        return principal

    # ponytail: nhớ 1 kết quả cho mỗi mức TLP (100k IOC đếm mất vài giây); khóa gồm thời điểm ảnh chụp và
    # ảnh chụp tài sản nên job ghi ảnh chụp mới hoặc đổi tài sản là đếm lại.
    memo: dict[frozenset[str], tuple[tuple, DashboardIocs]] = {}

    def iocs_for(roles: frozenset[str]) -> DashboardIocs | None:
        if port is None:
            return None
        try:
            snapshot = port.snapshot()
            assets = None if asset_store is None else asset_store.snapshot()
            tier = _allowed_tlps(roles)
            key = (snapshot.generated_at, assets)
            cached = memo.get(tier)
            if cached is None or cached[0] != key:
                cached = (key, summarize_iocs(snapshot, roles, assets=assets))
                memo[tier] = cached
            return cached[1]
        except Exception:
            LOGGER.warning("F06: không đọc được ảnh chụp IOC hoặc kho tài sản", exc_info=True)
            return None

    def cves() -> DashboardCves | None:
        if cve_service is None:
            return None
        try:
            return summarize_cves(cve_service)
        except Exception:
            LOGGER.warning("F06: không đọc được read model CVE", exc_info=True)
            return None

    dashboard_role = Depends(require_dashboard_role)

    @app.get(DASHBOARD_PATH, response_model=DashboardResponse)
    def dashboard(request: Request, principal: Principal = dashboard_role):
        if request.query_params:
            raise ApiFailure(422, "invalid_dashboard_query", "Dashboard không nhận tham số")
        return DashboardResponse(iocs=iocs_for(principal.roles), cves=cves())
