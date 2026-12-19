# Phong Hỏa

> A threat intelligence platform for Vietnamese SMEs, built on OpenCTI, with an LLM-based report extractor
> and an AI analyst assistant (MCP + Telegram). Graduation project, 2026–2027.

Phong hỏa đài là những tháp đốt lửa báo giặc: trạm này thấy thì trạm sau truyền tiếp.
Phong Hỏa làm điều tương tự với thông tin về mối đe dọa mạng cho doanh nghiệp vừa và nhỏ.

## Trạng thái hiện tại (19/12/2026)
- Đã có và có test: thu thập feed theo lịch (Feodo, CERT-FR, IPsum; MST, VSEC ở fixture), gộp liên nguồn, chấm điểm, làm giàu, bảy màn portal, xuất blocklist/Suricata/Sigma/TAXII 2.1, extractor X01 với bộ đánh giá chương 4, MCP và bot Telegram ở chế độ fixture.
- Đã chạy trên lab OpenCTI: feed → OpenCTI → ảnh chụp F07 → blocklist và TAXII (`make smoke-e2e`).
- Chưa xong: nhãn gold của corpus, C2–C4 với LLM cục bộ, khảo sát SUS, Cloudflare Access/HTTPS thật, hình và số còn thiếu trong `thesis/`.
- Tình trạng từng tính năng: [docs/HANDOFF.md](docs/HANDOFF.md). Việc còn lại, lệnh và hạn: [docs/huong-dan/viec-con-lai.md](docs/huong-dan/viec-con-lai.md).

## Cấu trúc repo
- `core/` — thư viện lõi `phonghoa_core` dùng chung cho connector và extractor.
- `extractor/` — AI extractor X01, `ingest_queue`, xuất STIX 2.1 và bộ kiểm định dữ liệu.
- `portal/web/` — giao diện SME (Next.js, TypeScript, Tailwind, tiếng Việt / English).
- `portal_api/` — API backend (FastAPI + SQLite).
- `tools/local_integration/` — gateway Node.js và harness kiểm thử tích hợp cục bộ.
- `deploy/` — cấu hình Docker Compose tham khảo và gói `deploy/demo/` cho OpenCTI.
- `docs/` — quy ước (`AGENTS.md`), đặc tả (`specs/`), ADR (`adr/`), hướng dẫn (`huong-dan/`), tiến độ (`PROGRESS.md`) và hồ sơ bàn giao (`reports/`).
- `connectors/` — `common/` (fetch, Article, xuất STIX dùng chung), `mst/` và `vsec/` (nguồn tiếng Việt, chạy ngoại tuyến bằng fixture, live mặc định tắt), `playbook/` (luật ngoại tuyến F19).
- `mcp-server/` — `phonghoa_mcp/` (máy chủ MCP chỉ đọc, mặc định đọc fixture giả lập) và `hermes_bot/` (bot Telegram Hermes); xem `mcp-server/README.md`.
- `thesis/` — quyển báo cáo theo chương; cách biên tập và marker ở `thesis/README.md`.

## Kiểm thử nhanh tại máy local
- **Python (từ thư mục gốc repo, cần cài `requirements-api.lock`, `requirements-stix-test.lock`, `extractor/requirements-local-ingest.lock`):**
  ```bash
  ruff check . && ruff format --check .
  python -m pytest
  ```
- **Frontend (`portal/web/`):**
  ```bash
  cd portal/web
  npm ci
  npm test
  npm run typecheck && npm run lint && npm run build
  ```
- **Smoke test lab OpenCTI (Ubuntu/WSL, stack `deploy/demo` đang chạy):** `make smoke` (hoặc `bash scripts/smoke_opencti.sh` nếu chưa có Make) kiểm stack healthy, HTTP 200 ở loopback, đăng nhập API admin (đọc `.env`, không in secret), số Attack-Pattern/Vulnerability, worker có tối đa 3 ERROR kết nối nhất thời trong 5 phút (0 lỗi import hoặc lỗi chưa phân loại), `portal_api` trả 200 ở `/api/cves` (fixture tổng hợp) và playbook dry-run ra đúng 1 cảnh báo. In PASS/FAIL từng mục, exit ≠ 0 nếu có FAIL. Đổi thư mục stack bằng `DEMO_DIR=...`, Python bằng `PYTHON=...` (mặc định `.venv/bin/python`).

## Tài liệu đọc tiếp
1. [AGENTS.md](AGENTS.md) — quy ước cho người và AI agent.
2. [docs/HANDOFF.md](docs/HANDOFF.md) & [docs/huong-dan/viec-con-lai.md](docs/huong-dan/viec-con-lai.md) — bàn giao và việc còn lại; lịch sử ở [docs/PROGRESS.md](docs/PROGRESS.md).
3. [docs/reports/2026-11-12-stop/README.md](docs/reports/2026-11-12-stop/README.md) — hồ sơ chi tiết khi tạm dừng 12/11/2026.
4. [tools/local_integration/README.md](tools/local_integration/README.md) — cách chạy các ma trận tích hợp cục bộ.
5. [deploy/README.md](deploy/README.md) — hướng dẫn triển khai lab trên Ubuntu 16 GB RAM.
