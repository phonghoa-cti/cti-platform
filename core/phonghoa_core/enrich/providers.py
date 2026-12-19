"""5 provider làm giàu IOC (F03).

Mỗi provider chỉ gồm hai việc: dựng request HTTP cho một IOC, và rút gọn phản hồi JSON về vài trường
analyst cần xem. Phần cache, rate limit, retry, chặn TLP nằm chung ở `engine.py`.
Hạn mức (limits) là con số thận trọng; giới hạn thật của gói miễn phí ghi trong docs/specs/F03-lam-giau.md.
"""

from __future__ import annotations

import base64
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import quote, urlencode

from phonghoa_core.ioc import Ioc, IocType

IP_TYPES = frozenset({IocType.IPV4, IocType.IPV6})
HASH_TYPES = frozenset({IocType.MD5, IocType.SHA1, IocType.SHA256})
MINUTE = 60
DAY = 86_400


@dataclass(frozen=True)
class Provider:
    name: str
    label: str
    ioc_types: frozenset[IocType]
    key_env: str | None  # None = không cần khóa API
    limits: tuple[tuple[int, int], ...]  # (số lượt gọi tối đa, trong bao nhiêu giây)
    build: Callable[[Ioc, str | None], tuple[str, dict[str, str]]]
    parse: Callable[[dict], dict]


def _compact(data: dict) -> dict:
    """Bỏ trường rỗng để kết quả gọn khi hiển thị."""
    return {key: value for key, value in data.items() if value not in (None, "", [], {})}


# --- WHOIS qua RDAP (RFC 9083): JSON chuẩn, không cần khóa, rdap.org tự chuyển tới máy chủ của nhà đăng ký.
def _build_rdap(ioc: Ioc, _key: str | None) -> tuple[str, dict[str, str]]:
    kind = "domain" if ioc.type is IocType.DOMAIN else "ip"
    return f"https://rdap.org/{kind}/{quote(ioc.value, safe=':')}", {"Accept": "application/rdap+json"}


def _entity_name(doc: dict, role: str) -> str | None:
    for entity in doc.get("entities", []):
        if role in entity.get("roles", []):
            for item in (entity.get("vcardArray") or [None, []])[1]:
                if item[0] == "fn" and item[3]:
                    return item[3]
            return entity.get("handle")
    return None


def _parse_rdap(doc: dict) -> dict:
    events = {event.get("eventAction"): event.get("eventDate") for event in doc.get("events", [])}
    data = {
        "registered": events.get("registration"),
        "expires": events.get("expiration"),
        "registrar": _entity_name(doc, "registrar"),
        "registrant": _entity_name(doc, "registrant"),
        "status": doc.get("status", []),
    }
    if doc.get("objectClassName") == "ip network":
        data["network"] = doc.get("name")
        data["country"] = doc.get("country")
        data["range"] = f"{doc.get('startAddress')} - {doc.get('endAddress')}"
    return _compact(data)


# --- VirusTotal API v3: số engine báo độc hại.
_VT_PATHS = {IocType.DOMAIN: "domains", IocType.URL: "urls"}


def _build_virustotal(ioc: Ioc, key: str | None) -> tuple[str, dict[str, str]]:
    path = "ip_addresses" if ioc.type in IP_TYPES else _VT_PATHS.get(ioc.type, "files")
    ident = ioc.value
    if ioc.type is IocType.URL:  # VT định danh URL bằng base64url không có dấu "="
        ident = base64.urlsafe_b64encode(ioc.value.encode()).decode().rstrip("=")
    return f"https://www.virustotal.com/api/v3/{path}/{quote(ident, safe=':')}", {"x-apikey": key or ""}


