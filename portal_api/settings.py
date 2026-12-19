"""Cấu hình fail-closed cho W05 API."""

from __future__ import annotations

import json
import math
import os
from collections.abc import Mapping
from dataclasses import InitVar, dataclass, field
from pathlib import Path
from types import MappingProxyType
from urllib.parse import urlsplit

from phonghoa_core.enrich import PROVIDERS
from phonghoa_core.enrich.engine import LIVE_ENV
from portal_api.export import DEFAULT_MIN_SCORE, MIN_SCORE_FLOOR

# Khóa API F03, chỉ đọc từ môi trường; không bao giờ in ra (repr=False).
ENRICH_KEY_ENVS = tuple(sorted({p.key_env for p in PROVIDERS if p.key_env}))
# W02 đọc ảnh chụp F07: scheduler ghi 5 phút/lần, nên quá 24 giờ chưa ghi lại coi như nguồn hỏng.
IOC_SNAPSHOT_MAX_AGE_HOURS = 24
IOC_SNAPSHOT_MAX_AGE_LIMIT = 24 * 30


class SettingsError(ValueError):
    """Cấu hình runtime thiếu hoặc không an toàn."""


_LOCAL_SETTINGS_GUARD = object()


def _https_origin(value: str, label: str) -> tuple[str, str]:
    if not isinstance(value, str) or not value:
        raise SettingsError(f"{label} bắt buộc")
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise SettingsError(f"{label} phải là HTTPS URL tin cậy")
    origin = f"{parsed.scheme}://{parsed.netloc}"
    return origin, parsed.path


def _portal_origin(value: str) -> str:
    origin, path = _https_origin(value, "PORTAL_ORIGIN")
    if path not in {"", "/"} or value.endswith("/"):
        raise SettingsError("PORTAL_ORIGIN chỉ được gồm scheme/host/port")
    return origin


def _loopback_origin(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise SettingsError("PORTAL_ORIGIN loopback bắt buộc")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as exc:
        raise SettingsError("PORTAL_ORIGIN loopback không hợp lệ") from exc
    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or port is None
        or parsed.netloc != f"127.0.0.1:{port}"
        or not 1 <= port <= 65535
        or parsed.path
        or parsed.query
        or parsed.fragment
    ):
        raise SettingsError("PORTAL_ORIGIN loopback phải là HTTP IPv4 chính xác")
    return value


