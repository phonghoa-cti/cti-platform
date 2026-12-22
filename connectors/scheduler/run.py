"""Scheduler F01: chạy từng nguồn theo lịch riêng, rồi gộp IOC liên nguồn (F02).

Một lệnh, mặc định KHÔNG gọi mạng (đọc fixture):
    python -m connectors.scheduler.run --state-dir data/scheduler-demo
Chạy thật (chỉ nguồn có terms_confirmed = true trong sources.toml):
    python -m connectors.scheduler.run --live --state-dir data/scheduler

Mỗi lần gọi: nguồn nào tới hạn thì chạy, chưa tới hạn thì bỏ qua. Vì vậy cron/Task Scheduler chỉ cần
gọi lệnh này mỗi 5 phút, hoặc dùng --loop để tự lặp (cho service Docker Compose).
Kết quả nằm trong <state-dir>/bundles/: merged-iocs.json (Indicator gộp, kèm Malware/nhóm/kỹ thuật
và quan hệ `indicates` do nguồn ghi rõ) và bundle riêng từng nguồn.
Thêm --publish để đẩy merged-iocs.json vào OpenCTI, --sync-snapshot <tệp> để ghi ảnh chụp F07 từ OpenCTI
(cần OPENCTI_URL, OPENCTI_TOKEN; --dry-run chỉ in sẽ làm gì, không gọi OpenCTI).
"""

import argparse
import json
import logging
import os
import time
import tomllib
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from connectors.scheduler import opencti
from connectors.scheduler.jobs import JOBS, SOURCE_RELIABILITY, SOURCE_VALID_DAYS, Job
from connectors.scheduler.opencti_sync import COMPROMISED_LABEL
from connectors.scheduler.relations import add_links
from phonghoa_core import Allowlist, Ioc
from phonghoa_core.dedup import MergedIoc, build_bundle, indicator_id, merge, stix_time

LOG = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path(__file__).with_name("sources.toml")
MIN_INTERVAL_MINUTES = 5  # abuse.ch sinh feed mỗi 5 phút, không tải dày hơn
RETRY_BASE = 300  # lỗi lần 1 chờ 5 phút, sau đó gấp đôi
MAX_BACKOFF = 86400
LOCK_TTL = 7200  # khóa cũ hơn 2 giờ coi như tiến trình trước đã chết


@dataclass(frozen=True)
class SourceConfig:
    name: str
    interval: int  # giây
    terms_confirmed: bool
    fixture: Path | None  # None = nguồn chỉ chạy live


def load_config(path: Path = CONFIG, jobs: dict[str, Job] = JOBS) -> tuple[SourceConfig, ...]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    sources = []
    for name, item in data["sources"].items():
        if name not in jobs:
            raise ValueError(f"Nguồn {name!r} chưa có job trong jobs.py")
        minutes = int(item["interval_minutes"])
        if minutes < MIN_INTERVAL_MINUTES:
            raise ValueError(f"Nguồn {name!r}: interval_minutes phải >= {MIN_INTERVAL_MINUTES}")
        fixture = item.get("fixture")
        sources.append(
            SourceConfig(
                name, minutes * 60, item.get("terms_confirmed") is True, ROOT / fixture if fixture else None
            )
        )
    return tuple(sources)


