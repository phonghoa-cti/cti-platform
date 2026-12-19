# PHỤ LỤC

## Phụ lục A. Hướng dẫn cài đặt và chạy

Các lệnh dưới đây chạy từ thư mục gốc kho mã nguồn [18]. Không ghi khóa API, token hay mật khẩu vào tệp được commit; giá trị bí mật chỉ đặt qua biến môi trường hoặc tệp `.env` cục bộ trên máy chạy.

### A.1. Yêu cầu hệ thống

- Python 3.12 và Node.js từ 22.12 trở lên.
- Docker Engine và Docker Compose cho lab OpenCTI (Ubuntu, hoặc WSL Ubuntu 24.04 trên Windows).
- Máy lab dự kiến: CPU i3, 16 GB RAM. Ngân sách RAM dự kiến theo hướng dẫn triển khai của dự án được tóm tắt ở Bảng A.1.

| Thành phần | Giới hạn dự kiến |
|---|---|
| Elasticsearch | Container 4 GB, heap JVM 2 GB (cấu hình deploy/demo) |
| OpenCTI platform | Container 3 GB, heap Node.js 2.048 MiB |
| Redis | 1 GB |
| RabbitMQ | 512 MB |
| Kho S3 | 256 MB |
| Worker | 512 MB mỗi worker |
| Connector | 256 MB mỗi connector, bật tối đa 4–5 connector |
| Máy chủ MCP và bot | 1 GB |
| Hệ điều hành và dự phòng | Khoảng 3 GB |

*Bảng A.1 — Ngân sách RAM dự kiến; cần điều chỉnh theo số đo thực tế.*

### A.2. Cài môi trường Python và chạy kiểm thử

```bash
python -m venv .venv
# Kích hoạt môi trường ảo theo hệ điều hành, sau đó:
pip install -r requirements-api.lock -r requirements-stix-test.lock \
  -r extractor/requirements-local-ingest.lock -r mcp-server/requirements.lock
ruff check . && ruff format --check .
python -m pytest
```

Ba ca kiểm catalog ATT&CK chính thức chỉ chạy khi biến môi trường `PHONGHOA_ATTACK_OFFICIAL_SNAPSHOT` trỏ tới snapshot v20.1 đã ghim.

### A.3. Portal

```bash
cd portal/web
npm ci
npx tsc --noEmit
npx vitest run
npm run build
```

Bộ kiểm tích hợp cục bộ (API, gateway và trình duyệt với dữ liệu tổng hợp) nằm ở `tools/local_integration/`, hướng dẫn trong README của thư mục này.

### A.4. Lab OpenCTI

```bash
sudo sysctl -w vm.max_map_count=1048575
cd deploy/demo
cp .env.example .env   # nhập secret trên máy lab, không commit
docker compose --env-file .env -f compose.yml config --quiet
docker compose --env-file .env -f compose.yml -f compose.mitre.yml config --quiet
```

Sau khi kiểm cấu hình, khởi động lõi, chờ các dịch vụ ở trạng thái khỏe rồi mới bật connector MITRE theo trình tự nghiệm thu trong `deploy/demo/README.md`. OpenCTI chỉ mở cổng trên địa chỉ loopback. Bộ smoke test tám mục chạy bằng `scripts/smoke_opencti.sh`. [CẦN KIỂM] Cấu hình connector CISA KEV dùng trên lab chưa nằm trong `deploy/demo`; cần bổ sung hoặc ghi rõ nguồn cấu hình. [CẦN KIỂM] Cần chạy lại toàn bộ hướng dẫn trên một máy Ubuntu sạch trước khi nộp.

### A.5. Nạp ảnh chụp CVE thật

```bash
python -m portal_api.feeds.import_cves --kev --nvd-days 7
```

CLI ghi ảnh chụp ra đường dẫn mặc định hoặc đường dẫn chỉ định bằng `--path`; cửa sổ NVD nhận giá trị từ 7 đến 30 ngày. Portal đọc ảnh chụp khi đặt `W03_CVE_PROVIDER=imported` cùng `W03_CVE_FEED_PATH` trỏ tới tệp ảnh chụp; mặc định vẫn dùng dữ liệu tổng hợp.

### A.6. Máy chủ MCP và bot Telegram

