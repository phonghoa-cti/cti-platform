"""Lệnh CLI làm giàu một IOC.

    python -m phonghoa_core.enrich <ioc> [--tlp TLP:GREEN] [--fixtures THƯ_MỤC] [--json]

Mặc định KHÔNG gọi mạng thật. Gọi thật: đặt PHONGHOA_ENRICH_LIVE=1 và khóa API trong biến môi trường.
--fixtures: đọc phản hồi mẫu (giả lập) từ thư mục, cache để trong RAM, không đụng cache thật.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

from phonghoa_core.enrich.engine import Enricher, EnrichmentReport, EnrichStore, fixture_fetch
from phonghoa_core.enrich.providers import PROVIDERS
from phonghoa_core.enrich.scoring import external_confirmations
from phonghoa_core.ioc import normalize

DB_ENV = "PHONGHOA_ENRICH_DB"
DEFAULT_DB = Path.home() / ".cache" / "phonghoa" / "enrich.sqlite"
LABELS = {item.name: item.label for item in PROVIDERS}


def format_report(report: EnrichmentReport) -> str:
    lines = [f"IOC: {report.ioc.display()} ({report.ioc.type.value}) · {report.tlp}"]
    for item in report.results:
        status = f"{item.status} (cache)" if item.cached else item.status
        detail = ", ".join(f"{key}={value}" for key, value in item.data.items()) or item.message
        lines.append(f"- {LABELS.get(item.provider, item.provider):<11} {status:<13} {detail}")
    names = external_confirmations(report)
    signal = f"+{len(names)} nguồn xác nhận ({', '.join(names)})" if names else "không cộng thêm"
    lines.append(f"Tác động điểm F04: {signal}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m phonghoa_core.enrich", description="Làm giàu một IOC (F03)"
    )
    parser.add_argument("ioc", help="IOC cần làm giàu, nhận cả dạng defang như evil[.]com")
    parser.add_argument("--tlp", default="TLP:CLEAR", help="mức TLP của IOC; AMBER/RED không gửi ra ngoài")
    parser.add_argument("--fixtures", type=Path, help="thư mục phản hồi mẫu (giả lập), không gọi mạng")
    parser.add_argument("--db", default=os.environ.get(DB_ENV, str(DEFAULT_DB)), help="tệp SQLite cache")
    parser.add_argument("--json", action="store_true", help="in JSON thay cho bảng chữ")
    args = parser.parse_args(argv)
    try:
        ioc = normalize(args.ioc)
    except ValueError as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 2
    if args.fixtures:
        fake_keys = {item.key_env: "fixture-not-a-key" for item in PROVIDERS if item.key_env}
        enricher = Enricher(EnrichStore(":memory:"), fetch=fixture_fetch(args.fixtures), env=fake_keys)
    else:
        enricher = Enricher(EnrichStore(args.db))
    report = enricher.enrich(ioc, args.tlp.strip().upper())
    print(json.dumps(asdict(report), ensure_ascii=False, indent=2) if args.json else format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
