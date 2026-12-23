# Bàn giao — Phong Hỏa (23/12/2026)

Từ khoảng 02/01/2027 nhóm tự làm tiếp, không còn trợ lý AI. Đóng băng 31/01/2027, nộp 27/02/2027.
Việc còn lại, ai làm, lệnh và cổng kiểm: [docs/huong-dan/viec-con-lai.md](huong-dan/viec-con-lai.md).
Đọc thêm: `AGENTS.md`, `docs/LUONG-HE-THONG.md`, `thesis/README.md`; sửa hình của quyển: `thesis/hinh/nguon/README.md`.

## Tình trạng tính năng (dòng F01, F02, F05, F06, F07 kiểm ngày 23/12/2026; còn lại 19/12/2026)
| Mã | Đã có | Chưa có / giới hạn |
|---|---|---|
| F01 Thu thập | `connectors/scheduler`: lịch, khóa, ETag, backoff; nguồn Feodo, CERT-FR, IPsum, ThreatFox (IOC), MST, VSEC (tin Việt), CVE. Đã chạy live và đẩy vào OpenCTI lab | Mới 4 feed IOC (yêu cầu ≥5; URLhaus có connector nhưng đang tắt chờ duyệt điều khoản, OTX cần khóa). ThreatFox chỉ dùng trong lab. MST/VSEC mới chạy fixture. Chưa chạy cron nhiều ngày |
| F02 Chuẩn hóa, khử trùng | `core/phonghoa_core` (`ioc.py`, `dedup.py`), ID tất định, gộp liên nguồn; mỗi IOC có tham chiếu và mốc thời gian riêng (kiểm trên lab) | IOC nạp trước bản sửa mà không còn trong feed dùng `valid_from` làm mốc |
| F03 Làm giàu | `core/phonghoa_core/enrich`: rdap, geoip, virustotal, abuseipdb, shodan; cache, hạn mức, chặn TLP; khối trên `/tra-cuu` | Chưa chạy với khóa API thật |
| F04 Chấm điểm | `scoring.py`: điểm 0–100, suy giảm, allowlist | `penalize_false_positive` có hàm nhưng chưa nối vào luồng nào |
| F05 Tra cứu, API | `GET /api/ioc`, hậu kiểm TLP theo vai | Có adapter đọc ảnh chụp F07 (`portal_api/snapshot_lookup.py`), chưa truy vấn OpenCTI trực tiếp; chưa giới hạn 60 lượt/phút; chưa tra theo lô |
| F06 Bảng điều khiển | `GET /api/dashboard`, `/bang-dieu-khien`; đọc ảnh chụp F07; khối mã độc/nhóm/kỹ thuật (cửa sổ 30 ngày) | Khối mã độc và heatmap đã có dữ liệu thật; khối nhóm tấn công phụ thuộc nguồn có ghi nhóm. Heatmap thu gọn mỗi chiến thuật, bấm để xem hết |
| F07 Xuất | Blocklist TXT/CSV, Suricata, Sigma, TAXII 2.1 chỉ đọc, `/xuat-du-lieu`; lab xuất 6.750 IOC ở ngưỡng 20 | Chưa chạy `suricata -T`, `sigma check`; chưa thử service token Cloudflare thật; TAXII chưa có manifest/versions |
| F08 Phân quyền, TLP | `portal_api/auth.py`: JWT Cloudflare Access, vai it/analyst/admin/export, chặn TLP:AMBER/RED với IT | Chưa cấu hình Cloudflare Access, HTTPS, JWKS thật |
| W01 `/tong-quan` | Trang chỉ đọc `/api/cves`, có bản `/mau` | Chưa có số IOC theo thời gian, Wazuh, top ATT&CK |
| W02 `/tra-cuu` | Tra cứu + làm giàu, bản `/mau` | Phụ thuộc giới hạn F05 |
| W03 `/lo-hong` | CVE theo công nghệ, KEV/EPSS, trạng thái xử lý, `status-view` | Chỉ khớp tên sản phẩm, chưa xét phiên bản |
| W04 `/tai-san` | Domain/CIDR, công nghệ, CSV | — |
| W05 `/duyet` | Duyệt/từ chối nháp, audit bất biến, xuất STIX 2.1 | Chưa nhập bundle vào OpenCTI |
| A01 Trợ lý | `mcp-server/phonghoa_mcp` (8 công cụ chỉ đọc, có `OpenCtiSource`), `mcp-server/hermes_bot` (bot Telegram Python riêng) | Mặc định fixture; chưa chạy Telegram hay OpenCTI thật; không phải Hermes Agent upstream |
| X01 Extractor | `extractor/`: C1 regex (số thật trên 44 bài và AnnoCTR), C2–C4 qua adapter LLM, kiểm bằng chứng, chống injection, bộ đánh giá chương 4 | Chưa có LLM nên C2–C4 "không khả dụng"; corpus chưa có nhãn gold |

