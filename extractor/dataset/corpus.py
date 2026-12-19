"""Tải báo cáo trong manifest và trích văn bản (HTML/PDF → TXT) vào thư mục dữ liệu NGOÀI repo.

Chạy thật (có gọi mạng):
    python extractor/dataset/corpus.py --manifest extractor/dataset/corpus/manifest.csv \
        --data-dir E:/phonghoa-doan/data-corpus --network

Không có ``--network`` thì chỉ dùng bản đã tải (cache) hoặc tệp tự tải tay vào ``<data-dir>/thu-cong/``.
Trong repo chỉ commit manifest (URL, tiêu đề, ngôn ngữ, ngày truy cập, sha256 văn bản), không commit toàn văn.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import re
import sys
import time
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

REPO_ROOT = Path(__file__).resolve().parents[2]
for source_dir in (REPO_ROOT / "core", REPO_ROOT / "extractor"):
    if str(source_dir) not in sys.path:
        sys.path.insert(0, str(source_dir))

from phonghoa_extractor.local_ingest import LocalIngestError, ingest_local_file  # noqa: E402

USER_AGENT = "Mozilla/5.0 (compatible; corpus-fetch/1.0)"
MAX_BYTES = 8 * 1024 * 1024
MANUAL_SUFFIXES = (".pdf", ".html", ".htm", ".txt")
_SKIP_TAGS = {"script", "style", "noscript", "nav", "header", "footer", "aside", "svg", "iframe", "template"}
_BLOCK_TAGS = {
    "p", "div", "br", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "table",
    "section", "article", "main", "blockquote", "ul", "ol", "dd", "dt", "figcaption",
}  # fmt: skip
_CONTAINER_TAGS = {"article", "main"}


class _HtmlText(HTMLParser):
    """Gom chữ của trang; bỏ menu/script; nhớ riêng chữ trong từng <article>/<main>."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.in_title = False
        self.title = ""
        self.body: list[str] = []
        self.open_containers: list[list[str]] = []
        self.containers: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in _SKIP_TAGS:
            self.skip += 1
        elif tag == "title":
            self.in_title = not self.skip and not self.title.strip()
        elif tag in _CONTAINER_TAGS:
            self.open_containers.append([])
        if tag in _BLOCK_TAGS:
            self._emit("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS and self.skip:
            self.skip -= 1
        elif tag == "title":
            self.in_title = False
        elif tag in _CONTAINER_TAGS and self.open_containers:
            self.containers.append("".join(self.open_containers.pop()))
        if tag in _BLOCK_TAGS:
            self._emit("\n")

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title += data
        elif not self.skip:
            self._emit(re.sub(r"\s+", " ", data))

    def _emit(self, chunk: str) -> None:
        if self.skip:
            return
        self.body.append(chunk)
        for container in self.open_containers:
            container.append(chunk)


def html_to_text(html: str) -> tuple[str, str]:
    """Trả (tiêu đề, văn bản chính). Văn bản chính = <article>/<main> dài nhất, không có thì cả trang."""
    parser = _HtmlText()
    parser.feed(html)
    parser.close()
    containers = parser.containers + ["".join(chunk) for chunk in parser.open_containers]
    main = max(containers, key=len) if containers else "".join(parser.body)
    return " ".join(parser.title.split()), normalize_text(main)


def normalize_text(text: str) -> str:
    """LF, bỏ khoảng trắng cuối dòng, gộp nhiều dòng trống thành một (quy tắc raw của B15)."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\f", "\n").replace("\x00", "")
    lines = [" ".join(line.split()) for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"


def download(url: str, *, timeout: float = 30, attempts: int = 3) -> tuple[int, bytes]:
    """GET công khai, có timeout và retry backoff cho lỗi mạng/5xx. Không đăng nhập, không vượt chặn."""
    if urlsplit(url).scheme != "https":
        raise ValueError("chỉ nhận URL https")
    request = Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(attempts):
        try:
            with urlopen(request, timeout=timeout) as response:  # noqa: S310 - đã kiểm https
                return response.status, response.read(MAX_BYTES + 1)
        except HTTPError as error:
            if error.code < 500 or attempt == attempts - 1:
                return error.code, b""
        except (URLError, TimeoutError, OSError):
            if attempt == attempts - 1:
                return 0, b""
        time.sleep(2**attempt)
    return 0, b""


def extract(path: Path) -> tuple[str, str]:
    """Trích (tiêu đề, văn bản). PDF đi qua local_ingest (pypdf trong tiến trình con), tiêu đề PDF ghi tay."""
    raw = path.read_bytes()
    if raw.startswith(b"%PDF"):
        return "", normalize_text(ingest_local_file(path).canonical_text)
    decoded = raw.decode("utf-8", errors="replace")
    if path.suffix == ".txt":
        return "", normalize_text(decoded)
    return html_to_text(decoded)


def _cached(data_dir: Path, entry_id: str) -> Path | None:
    for folder in ("thu-cong", "raw"):
        for suffix in MANUAL_SUFFIXES:
            candidate = data_dir / folder / f"{entry_id}{suffix}"
            if candidate.is_file():
                return candidate
    return None


def process_entry(entry: dict[str, str], data_dir: Path, *, network: bool, refresh: bool = False) -> None:
    """Tải (nếu được phép) rồi trích văn bản cho một dòng manifest; ghi kết quả vào chính dòng đó."""
    source = None if refresh else _cached(data_dir, entry["id"])
    if source is None:
        if not network:
            entry["fetch_result"] = "chua-tai"
            return
        status, body = download(entry["url"])
        entry["http_status"] = str(status)
        if status != 200 or not body or len(body) > MAX_BYTES:
            entry["fetch_result"] = f"http-{status}" if status else "loi-mang"
            return
        source = data_dir / "raw" / f"{entry['id']}{'.pdf' if body.startswith(b'%PDF') else '.html'}"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(body)
        entry["retrieved_at"] = date.today().isoformat()
    try:
        title, text = extract(source)
    except LocalIngestError as error:
        entry["fetch_result"] = f"pdf-{error.code}"
        return
    if len(text.strip()) < 200:
        entry["fetch_result"] = "khong-co-chu"
        return
    target = data_dir / "text" / f"{entry['id']}.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    entry.update(
        fetch_result="ok" if source.parent.name == "raw" else "ok-thu-cong",
        format="pdf"
        if source.read_bytes()[:4] == b"%PDF"
        else ("txt" if source.suffix == ".txt" else "html"),
        text_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        text_chars=str(len(text)),
        title=entry["title"] or title,
        retrieved_at=entry["retrieved_at"] or date.today().isoformat(),
    )


def read_manifest(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader.fieldnames or []), list(reader)


def write_manifest(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summary(rows: list[dict[str, str]]) -> str:
    lines = ["| Ngôn ngữ | Tổng | Tải + trích được | Lỗi/chưa tải |", "|---|---:|---:|---:|"]
    for language in ("vi", "en"):
        group = [row for row in rows if row["language"] == language]
        ok = sum(row["fetch_result"].startswith("ok") for row in group)
        lines.append(f"| {language} | {len(group)} | {ok} | {len(group) - ok} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--network", action="store_true", help="cho phép tải từ Internet (mặc định TẮT)")
    parser.add_argument("--refresh", action="store_true", help="bỏ qua bản đã tải, tải lại")
    parser.add_argument("--only", default="", help="chỉ xử lý các id, cách nhau bằng dấu phẩy")
    args = parser.parse_args(argv)
    columns, rows = read_manifest(args.manifest)
    wanted = {item.strip() for item in args.only.split(",") if item.strip()}
    for row in rows:
        if not wanted or row["id"] in wanted:
            process_entry(row, args.data_dir, network=args.network, refresh=args.refresh)
            print(f"{row['id']}: {row['fetch_result']}", flush=True)
    write_manifest(args.manifest, columns, rows)
    print(summary(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