@dataclass(frozen=True)
class Settings:
    """Giá trị cấu hình đã kiểm trước khi tạo app."""

    db_path: Path
    access_issuer: str
    access_audience: str
    access_jwks_url: str
    portal_origin: str
    roles_by_subject: Mapping[str, frozenset[str]]
    sqlite_timeout: float = 5.0
    jwks_timeout: float = 5.0
    jwks_cache_seconds: int = 300
    cve_feed_path: Path | None = None
    service_client_ids: frozenset[str] = frozenset()
    export_snapshot_path: Path | None = None
    export_min_score: int = DEFAULT_MIN_SCORE
    enrich_live: bool = False
    enrich_db_path: Path | None = None
    enrich_api_keys: Mapping[str, str] = field(default_factory=dict, repr=False)
    ioc_snapshot_path: Path | None = None
    ioc_snapshot_max_age_hours: int = IOC_SNAPSHOT_MAX_AGE_HOURS
    _local_guard: InitVar[object | None] = None

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        """Đọc cấu hình bắt buộc; không có dev fallback hoặc identity tự khai."""

        values = os.environ if env is None else env
        required = (
            "W05_DB_PATH",
            "CF_ACCESS_ISSUER",
            "CF_ACCESS_AUD",
            "CF_ACCESS_JWKS_URL",
            "PORTAL_ORIGIN",
            "W05_ROLES_JSON",
        )
        try:
            raw = {name: values[name] for name in required}
            role_values = json.loads(raw["W05_ROLES_JSON"])
            if not isinstance(role_values, dict):
                raise TypeError
            roles = {
                subject: frozenset(subject_roles)
                for subject, subject_roles in role_values.items()
                if isinstance(subject, str) and isinstance(subject_roles, list)
            }
            if len(roles) != len(role_values):
                raise TypeError
            sqlite_timeout = float(values.get("W05_SQLITE_TIMEOUT", "5"))
            jwks_timeout = float(values.get("W05_JWKS_TIMEOUT", "5"))
            jwks_cache_seconds = int(values.get("W05_JWKS_CACHE_SECONDS", "300"))
            cve_provider = values.get("W03_CVE_PROVIDER", "synthetic")
            cve_path = values.get("W03_CVE_FEED_PATH")
            if cve_provider not in ("synthetic", "imported") or (cve_provider == "imported" and not cve_path):
                raise ValueError("invalid CVE provider")
            if cve_provider == "synthetic" and cve_path is not None:
                raise ValueError("unexpected CVE feed path")
            service_ids = [item.strip() for item in values.get("CF_ACCESS_SERVICE_CLIENT_IDS", "").split(",")]
            min_score = values.get("F07_EXPORT_MIN_SCORE", str(DEFAULT_MIN_SCORE))
            if not min_score.isascii() or not min_score.isdigit():
                raise ValueError("invalid F07_EXPORT_MIN_SCORE")
            enrich_live = values.get(LIVE_ENV, "0")
            if enrich_live not in ("0", "1"):
                raise ValueError("invalid enrichment switch")
            max_age = values.get("W02_IOC_SNAPSHOT_MAX_AGE_HOURS") or str(IOC_SNAPSHOT_MAX_AGE_HOURS)
            if not max_age.isascii() or not max_age.isdigit():
                raise ValueError("invalid W02_IOC_SNAPSHOT_MAX_AGE_HOURS")
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise SettingsError("Thiếu hoặc sai cấu hình W05 API") from exc
        snapshot_path = values.get("F07_EXPORT_SNAPSHOT_PATH")
        enrich_db = values.get("PHONGHOA_ENRICH_DB")
        ioc_snapshot = values.get("W02_IOC_SNAPSHOT_PATH")
        return cls(
            db_path=Path(raw["W05_DB_PATH"]),
            access_issuer=raw["CF_ACCESS_ISSUER"],
            access_audience=raw["CF_ACCESS_AUD"],
            access_jwks_url=raw["CF_ACCESS_JWKS_URL"],
            portal_origin=raw["PORTAL_ORIGIN"],
            roles_by_subject=roles,
            sqlite_timeout=sqlite_timeout,
            jwks_timeout=jwks_timeout,
            jwks_cache_seconds=jwks_cache_seconds,
            cve_feed_path=Path(cve_path) if cve_provider == "imported" else None,
            service_client_ids=frozenset(item for item in service_ids if item),
            export_snapshot_path=Path(snapshot_path) if snapshot_path else None,
            export_min_score=int(min_score),
            enrich_live=enrich_live == "1",
            enrich_db_path=Path(enrich_db) if enrich_db else None,
            enrich_api_keys={
                name: values[name].strip() for name in ENRICH_KEY_ENVS if values.get(name, "").strip()
            },
            ioc_snapshot_path=Path(ioc_snapshot) if ioc_snapshot else None,
            ioc_snapshot_max_age_hours=int(max_age),
        )

    def enrich_env(self) -> dict[str, str]:
        """Biến môi trường đã kiểm cho `phonghoa_core.enrich.Enricher(env=...)`."""
        return {LIVE_ENV: "1" if self.enrich_live else "0", **self.enrich_api_keys}

    @classmethod
    def _for_local_integration(
        cls,
        *,
        db_path: Path,
        portal_origin: str,
        roles_by_subject: Mapping[str, frozenset[str]],
        ioc_snapshot_path: Path | None = None,
        ioc_snapshot_max_age_hours: int = IOC_SNAPSHOT_MAX_AGE_HOURS,
    ) -> Settings:
        """Tạo cấu hình test loopback qua factory sở hữu DB; không dùng cho production."""

        return cls(
            db_path=db_path,
            access_issuer="https://access.synthetic.test",
            access_audience="w05-local-integration",
            access_jwks_url="https://access.synthetic.test/certs",
            portal_origin=portal_origin,
            roles_by_subject=roles_by_subject,
            ioc_snapshot_path=ioc_snapshot_path,
            ioc_snapshot_max_age_hours=ioc_snapshot_max_age_hours,
            _local_guard=_LOCAL_SETTINGS_GUARD,
        )

    def __post_init__(self, _local_guard: object | None) -> None:
        issuer_origin, issuer_path = _https_origin(self.access_issuer, "CF_ACCESS_ISSUER")
        if issuer_path or self.access_issuer != issuer_origin:
            raise SettingsError("CF_ACCESS_ISSUER phải là origin HTTPS chính xác")
        jwks_origin, jwks_path = _https_origin(self.access_jwks_url, "CF_ACCESS_JWKS_URL")
        if jwks_origin != issuer_origin or not jwks_path:
            raise SettingsError("JWKS phải cùng origin với issuer và có path")
        if not isinstance(self.access_audience, str) or not self.access_audience.strip():
            raise SettingsError("CF_ACCESS_AUD bắt buộc")
        portal_origin = (
            _loopback_origin(self.portal_origin)
            if _local_guard is _LOCAL_SETTINGS_GUARD
            else _portal_origin(self.portal_origin)
        )
        if not isinstance(self.db_path, Path):
            object.__setattr__(self, "db_path", Path(self.db_path))
        if not isinstance(self.roles_by_subject, Mapping):
            raise SettingsError("roles_by_subject phải là mapping phía server")
        normalized: dict[str, frozenset[str]] = {}
        for subject, roles in self.roles_by_subject.items():
            if not isinstance(subject, str) or not subject.strip() or not isinstance(roles, frozenset):
                raise SettingsError("role mapping không hợp lệ")
            if not all(isinstance(role, str) and role for role in roles):
                raise SettingsError("role mapping không hợp lệ")
            normalized[subject] = roles
        for label, value in (("sqlite_timeout", self.sqlite_timeout), ("jwks_timeout", self.jwks_timeout)):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or value <= 0
            ):
                raise SettingsError(f"{label} phải là số hữu hạn dương")
        if (
            isinstance(self.jwks_cache_seconds, bool)
            or not isinstance(self.jwks_cache_seconds, int)
            or self.jwks_cache_seconds <= 0
        ):
            raise SettingsError("jwks_cache_seconds phải là số nguyên dương")
        self._check_f03_f07()
        object.__setattr__(self, "access_issuer", issuer_origin)
        object.__setattr__(self, "portal_origin", portal_origin)
        object.__setattr__(self, "roles_by_subject", MappingProxyType(normalized))

    def _check_f03_f07(self) -> None:
        ids = self.service_client_ids
        if not isinstance(ids, frozenset) or not all(
            isinstance(item, str) and item and not any(ch.isspace() or ch == "," for ch in item)
            for item in ids
        ):
            raise SettingsError("CF_ACCESS_SERVICE_CLIENT_IDS không hợp lệ")
        score = self.export_min_score
        if isinstance(score, bool) or not isinstance(score, int) or not MIN_SCORE_FLOOR <= score <= 100:
            raise SettingsError(f"F07_EXPORT_MIN_SCORE phải trong [{MIN_SCORE_FLOOR}, 100]")
        if not isinstance(self.enrich_live, bool):
            raise SettingsError("enrich_live phải là bool")
        hours = self.ioc_snapshot_max_age_hours
        if (
            isinstance(hours, bool)
            or not isinstance(hours, int)
            or not 1 <= hours <= IOC_SNAPSHOT_MAX_AGE_LIMIT
        ):
            raise SettingsError(
                f"W02_IOC_SNAPSHOT_MAX_AGE_HOURS phải trong [1, {IOC_SNAPSHOT_MAX_AGE_LIMIT}]"
            )
        for name in ("export_snapshot_path", "enrich_db_path", "ioc_snapshot_path"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, Path):
                object.__setattr__(self, name, Path(value))
        keys = self.enrich_api_keys
        if not isinstance(keys, Mapping) or not all(
            name in ENRICH_KEY_ENVS and isinstance(value, str) and value for name, value in keys.items()
        ):
            raise SettingsError("Khóa API F03 không hợp lệ")
        object.__setattr__(self, "enrich_api_keys", MappingProxyType(dict(keys)))