def backoff_seconds(failures: int) -> int:
    return min(RETRY_BASE * 2 ** (failures - 1), MAX_BACKOFF)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds")


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _dump(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _acquire(path: Path) -> bool:
    """Khóa bằng tệp tạo độc quyền (O_EXCL): lần chạy sau thấy khóa thì thoát, không chạy chồng."""
    for _ in range(2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                if time.time() - path.stat().st_mtime < LOCK_TTL:
                    return False
            except FileNotFoundError:
                continue
            # ponytail: hai tiến trình cùng gặp khóa quá hạn có thể cùng xóa; đủ cho cron 5 phút.
            path.unlink(missing_ok=True)
            continue
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return True
    return False


@contextmanager
def _lock(path: Path) -> Iterator[bool]:
    acquired = _acquire(path)
    try:
        yield acquired
    finally:
        if acquired:
            path.unlink(missing_ok=True)


def _load_state(state_dir: Path, mode: str) -> dict[str, Any]:
    path = state_dir / "state.json"
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"mode": mode, "sources": {}}
    if state.get("mode") != mode:
        # Không trộn dữ liệu fixture (giả lập) với dữ liệu thật trong cùng một thư mục.
        raise ValueError(f"Thư mục trạng thái đang dùng cho chế độ {state.get('mode')!r}")
    return state


def _skip_reason(source: SourceConfig, job: Job, live: bool) -> str | None:
    if live and not source.terms_confirmed:
        return "skipped_terms"
    if not live and source.fixture is None:
        return "skipped_live_only"
    if live and job.key_env and not os.environ.get(job.key_env, "").strip():
        LOG.warning("%s: bỏ qua vì chưa đặt %s (không tải nặc danh)", source.name, job.key_env)
        return "skipped_no_key"
    return None


def _run_source(
    source: SourceConfig, job: Job, entry: dict, state_dir: Path, live: bool, now: datetime
) -> str:
    if entry.get("next_run") and now < datetime.fromisoformat(entry["next_run"]):
        return "not_due"
    entry["last_run"] = _iso(now)
    cache = state_dir / "cache" / f"{source.name}.raw"
    try:
        if live:
            raw, entry["validators"] = job.fetch(entry.get("validators", {}), state_dir / "bundles")
        else:
            raw = source.fixture.read_bytes()
        status = "ok" if raw is not None else "not_modified"
        raw = raw if raw is not None else cache.read_bytes()
        parsed = job.parse(raw, not live)
        _atomic_write(cache, raw)
        if parsed.bundle is not None:
            _atomic_write(state_dir / "bundles" / f"{source.name}.json", _dump(parsed.bundle))
    except Exception as exc:
        failures = entry.get("failures", 0) + 1
        next_run = now + timedelta(seconds=backoff_seconds(failures))
        # Bỏ ETag/Last-Modified để lần sau tải lại đầy đủ; chỉ ghi tên lỗi, không ghi URL hay khóa.
        entry.pop("validators", None)
        entry.update(status="error", error=type(exc).__name__, failures=failures, next_run=_iso(next_run))
        LOG.warning(
            "%s lỗi (%s), lần %s; thử lại lúc %s", source.name, type(exc).__name__, failures, next_run
        )
        return "error"
    entry.pop("error", None)
    next_run = now + timedelta(seconds=source.interval)
    entry.update(
        status=status, records=parsed.records, failures=0, last_success=_iso(now), next_run=_iso(next_run)
    )
    LOG.info("%s: %s, %s bản ghi", source.name, status, parsed.records)
    return status


def _set_valid_until(bundle: dict[str, Any], merged: Sequence[MergedIoc]) -> None:
    """Ghi valid_until cho Indicator có nguồn công bố thời hạn IOC (SOURCE_VALID_DAYS)."""
    until = {}
    for item in merged:
        ends = [
            s.last_seen + timedelta(days=SOURCE_VALID_DAYS[s.source])
            for s in item.sightings
            if s.source in SOURCE_VALID_DAYS
        ]
        if ends:
            until[indicator_id(item.ioc)] = stix_time(max(ends))
    for obj in bundle["objects"]:
        if obj["id"] in until:
            obj["valid_until"] = until[obj["id"]]


def _label_compromised(bundle: dict[str, Any], compromised: set[Ioc]) -> None:
    ids = {indicator_id(ioc) for ioc in compromised}
    for obj in bundle["objects"]:
        if obj["id"] in ids:
            obj["labels"] = [*obj.get("labels", ()), COMPROMISED_LABEL]


def _write_merged(sources: Sequence[SourceConfig], jobs: dict[str, Job], state_dir: Path, live: bool) -> None:
    sightings, links, compromised = [], [], set()
    for source in sources:
        cache = state_dir / "cache" / f"{source.name}.raw"
        if jobs[source.name].merges and cache.exists():
            parsed = jobs[source.name].parse(cache.read_bytes(), not live)
            sightings += parsed.sightings
            links += parsed.links
            compromised |= parsed.compromised
    allowlist = Allowlist.default()
    kept = [s for s in sightings if not allowlist.contains(s.ioc)]
    merged = merge(kept)
    bundle = build_bundle(merged, synthetic=not live)
    _set_valid_until(bundle, merged)
    _label_compromised(bundle, compromised)
    bundle = add_links(bundle, links, synthetic=not live)  # tính lại ID bundle trên nội dung cuối
    _atomic_write(state_dir / "bundles" / "merged-iocs.json", _dump(bundle))
    LOG.info(
        "Gộp liên nguồn: %s bản ghi vào -> %s Indicator (bỏ %s IOC thuộc allowlist)",
        len(kept),
        len(merged),
        len(sightings) - len(kept),
    )


def run_once(
    sources: Sequence[SourceConfig],
    state_dir: Path,
    *,
    live: bool,
    now: datetime,
    jobs: dict[str, Job] = JOBS,
    only: Sequence[str] = (),
    after: Callable[[Path, dict, datetime], dict[str, str]] | None = None,
) -> dict[str, str] | None:
    """Chạy các nguồn tới hạn; trả về trạng thái từng nguồn, hoặc None nếu lần chạy khác đang giữ khóa.

    `after` (bước OpenCTI) chạy trong cùng khóa, sau khi gộp, trước khi lưu state.
    """
    state_dir.mkdir(parents=True, exist_ok=True)
    with _lock(state_dir / "scheduler.lock") as acquired:
        if not acquired:
            LOG.warning("Lần chạy trước chưa xong (đang giữ khóa); bỏ qua lần này")
            return None
        state = _load_state(state_dir, "live" if live else "fixture")
        results = {}
        for source in sources:
            if only and source.name not in only:
                continue
            entry = state["sources"].setdefault(source.name, {})
            results[source.name] = _skip_reason(source, jobs[source.name], live) or _run_source(
                source, jobs[source.name], entry, state_dir, live, now
            )
        if {"ok", "not_modified"} & set(results.values()) or not (state_dir / "bundles").exists():
            _write_merged(sources, jobs, state_dir, live)
        if after is not None:
            results.update(after(state_dir, state, now))
        _atomic_write(state_dir / "state.json", _dump(state))
        return results


def _sleep_seconds(state_dir: Path, now: datetime) -> float:
    path = state_dir / "state.json"
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"sources": {}}
    due = [datetime.fromisoformat(e["next_run"]) for e in state["sources"].values() if e.get("next_run")]
    wait = (min(due) - now).total_seconds() if due else 3600
    return min(max(wait, 60), 3600)


