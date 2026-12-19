"""Các nguồn scheduler biết chạy: mỗi nguồn = hàm tải (chỉ live) + hàm đọc (thuần, không gọi mạng)."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from connectors.certfr.src.fetch import Fetcher as CertfrFetcher
from connectors.certfr.src.parse import RELIABILITY as CERTFR_RELIABILITY
from connectors.certfr.src.parse import SOURCE as CERTFR_SOURCE
from connectors.certfr.src.parse import parse_feed as parse_certfr
from connectors.certfr.src.parse import parse_links as certfr_links
from connectors.common.fetch import NotModified
from connectors.feodo.src.fetch import Fetcher as FeodoFetcher
from connectors.feodo.src.parse import RELIABILITY as FEODO_RELIABILITY
from connectors.feodo.src.parse import SOURCE as FEODO_SOURCE
from connectors.feodo.src.parse import parse_feed as parse_feodo
from connectors.feodo.src.parse import parse_links as feodo_links
from connectors.ipsum.src.fetch import Fetcher as IpsumFetcher
from connectors.ipsum.src.parse import RELIABILITY as IPSUM_RELIABILITY
from connectors.ipsum.src.parse import SOURCE as IPSUM_SOURCE
from connectors.ipsum.src.parse import parse_feed as parse_ipsum
from connectors.mst.src.fetch import Fetcher as MstFetcher
from connectors.mst.src.parse import parse_feed as parse_mst
from connectors.mst.src.to_stix import build_bundle as mst_bundle
from connectors.scheduler.relations import Link
from connectors.vsec.src.fetch import Fetcher as VsecFetcher
from connectors.vsec.src.parse import parse_feed as parse_vsec
from connectors.vsec.src.to_stix import build_bundle as vsec_bundle
from phonghoa_core.dedup import Sighting

Validators = dict[str, str]


@dataclass(frozen=True)
class Parsed:
    records: int
    sightings: tuple[Sighting, ...] = ()  # góp vào bundle IOC gộp liên nguồn
    bundle: dict[str, Any] | None = None  # bundle riêng của nguồn (tin tức: Report + observable)
    links: tuple[Link, ...] = ()  # quan hệ nguồn ghi rõ (IOC -> mã độc/nhóm/kỹ thuật), vào bundle gộp


@dataclass(frozen=True)
class Job:
    # (validators lần trước, thư mục bundle) -> (dữ liệu thô hoặc None nếu HTTP 304, validators mới)
    fetch: Callable[[Validators, Path], tuple[bytes | None, Validators]]
    parse: Callable[[bytes, bool], Parsed]  # (dữ liệu thô, synthetic)
    merges: bool = False  # True: sightings của nguồn góp vào merged-iocs.json


def _http(fetcher_cls: type) -> Callable[[Validators, Path], tuple[bytes | None, Validators]]:
    def fetch(validators: Validators, _out_dir: Path) -> tuple[bytes | None, Validators]:
        fetcher = fetcher_cls(validators=validators)
        try:
            return fetcher.fetch(), fetcher.validators
        except NotModified:
            return None, validators

    return fetch


def _iocs(parse_feed: Callable, parse_links: Callable | None = None) -> Callable[[bytes, bool], Parsed]:
    def parse(raw: bytes, _synthetic: bool) -> Parsed:
        sightings = parse_feed(raw).sightings
        return Parsed(len(sightings), sightings, links=parse_links(raw) if parse_links else ())

    return parse


def _articles(parse_feed: Callable, build_bundle: Callable) -> Callable[[bytes, bool], Parsed]:
    # Tin tức chỉ xuất observable "unverified" (xem SOURCE.md), không góp vào Indicator gộp.
    def parse(raw: bytes, synthetic: bool) -> Parsed:
        articles = parse_feed(raw).articles
        return Parsed(len(articles), bundle=build_bundle(articles, synthetic=synthetic))

    return parse


def _cve_fetch(_validators: Validators, out_dir: Path) -> tuple[bytes, Validators]:
    # httpx và portal_api chỉ cần khi chạy live.
    import httpx

    from portal_api.feeds.import_cves import Fetcher, import_snapshot

    path = out_dir / "cve-feed.json"
    with httpx.Client(timeout=httpx.Timeout(20.0), follow_redirects=False, trust_env=False) as client:
        import_snapshot(path, 7, Fetcher(client), datetime.now(UTC))
    return path.read_bytes(), {}


def _cve_parse(raw: bytes, _synthetic: bool) -> Parsed:
    return Parsed(len(json.loads(raw)["candidates"]))


JOBS: dict[str, Job] = {
    "feodo": Job(_http(FeodoFetcher), _iocs(parse_feodo, feodo_links), merges=True),
    "certfr": Job(_http(CertfrFetcher), _iocs(parse_certfr, certfr_links), merges=True),
    "ipsum": Job(_http(IpsumFetcher), _iocs(parse_ipsum), merges=True),
    "mst": Job(_http(MstFetcher), _articles(parse_mst, mst_bundle)),
    "vsec": Job(_http(VsecFetcher), _articles(parse_vsec, vsec_bundle)),
    "cve_feed": Job(_cve_fetch, _cve_parse),
}

# Độ tin cậy (Admiralty) của nguồn góp IOC, theo tên nguồn ghi trong external_references của bundle F02.
SOURCE_RELIABILITY: dict[str, float] = {
    FEODO_SOURCE: FEODO_RELIABILITY,
    CERTFR_SOURCE: CERTFR_RELIABILITY,
    IPSUM_SOURCE: IPSUM_RELIABILITY,
}
