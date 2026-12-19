"""Tra cứu IOC chỉ đọc với hậu kiểm quyền TLP tại service."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol

from pydantic import ValidationError

from phonghoa_core import Allowlist, Ioc, ScoreInput, ScoreResult, normalize, score
from phonghoa_core.enrich import EnrichmentReport, score_with_enrichment
from portal_api.schemas import (
    AssetMatchView,
    IocLookupResponse,
    IocSourceView,
    IocView,
    RelatedView,
    ScoreParts,
    ScoreView,
)

TLP_ORDER = {
    "TLP:CLEAR": 0,
    "TLP:GREEN": 1,
    "TLP:AMBER": 2,
    "TLP:AMBER+STRICT": 3,
    "TLP:RED": 4,
}
ALL_TLPS = frozenset(TLP_ORDER)
IT_TLPS = frozenset({"TLP:CLEAR", "TLP:GREEN"})
RELATED_KINDS = frozenset({"technique", "malware", "actor"})


class InvalidIoc(ValueError):
    """Giá trị query không thể chuẩn hóa thành IOC hợp lệ."""


class PrivateIoc(InvalidIoc):
    """IOC là IP không định tuyến công khai."""


class LookupUnavailable(RuntimeError):
    """Adapter hoặc dữ liệu tra cứu không đáng tin để trả ra."""


@dataclass(frozen=True)
class SourceFact:
    source_id: str
    name: str
    reliability: float
    first_seen: datetime
    last_seen: datetime
    tlp: str


@dataclass(frozen=True)
class RelatedFact:
    kind: str
    value: str
    tlp: str


@dataclass(frozen=True)
class AssetFact:
    name: str
    tlp: str


@dataclass(frozen=True)
class LookupRecord:
    ioc: Ioc
    record_tlp: str
    sources: tuple[SourceFact, ...]
    related: tuple[RelatedFact, ...]
    assets: tuple[AssetFact, ...]
    as_of: datetime


class IocLookupPort(Protocol):
    def lookup(self, ioc: Ioc, allowed_tlps: frozenset[str]) -> LookupRecord | None: ...


class AssetSnapshotPort(Protocol):
    def match(self, ioc: Ioc) -> tuple[str, ...]: ...

    def allows(self, ioc: Ioc) -> bool: ...


class AssetStorePort(Protocol):
    def snapshot(self) -> AssetSnapshotPort: ...


class EnricherPort(Protocol):
    def enrich(self, ioc: Ioc, tlp: str) -> EnrichmentReport: ...


@dataclass(frozen=True)
class EnrichedLookup:
    """Kết quả tra cứu (giữ nguyên) kèm làm giàu F03 và điểm F04 đã tính thêm xác nhận ngoài."""

    response: IocLookupResponse
    enrichment: EnrichmentReport | None
    enriched_score: ScoreResult | None


class LookupService:
    """Chuẩn hóa, kiểm tra TLP và tính score chỉ từ facts visible."""

    def __init__(
        self,
        lookup_port: IocLookupPort | None,
        *,
        allowlist: Allowlist | None = None,
        asset_store: AssetStorePort | None = None,
        enricher: EnricherPort | None = None,
    ) -> None:
        self._lookup_port = lookup_port
        self._allowlist = allowlist or Allowlist.default()
        self._asset_store = asset_store
        self._enricher = enricher

    def lookup(self, raw: str, roles: frozenset[str]) -> IocLookupResponse:
        ioc = self._normalize(raw)
        try:
            snapshot = self._asset_store.snapshot() if self._asset_store is not None else None
            local_assets = () if snapshot is None else snapshot.match(ioc)
            asset_allowed = snapshot is not None and snapshot.allows(ioc)
        except Exception as exc:
            raise LookupUnavailable("asset store failed") from exc
        if self._allowlist.contains(ioc) or asset_allowed:
            return self._allowlisted(ioc, local_assets)
        allowed_tlps = _allowed_tlps(roles)
        if self._lookup_port is None:
            raise LookupUnavailable("lookup port is not configured")
        try:
            record = self._lookup_port.lookup(ioc, allowed_tlps)
        except Exception as exc:
            raise LookupUnavailable("lookup adapter failed") from exc
        if record is None:
            return self._not_found(ioc, local_assets)
        try:
            return self._from_record(ioc, record, allowed_tlps, local_assets)
        except LookupUnavailable:
            raise
        except (TypeError, ValueError, ValidationError, OverflowError) as exc:
            raise LookupUnavailable("lookup record is invalid") from exc

    def lookup_enriched(self, raw: str, roles: frozenset[str]) -> EnrichedLookup:
        """Tra cứu như lookup() rồi làm giàu F03 (tùy chọn); không có enricher thì chỉ là lookup().

        Mức TLP dùng để chặn gửi ra ngoài lấy từ TOÀN BỘ bản ghi (mọi TLP), không theo vai trò người
        hỏi: IOC mang AMBER/RED trong kho thì không gửi đi, kể cả khi người hỏi không được thấy nó.
        """
        response = self.lookup(raw, roles)
        if self._enricher is None or response.state == "allowlisted":
            return EnrichedLookup(response, None, None)
        ioc = self._normalize(raw)
        try:
            record = self._lookup_port.lookup(ioc, ALL_TLPS) if self._lookup_port else None
            tlp = _sensitivity_tlp(record)
        except Exception:
            record, tlp = None, "TLP:RED"  # không biết chắc mức TLP thì không gửi ra ngoài
        report = self._enricher.enrich(ioc, tlp)
        enriched = None
        if response.state == "found" and record is not None:
            inp = _visible_score_input(ioc, record, _allowed_tlps(roles), response.asset_match.matched)
            enriched = None if inp is None else score_with_enrichment(inp, report)
        return EnrichedLookup(response, report, enriched)

    @staticmethod
    def _normalize(raw: str) -> Ioc:
        if not isinstance(raw, str) or not raw or len(raw) > 4096:
            raise InvalidIoc("invalid raw IOC")
        try:
            ioc = normalize(raw)
        except ValueError as exc:
            if "IP không định tuyến công khai" in str(exc):
                raise PrivateIoc("private IP") from exc
            raise InvalidIoc("invalid IOC") from exc
        display = ioc.display()
        if not 1 <= len(ioc.value) <= 2048 or not 1 <= len(display) <= 4096:
            raise InvalidIoc("normalized IOC exceeds bounds")
        return ioc

    @staticmethod
    def _allowlisted(ioc: Ioc, local_assets: tuple[str, ...] = ()) -> IocLookupResponse:
        result = score(
            ScoreInput(
                ioc_type=ioc.type,
                reliability=0,
                confirmations=0,
                days_since_last_seen=0,
                allowlisted=True,
            )
        )
        return _response(
            ioc=ioc,
            state="allowlisted",
            score_view=ScoreView(value=result.score, level="low", reason=result.reason, parts=None),
            tlp="TLP:CLEAR",
            asset_names=local_assets,
        )

    @staticmethod
    def _not_found(ioc: Ioc, local_assets: tuple[str, ...] = ()) -> IocLookupResponse:
        return _response(ioc=ioc, state="not_found", asset_names=local_assets)

    def _from_record(
        self,
        ioc: Ioc,
        record: LookupRecord,
        allowed_tlps: frozenset[str],
        local_assets: tuple[str, ...],
    ) -> IocLookupResponse:
        _validate_record_header(record, ioc)
        if record.record_tlp not in allowed_tlps:
            return self._not_found(ioc, local_assets)
        _validate_nested_facts(record)

        visible_sources = _dedupe_sources(tuple(item for item in record.sources if item.tlp in allowed_tlps))
        visible_related = tuple(item for item in record.related if item.tlp in allowed_tlps)
        visible_assets = tuple(item for item in record.assets if item.tlp in allowed_tlps)
        if not visible_sources:
            return self._not_found(ioc, local_assets)
        asset_names = list(dict.fromkeys([item.name for item in visible_assets] + list(local_assets)))
        if len(asset_names) > 100:
            raise LookupUnavailable("too many visible assets")

        latest = max(item.last_seen for item in visible_sources)
        reliability = sum(float(item.reliability) for item in visible_sources) / len(visible_sources)
        result = score(
            ScoreInput(
                ioc_type=ioc.type,
                reliability=reliability,
                confirmations=len(visible_sources),
                days_since_last_seen=(record.as_of - latest).total_seconds() / 86_400,
                asset_match=bool(asset_names),
            )
        )
        level = "low" if result.score <= 39 else "medium" if result.score <= 69 else "high"
        markings = [record.record_tlp]
        markings.extend(item.tlp for item in visible_sources)
        markings.extend(item.tlp for item in visible_related)
        markings.extend(item.tlp for item in visible_assets)
        output_tlp = max(markings, key=TLP_ORDER.__getitem__)
        grouped = {
            "technique": [item.value for item in visible_related if item.kind == "technique"],
            "malware": [item.value for item in visible_related if item.kind == "malware"],
            "actor": [item.value for item in visible_related if item.kind == "actor"],
        }
        return IocLookupResponse(
            ioc=IocView(type=ioc.type.value, value=ioc.value, display=ioc.display()),
            state="found",
            found=True,
            allowlisted=False,
            score=ScoreView(
                value=result.score,
                level=level,
                reason=result.reason,
                parts=ScoreParts(**result.parts),
            ),
            sources=[
                IocSourceView(
                    name=item.name,
                    first_seen=item.first_seen,
                    last_seen=item.last_seen,
                    tlp=item.tlp,
                )
                for item in visible_sources
            ],
            related=RelatedView(
                techniques=grouped["technique"],
                malware=grouped["malware"],
                actors=grouped["actor"],
            ),
            asset_match=AssetMatchView(
                matched=bool(asset_names),
                assets=asset_names,
            ),
            tlp=output_tlp,
        )


def _allowed_tlps(roles: frozenset[str]) -> frozenset[str]:
    if roles.intersection({"analyst", "admin"}):
        return ALL_TLPS
    return IT_TLPS


def _response(
    *,
    ioc: Ioc,
    state: str,
    score_view: ScoreView | None = None,
    tlp: str | None = None,
    asset_names: tuple[str, ...] = (),
) -> IocLookupResponse:
    return IocLookupResponse(
        ioc=IocView(type=ioc.type.value, value=ioc.value, display=ioc.display()),
        state=state,
        found=state == "found",
        allowlisted=state == "allowlisted",
        score=score_view,
        sources=[],
        related=RelatedView(techniques=[], malware=[], actors=[]),
        asset_match=AssetMatchView(matched=bool(asset_names), assets=list(asset_names)),
        tlp=tlp,
    )


def _sensitivity_tlp(record: LookupRecord | None) -> str:
    if record is None:
        return "TLP:CLEAR"  # kho chưa có IOC này: chỉ là giá trị người dùng tự gõ
    marks = [record.record_tlp, *(item.tlp for item in record.sources)]
    return max(marks, key=lambda tlp: TLP_ORDER.get(tlp, TLP_ORDER["TLP:RED"]))


def _visible_score_input(
    ioc: Ioc, record: LookupRecord, allowed_tlps: frozenset[str], asset_match: bool
) -> ScoreInput | None:
    """Dựng lại ScoreInput chỉ từ nguồn người hỏi được thấy, cùng cách tính với _from_record."""
    if record.record_tlp not in allowed_tlps:
        return None
    sources = _dedupe_sources(tuple(item for item in record.sources if item.tlp in allowed_tlps))
    if not sources:
        return None
    latest = max(item.last_seen for item in sources)
    return ScoreInput(
        ioc_type=ioc.type,
        reliability=sum(float(item.reliability) for item in sources) / len(sources),
        confirmations=len(sources),
        days_since_last_seen=(record.as_of - latest).total_seconds() / 86_400,
        asset_match=asset_match,
    )


def _validate_record_header(record: LookupRecord, expected_ioc: Ioc) -> None:
    if not isinstance(record, LookupRecord) or record.ioc != expected_ioc:
        raise LookupUnavailable("lookup record IOC does not match")
    _validate_tlp(record.record_tlp)
    _validate_utc(record.as_of)
    if not isinstance(record.sources, tuple) or len(record.sources) > 100:
        raise LookupUnavailable("invalid source list")
    if not isinstance(record.related, tuple) or len(record.related) > 300:
        raise LookupUnavailable("invalid related list")
    if not isinstance(record.assets, tuple) or len(record.assets) > 100:
        raise LookupUnavailable("invalid asset list")


def _validate_nested_facts(record: LookupRecord) -> None:
    for source in record.sources:
        _validate_source(source, record.as_of)
    counts = {kind: 0 for kind in RELATED_KINDS}
    for item in record.related:
        _validate_related(item)
        counts[item.kind] += 1
        if counts[item.kind] > 100:
            raise LookupUnavailable("too many related facts")
    for item in record.assets:
        _validate_asset(item)


def _validate_source(source: SourceFact, as_of: datetime) -> None:
    if not isinstance(source, SourceFact):
        raise LookupUnavailable("invalid source fact")
    _bounded_text(source.source_id)
    _bounded_text(source.name)
    if (
        isinstance(source.reliability, bool)
        or not isinstance(source.reliability, (int, float))
        or not math.isfinite(source.reliability)
        or not 0 <= source.reliability <= 1
    ):
        raise LookupUnavailable("invalid source reliability")
    _validate_utc(source.first_seen)
    _validate_utc(source.last_seen)
    if source.first_seen > source.last_seen or source.last_seen > as_of:
        raise LookupUnavailable("invalid source chronology")
    _validate_tlp(source.tlp)


def _validate_related(item: RelatedFact) -> None:
    if not isinstance(item, RelatedFact) or item.kind not in RELATED_KINDS:
        raise LookupUnavailable("invalid related fact")
    _bounded_text(item.value)
    _validate_tlp(item.tlp)


def _validate_asset(item: AssetFact) -> None:
    if not isinstance(item, AssetFact):
        raise LookupUnavailable("invalid asset fact")
    _bounded_asset_name(item.name)
    _validate_tlp(item.tlp)


def _bounded_text(value: object) -> None:
    if not isinstance(value, str) or not 1 <= len(value) <= 128:
        raise LookupUnavailable("invalid bounded text")


def _bounded_asset_name(value: object) -> None:
    if not isinstance(value, str) or not 1 <= len(value) <= 253:
        raise LookupUnavailable("invalid asset name")


def _validate_tlp(value: object) -> None:
    if not isinstance(value, str) or value not in TLP_ORDER:
        raise LookupUnavailable("unknown TLP")


def _validate_utc(value: object) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise LookupUnavailable("timestamp must be UTC")
    if value.tzinfo is not UTC:
        value.astimezone(UTC)


def _dedupe_sources(sources: tuple[SourceFact, ...]) -> tuple[SourceFact, ...]:
    by_id: dict[str, SourceFact] = {}
    for source in sources:
        previous = by_id.get(source.source_id)
        if previous is not None and previous != source:
            raise LookupUnavailable("conflicting source duplicate")
        by_id.setdefault(source.source_id, source)
    return tuple(by_id.values())