def _arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scheduler thu thập F01 - Phong Hỏa")
    parser.add_argument("--state-dir", required=True, type=Path)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--live", action="store_true", help="gọi nguồn thật (mặc định đọc fixture)")
    parser.add_argument("--only", action="append", default=[], help="chỉ chạy nguồn này (lặp lại được)")
    parser.add_argument("--loop", action="store_true", help="chạy mãi, ngủ tới nguồn tới hạn kế tiếp")
    parser.add_argument("--publish", action="store_true", help="đẩy merged-iocs.json vào OpenCTI")
    parser.add_argument(
        "--sync-snapshot", type=Path, help="ghi ảnh chụp F07 từ Indicator OpenCTI vào tệp này"
    )
    parser.add_argument("--dry-run", action="store_true", help="chỉ in sẽ đẩy gì, không gọi OpenCTI")
    return parser.parse_args(argv)


def _opencti_step(args: argparse.Namespace) -> Callable[[Path, dict, datetime], dict[str, str]] | None:
    if not (args.publish or args.sync_snapshot):
        if args.dry_run:
            raise ValueError("--dry-run chỉ dùng cùng --publish hoặc --sync-snapshot")
        return None
    client = None if args.dry_run else opencti.OpenCti.from_env()
    connector_id = os.environ.get("PHONGHOA_CONNECTOR_ID", "").strip() or opencti.DEFAULT_CONNECTOR_ID

    def step(state_dir: Path, state: dict, now: datetime) -> dict[str, str]:
        return opencti.run_step(
            state_dir,
            state,
            now,
            client=client,
            publish_bundle=args.publish,
            dry_run=args.dry_run,
            snapshot=args.sync_snapshot,
            connector_id=connector_id,
            reliability_by_source=SOURCE_RELIABILITY,
        )

    return step


def main(argv: list[str] | None = None) -> int:
    args = _arguments(argv)
    try:
        sources = load_config(args.config)
        unknown = set(args.only) - {s.name for s in sources}
        if unknown:
            raise ValueError(f"Nguồn không có trong cấu hình: {sorted(unknown)}")
        after = _opencti_step(args)
        while True:
            now = datetime.now(UTC)
            results = run_once(sources, args.state_dir, live=args.live, now=now, only=args.only, after=after)
            if not args.loop:
                break
            time.sleep(_sleep_seconds(args.state_dir, datetime.now(UTC)))
    except (OSError, ValueError, KeyError, tomllib.TOMLDecodeError) as exc:
        LOG.error("Scheduler dừng: %s", exc)
        return 2
    print(json.dumps(results, ensure_ascii=False))
    return 1 if results and "error" in results.values() else 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    raise SystemExit(main())
