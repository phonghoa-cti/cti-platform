"""Dựng lại hình của quyển từ nguồn trong thư mục này ra ../<tên>.png (không gửi gì ra Internet).

    python thesis/hinh/nguon/dung_hinh.py                 # dựng mọi hình
    python thesis/hinh/nguon/dung_hinh.py hinh-3-9-trang-thai-duyet

.mmd dựng bằng mermaid-cli (npx tự tải lần đầu), .svg và ket-qua/*.txt chụp bằng Edge/Chrome có sẵn.
Cuối mỗi dòng in cỡ chữ thật khi ảnh đặt rộng 16 cm, cao tối đa 23 cm trên giấy A4; dưới 6,5 pt là khó đọc.
"""

import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
MERMAID = "@mermaid-js/mermaid-cli@12.2.0"
SCALE = 3
BROWSERS = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "google-chrome",
    "chromium",
    "chromium-browser",
    "microsoft-edge",
)


def browser() -> str:
    for name in (os.environ.get("TRINH_DUYET"), *BROWSERS):
        if name and (found := shutil.which(name)):
            return found
    raise SystemExit("Không thấy Edge/Chrome; đặt biến TRINH_DUYET trỏ tới tệp chạy của trình duyệt")


def png_size(path: Path) -> tuple[int, int]:
    return struct.unpack(">II", path.read_bytes()[16:24])


def screenshot(page: str, width: int, height: int, target: Path, tmp: Path) -> None:
    source = tmp / "trang.html"
    source.write_text(page, encoding="utf-8")
    subprocess.run(
        [
            browser(),
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--user-data-dir={tmp / 'ho-so'}",
            f"--force-device-scale-factor={SCALE}",
            f"--window-size={width},{height}",
            f"--screenshot={target}",
            source.as_uri(),
        ],
        check=True,
        capture_output=True,
        timeout=90,
    )


def from_svg(source: Path, target: Path, tmp: Path) -> None:
    svg = source.read_text(encoding="utf-8")
    width, height = (int(n) for n in re.search(r'viewBox="0 0 (\d+) (\d+)"', svg).groups())
    page = f'<!doctype html><meta charset="utf-8"><style>body{{margin:0}}svg{{display:block}}</style>{svg}'
    screenshot(page, width, height, target, tmp)


def from_text(source: Path, target: Path, tmp: Path) -> None:
    lines = source.read_text(encoding="utf-8").rstrip("\n").split("\n")
    longest = max(map(len, lines))
    if longest > 104:
        raise SystemExit(f"{source.name}: dòng dài {longest} ký tự, tối đa 104 để còn đọc được")
    rows = []
    for line in lines:
        style = "title" if line.startswith("# ") else "cmd" if line.startswith("$ ") else ""
        rows.append(f'<div class="{style}">{html.escape(line.removeprefix("# ")) or "&nbsp;"}</div>')
    page = f"""<!doctype html><meta charset="utf-8"><style>
    body{{margin:0;background:#fff;color:#000;font:14px/20px Consolas,"DejaVu Sans Mono",monospace}}
    main{{padding:12px 14px;border:1px solid #555;box-sizing:border-box;height:100vh}}
    div{{white-space:pre;height:20px}} .title,.cmd{{font-weight:700}} .title{{background:#e6e6e6}}
    </style><main>{"".join(rows)}</main>"""
    screenshot(page, max(560, round(longest * 7.75) + 34), len(lines) * 20 + 26, target, tmp)


def from_mermaid(source: Path, target: Path, tmp: Path) -> None:
    settings = tmp / "puppeteer.json"
    settings.write_text(json.dumps({"executablePath": browser()}), encoding="utf-8")
    npx = shutil.which("npx") or sys.exit("Cần Node.js (lệnh npx)")
    command = [npx, "-y", MERMAID, "-q", "-p", str(settings), "-c", str(HERE / "mermaid.json")]
    command += ["-b", "white", "-s", str(SCALE), "-i", str(source), "-o", str(target)]
    env = {**os.environ, "PUPPETEER_SKIP_DOWNLOAD": "1"}
    done = subprocess.run(command, capture_output=True, encoding="utf-8", env=env, timeout=300)
    if done.returncode:
        raise SystemExit(f"{source.name}: mermaid báo lỗi\n{done.stderr[-1500:]}")


def main() -> int:
    sources = sorted([*HERE.glob("*.mmd"), *HERE.glob("*.svg"), *HERE.glob("ket-qua/*.txt")])
    wanted = set(sys.argv[1:])
    if unknown := wanted - {s.stem for s in sources}:
        raise SystemExit(f"Không có nguồn: {', '.join(sorted(unknown))}")
    render = {".mmd": from_mermaid, ".svg": from_svg, ".txt": from_text}
    for source in sources:
        if wanted and source.stem not in wanted:
            continue
        target = OUT / f"{source.stem}.png"
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            render[source.suffix](source, target, Path(tmp))
        width, height = (n / SCALE for n in png_size(target))
        cm = min(16, 23 * width / height)
        font = 14 if source.suffix == ".txt" else 16
        pt = font * cm / width * 28.35
        print(f"{target.name}: {width:.0f}x{height:.0f}, đặt rộng {cm:.1f} cm, chữ {pt:.1f} pt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