def _parse_virustotal(doc: dict) -> dict:
    attrs = doc["data"]["attributes"]
    stats = attrs.get("last_analysis_stats", {})
    analysed = attrs.get("last_analysis_date")
    return _compact(
        {
            "malicious": int(stats.get("malicious", 0)),
            "suspicious": int(stats.get("suspicious", 0)),
            "engines": sum(value for value in stats.values() if isinstance(value, int)),
            "reputation": attrs.get("reputation"),
            "last_analysis": datetime.fromtimestamp(analysed, UTC).date().isoformat() if analysed else None,
        }
    )


# --- AbuseIPDB API v2: điểm tin cậy lạm dụng 0–100 của một IP.
def _build_abuseipdb(ioc: Ioc, key: str | None) -> tuple[str, dict[str, str]]:
    query = urlencode({"ipAddress": ioc.value, "maxAgeInDays": 90})
    return f"https://api.abuseipdb.com/api/v2/check?{query}", {"Key": key or "", "Accept": "application/json"}


def _parse_abuseipdb(doc: dict) -> dict:
    data = doc["data"]
    return _compact(
        {
            "confidence": int(data["abuseConfidenceScore"]),
            "reports": data.get("totalReports"),
            "country": data.get("countryCode"),
            "isp": data.get("isp"),
            "usage": data.get("usageType"),
            "tor": data.get("isTor") or None,
            "whitelisted": data.get("isWhitelisted") or None,
            "last_reported": data.get("lastReportedAt"),
        }
    )


# --- Shodan: cổng mở và lỗ hổng đã biết của một IP. Shodan chỉ nhận khóa qua query string.
def _build_shodan(ioc: Ioc, key: str | None) -> tuple[str, dict[str, str]]:
    query = urlencode({"key": key or "", "minify": "true"})
    return f"https://api.shodan.io/shodan/host/{quote(ioc.value, safe=':')}?{query}", {}


def _parse_shodan(doc: dict) -> dict:
    return _compact(
        {
            "ports": sorted(int(port) for port in doc.get("ports", [])),
            "hostnames": doc.get("hostnames", []),
            "org": doc.get("org"),
            "os": doc.get("os"),
            "vulns": sorted(doc.get("vulns", []))[:20],
            "last_update": doc.get("last_update"),
        }
    )


# --- GeoIP/ASN qua IPinfo Lite (miễn phí, cần token): quốc gia và ASN của IP.
def _build_geoip(ioc: Ioc, key: str | None) -> tuple[str, dict[str, str]]:
    url = f"https://api.ipinfo.io/lite/{quote(ioc.value, safe=':')}"
    return url, {"Authorization": f"Bearer {key or ''}", "Accept": "application/json"}


def _parse_geoip(doc: dict) -> dict:
    return _compact(
        {
            "country": doc.get("country_code"),
            "country_name": doc.get("country"),
            "asn": doc.get("asn"),
            "as_name": doc.get("as_name"),
            "as_domain": doc.get("as_domain"),
        }
    )


PROVIDERS: tuple[Provider, ...] = (
    Provider(
        "rdap",
        "WHOIS/RDAP",
        IP_TYPES | {IocType.DOMAIN},
        None,
        ((30, MINUTE),),
        _build_rdap,
        _parse_rdap,
    ),
    Provider("geoip", "GeoIP/ASN", IP_TYPES, "IPINFO_TOKEN", ((60, MINUTE),), _build_geoip, _parse_geoip),
    Provider(
        "virustotal",
        "VirusTotal",
        IP_TYPES | HASH_TYPES | {IocType.DOMAIN, IocType.URL},
        "VIRUSTOTAL_API_KEY",
        ((4, MINUTE), (500, DAY)),
        _build_virustotal,
        _parse_virustotal,
    ),
    Provider(
        "abuseipdb",
        "AbuseIPDB",
        IP_TYPES,
        "ABUSEIPDB_API_KEY",
        ((1000, DAY),),
        _build_abuseipdb,
        _parse_abuseipdb,
    ),
    Provider(
        "shodan", "Shodan", IP_TYPES, "SHODAN_API_KEY", ((1, 1), (1000, DAY)), _build_shodan, _parse_shodan
    ),
)