Máy chủ MCP và bot nằm trong `mcp-server/`; cách chạy, biến môi trường bắt buộc (token bot, danh sách chat ID, user ID và reviewer) và chế độ dữ liệu được mô tả trong `mcp-server/README.md`. Mặc định máy chủ đọc fixture; chế độ opencti chưa được nghiệm thu.

## Phụ lục B. Prompt của extractor

Phiên bản prompt được lưu trong `docs/prompts/` và ghim theo mã phiên bản.

- `extractor-v1`: yêu cầu mô hình trả JSON theo schema `x01-extraction-response/1.0`. Nội dung báo cáo được bọc trong thẻ `<bao_cao>` và được coi là dữ liệu không tin cậy; mô hình chỉ được trích giá trị và bằng chứng xuất hiện nguyên văn trong báo cáo để bộ kiểm bằng chứng đối chiếu.
- `extractor-v1-c4-context-v1` (cấu hình C4): bổ sung ngữ cảnh ATT&CK truy hồi được. Báo cáo nằm trong thẻ `<bao_cao_khong_tin_cay>`, tri thức ATT&CK nằm trong thẻ `<kien_thuc_attack_khong_tin_cay>`; chỉ nội dung báo cáo được dùng làm bằng chứng.

Hai prompt hiện mới được kiểm với provider giả lập. Toàn văn prompt, tên mô hình và tham số dùng trong thực nghiệm chính thức được đưa vào phụ lục này khi chạy đánh giá [CHỜ B39].

## Phụ lục C. Bộ dữ liệu

- Hướng dẫn gán nhãn: `extractor/dataset/GUIDELINE.md`. Dự kiến khoảng 40 báo cáo, khoảng một nửa tiếng Việt; IOC được gán vai trò attacker, victim hoặc benign; năm báo cáo đầu do hai người gán độc lập với ngưỡng đồng thuận 80%; có một đợt 10 báo cáo chèn chỉ thị ẩn để kiểm prompt injection.
- Dữ liệu smoke tổng hợp: `extractor/dataset/synthetic-smoke/` (văn bản và nhãn giả lập), chỉ dùng để kiểm evaluator, không dùng làm kết quả đánh giá.
- Gold pilot: đặc tả `docs/specs/X01-gold-pilot-v1.md`.
- Corpus chính thức: danh mục báo cáo, nguồn, quyền sử dụng, số lượng theo ngôn ngữ, hệ số đồng thuận và nơi lưu [CHỜ B39], [CHỜ B40].

## Phụ lục D. Khai báo sử dụng công cụ AI

Thư mục `docs/ai-log/` được dành để lưu nhật ký sử dụng công cụ AI trong quá trình làm đồ án. [NHÓM ĐIỀN] Liệt kê công cụ, phạm vi sử dụng (viết mã, rà soát, soạn thảo), cách nhóm kiểm lại kết quả và phần do thành viên tự thực hiện, theo quy định của trường.

## Phụ lục E. Danh mục tài liệu dự án

| Nhóm tài liệu | Đường dẫn trong kho mã |
|---|---|
| Đặc tả chức năng MVP | `docs/specs/F01-thu-thap-feed.md` đến `F08-phan-quyen-tlp.md` |
| Đặc tả mở rộng | `docs/specs/F18-thay-the-tinh-nang-tra-phi.md` đến `F22-nhat-ky-va-pir.md` |
| Đặc tả portal | `docs/specs/W00-portal-tong-the.md` đến `W05-duyet.md`, `docs/specs/api-portal.md` |
| Hợp đồng cục bộ | `docs/specs/W03-*-local-contract.md`, `W04-*-local-contract.md`, `W05-draft-offline-contract.md` |
| Extractor và trợ lý | `docs/specs/X01-ai-extractor.md`, `X01-gold-pilot-v1.md`, `A01-tro-ly-hermes.md` |
| Quyết định kiến trúc | `docs/adr/` (ADR 0001–0018) |
| Luồng hệ thống và thiết kế giao diện | `docs/LUONG-HE-THONG.md`, `docs/design/DESIGN.md` |
| Từ điển thuật ngữ | `docs/wiki/Tu-dien-CTI.md` |
| Nhật ký tiến độ | `docs/PROGRESS.md` |
| Triển khai | `deploy/README.md`, `deploy/demo/README.md` |

*Bảng E.1 — Tài liệu dự án được trích dẫn trong quyển.*