Đã cắt khỏi phạm vi: F12 (Wazuh), F13, F16, F17, phần còn lại F18. Việc cắt F12, F13 còn chờ giảng viên hướng dẫn xác nhận.

## Quyết định đã chốt
- OpenCTI CE làm lõi, không dùng mã Enterprise (ADR 0001, 0018).
- Làm giàu: VirusTotal ≥3 engine, AbuseIPDB ≥75, tính như một nguồn độ tin C = 0,6.
- Admiralty B cho Feodo và CERT-FR.
- Ngưỡng xuất mặc định 60 (chỉnh 20–100); mức 20 chỉ dùng trên lab và trong test.
- F07 fail-closed khi không ghi được audit. TAXII do portal tự cung cấp, không dùng TAXII của OpenCTI.
- Cửa sổ 30 ngày của khối mã độc/heatmap giữ nguyên.
- Corpus 44 bài (22 vi, 22 en); AnnoCTR chỉ chấm TTP; chỉ commit nhãn gold, không commit văn bản bài.
- Trợ lý chỉ đọc và đề xuất; mọi hành động do người duyệt ở W05.

## Chạy nhanh
**Cổng test** (thư mục gốc repo, đã cài các tệp `*.lock` như `.github/workflows/ci.yml`):
```bash
ruff check . && ruff format --check .
python -m pytest -q
cd portal/web && npm ci && npx vitest run --maxWorkers=2 && npx tsc --noEmit && npx eslint . && npm run build
```
**Demo không cần lab** (dữ liệu giả lập): trong `portal/web` chạy `npm run dev -- --port 3002`, mở
`/duyet/mau`, `/bang-dieu-khien/mau`, `/tra-cuu/mau`, `/xuat-du-lieu`. Gom feed bằng fixture:
`PYTHONPATH=core python -m connectors.scheduler.run --state-dir data/scheduler`.
Kịch bản demo từng bước nằm trong bộ bảo vệ (thư mục `BAO_VE`, ngoài repo).

**Lab OpenCTI** (Ubuntu/WSL, cần `deploy/demo/.env` sao từ `.env.example`), chi tiết ở
[chay-lab-dau-cuoi.md](huong-dan/chay-lab-dau-cuoi.md):
```bash
make config && make up      # bật OpenCTI + MITRE + CISA KEV, chờ 2–5 phút
make smoke                  # 8 mục, không ghi dữ liệu
make smoke-e2e              # GHI dữ liệu vào OpenCTI lab
docker compose --env-file deploy/demo/.env -f deploy/demo/compose.yml -f deploy/demo/compose.mitre.yml -f deploy/demo/compose.kev.yml stop
```

## KHÔNG được làm
- Không `docker compose down -v`, `docker volume rm`, `docker system prune --volumes`: mất toàn bộ dữ liệu OpenCTI.
- Không commit, in hay dán `.env`, token, khóa API. Khóa chỉ đặt qua biến môi trường.
- Không gửi dữ liệu TLP:AMBER/RED ra ngoài máy (LLM cloud, Telegram, xuất F07). Không gỡ cổng chặn TLP.
- Không commit văn bản bài báo của corpus hay bảng gán nhãn CSV (bản quyền của nguồn). Repo công khai.
- Không đổi prompt, model hay ngưỡng sau khi đã xem số trên split `test`.
- Không ghi số dự kiến vào quyển như kết quả đã đạt; chỗ chưa có số giữ marker.
