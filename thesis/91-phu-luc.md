# PHỤ LỤC

## Phụ lục A. Hướng dẫn cài đặt và chạy

Các lệnh dưới đây chạy từ thư mục gốc kho mã nguồn [E5]. Không ghi khóa API, token hay mật khẩu vào tệp được commit; giá trị bí mật chỉ đặt qua biến môi trường hoặc tệp `.env` cục bộ trên máy chạy.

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

Sau khi kiểm cấu hình, khởi động lõi, chờ các dịch vụ ở trạng thái khỏe rồi mới bật connector MITRE theo trình tự nghiệm thu trong `deploy/demo/README.md`. OpenCTI chỉ mở cổng trên địa chỉ loopback. Bộ smoke test tám mục chạy bằng `scripts/smoke_opencti.sh`. Cấu hình connector CISA KEV dùng trên lab nằm ở `deploy/demo/compose.kev.yml`; hướng dẫn chạy đầu-cuối nằm trong `docs/huong-dan/chay-lab-dau-cuoi.md`. [CẦN KIỂM] Cần chạy lại toàn bộ hướng dẫn trên một máy Ubuntu sạch trước khi nộp.

### A.5. Nạp ảnh chụp CVE thật

```bash
python -m portal_api.feeds.import_cves --kev --nvd-days 7
```

CLI ghi ảnh chụp ra đường dẫn mặc định hoặc đường dẫn chỉ định bằng `--path`; cửa sổ NVD nhận giá trị từ 7 đến 30 ngày. Portal đọc ảnh chụp khi đặt `W03_CVE_PROVIDER=imported` cùng `W03_CVE_FEED_PATH` trỏ tới tệp ảnh chụp; mặc định vẫn dùng dữ liệu tổng hợp.

### A.6. Bộ lập lịch thu thập và làm giàu IOC

```bash
PYTHONPATH=core python -m connectors.scheduler.run --state-dir data/scheduler-demo        # fixture, không gọi mạng
PYTHONPATH=core python -m connectors.scheduler.run --live --state-dir data/scheduler      # nguồn đã xác nhận điều khoản
PYTHONPATH=core python -m phonghoa_core.enrich 45.137.21.9 --fixtures core/tests/fixtures/enrich
```

Lịch chạy định kỳ bằng cron, Task Scheduler hoặc Docker Compose được hướng dẫn trong `connectors/scheduler/README.md`. Làm giàu với dịch vụ thật cần đặt `PHONGHOA_ENRICH_LIVE=1` và các khóa API qua biến môi trường (đặc tả F03); không ghi khóa vào tệp được commit.

### A.7. Máy chủ MCP và bot Telegram

Máy chủ MCP và bot nằm trong `mcp-server/`; cách chạy, biến môi trường bắt buộc (token bot, danh sách chat ID, user ID và reviewer) và chế độ dữ liệu được mô tả trong `mcp-server/README.md`. Mặc định máy chủ đọc fixture; chế độ opencti chưa được nghiệm thu.

## Phụ lục B. Prompt của extractor

Phiên bản prompt được lưu trong `docs/prompts/` và ghim theo mã phiên bản.

- `extractor-v1`: yêu cầu mô hình trả JSON theo schema `x01-extraction-response/1.0`. Nội dung báo cáo được bọc trong thẻ `<bao_cao>` và được coi là dữ liệu không tin cậy; mô hình chỉ được trích giá trị và bằng chứng xuất hiện nguyên văn trong báo cáo để bộ kiểm bằng chứng đối chiếu.
- `extractor-v1-c4-context-v1` (cấu hình C4): bổ sung ngữ cảnh ATT&CK truy hồi được. Báo cáo nằm trong thẻ `<bao_cao_khong_tin_cay>`, tri thức ATT&CK nằm trong thẻ `<kien_thuc_attack_khong_tin_cay>`; chỉ nội dung báo cáo được dùng làm bằng chứng.

Hai prompt hiện mới được kiểm với provider giả lập. Bộ máy đánh giá chương 4 dùng hai prompt riêng là `extractor-v1-eval` (C2, C3) và `extractor-v1-eval-c4` (C4), định nghĩa trong `extractor/phonghoa_extractor/eval_engine.py`; mỗi lần chạy ghi toàn văn và sha256 của prompt vào `run_log.json`, nhiệt độ 0. Tên mô hình, phiên bản và toàn văn prompt dùng trong lần chạy chính thức được đưa vào phụ lục này khi chạy C2–C4 [CHỜ LLM].

## Phụ lục C. Bộ dữ liệu

- Hướng dẫn gán nhãn: `extractor/dataset/GUIDELINE.md` (quy tắc) và `docs/huong-dan/gan-nhan.md` (từng bước cho người gán, gồm cách chia việc cho ba người và thời gian ước tính). IOC được gán vai trò attacker, victim hoặc benign; mỗi báo cáo do hai người gán độc lập, người thứ ba phân xử.
- Corpus chính thức: 44 báo cáo công khai, 22 tiếng Việt và 22 tiếng Anh. Danh mục `extractor/dataset/corpus/manifest.csv` ghi URL, tiêu đề, ngôn ngữ, ngày truy cập, sha256 văn bản, số ký tự, mã điều khoản, quyền lưu và lý do thay link. Văn bản tải về chỉ lưu cục bộ ngoài kho mã để gán nhãn nội bộ; quyền lưu của từng nguồn do nhóm kiểm [CHỜ NHÓM].
- Công cụ: `extractor/dataset/corpus.py` (tải HTTPS có timeout, thử lại và cache; mặc định không gọi mạng), `labeling.py` với ba lệnh `sheets` (sinh bảng CSV điền sẵn ứng viên), `kappa` (hệ số kappa, Jaccard và bảng phân xử) và `gold` (xuất nhãn đã phân xử).
- Hệ số đồng thuận và nhãn gold của corpus [CHỜ NHÓM].
- Tập công khai: AnnoCTR, 120 báo cáo tiếng Anh có nhãn ATT&CK (train 70, dev 16, test 34), giấy phép CC BY-SA 4.0, chuyển sang định dạng nhãn của nhóm bằng `extractor/dataset/annoctr.py`; chỉ dùng chấm TTP.
- Mẫu prompt injection: 10 mẫu tổng hợp ở `extractor/eval/injection/samples.json`.
- Dữ liệu smoke tổng hợp: `extractor/dataset/synthetic-smoke/` (văn bản và nhãn giả lập), chỉ dùng để kiểm evaluator, không dùng làm kết quả đánh giá.
- Gold pilot: đặc tả `docs/specs/X01-gold-pilot-v1.md`; định dạng nhãn chung gold-v2 (manifest, tệp nhãn từng báo cáo, thư mục văn bản gốc không commit) mô tả trong `docs/huong-dan/gan-nhan.md`.
- Phiếu SUS và script tính điểm: `extractor/eval/sus/sus-form-vi.md`, `extractor/eval/sus.py`.

## Phụ lục D. Khai báo sử dụng công cụ AI

Thư mục `docs/ai-log/` được dành để lưu nhật ký sử dụng công cụ AI trong quá trình làm đồ án. [NHÓM ĐIỀN] Liệt kê công cụ, phạm vi sử dụng (viết mã, rà soát, soạn thảo), cách nhóm kiểm lại kết quả và phần do thành viên tự thực hiện, theo quy định của trường.

## Phụ lục E. Danh mục tài liệu dự án

Các tài liệu dưới đây là hồ sơ nội bộ của nhóm, được trích trong quyển bằng mã [E1]–[E16] theo thứ tự xuất hiện lần đầu. Tài liệu có đường dẫn nằm trong kho mã cti-platform [E5].

[E1] Nhóm đồ án Phong Hỏa, “Đề cương chi tiết đồ án tốt nghiệp (B01),” 26/11/2026. Tài liệu nội bộ của nhóm đồ án.

[E2] Nhóm đồ án Phong Hỏa, “Khung đồ án: Nền tảng Threat Intelligence cho doanh nghiệp,” 21/10/2026. Tài liệu nội bộ của nhóm đồ án.

[E3] Nhóm đồ án Phong Hỏa, “Architecture Decision Records,” docs/adr: ADR 0001–0018 và ADR local harness ngày 11/11/2026, 10–11/2026. Tài liệu nội bộ của nhóm đồ án.

[E4] Nhóm đồ án Phong Hỏa, “Đặc tả mở rộng F18–F22,” docs/specs/F18-thay-the-tinh-nang-tra-phi.md đến F22-nhat-ky-va-pir.md, 27/11/2026, trạng thái chờ duyệt. Tài liệu nội bộ của nhóm đồ án.

[E5] Nhóm đồ án Phong Hỏa, “Kho mã nguồn cti-platform,” nhánh main, trạng thái ngày 19/12/2026. Tài liệu nội bộ của nhóm đồ án.

[E6] Nhóm đồ án Phong Hỏa, “Biên bản vận hành và nghiệm thu”: nghiệm thu OpenCTI trên lab (27/11/2026); chạy lại bộ kiểm thử trên nhánh main, chạy live hai feed IOC, thu thập corpus 44 báo cáo, chuyển đổi AnnoCTR và chạy C1 trên dữ liệu thật (19/12/2026); chạy ThreatFox và IPsum trên lab, kiểm bản sửa mốc thời gian và chạy lại bộ kiểm thử (23/12/2026). Tài liệu nội bộ của nhóm đồ án.

[E7] Nhóm đồ án Phong Hỏa, “Nhật ký tiến độ dự án,” docs/PROGRESS.md, bản trên nhánh main ngày 19/12/2026. Tài liệu nội bộ của nhóm đồ án.

[E8] Nhóm đồ án Phong Hỏa, “Từ điển CTI cho người mới,” docs/wiki/Tu-dien-CTI.md. Tài liệu nội bộ của nhóm đồ án.

[E9] Nhóm đồ án Phong Hỏa, “Đặc tả chức năng F01–F08,” docs/specs/F01-thu-thap-feed.md đến F08-phan-quyen-tlp.md. Tài liệu nội bộ của nhóm đồ án.

[E10] Nhóm đồ án Phong Hỏa, “Đặc tả portal W00–W05,” docs/specs/W00-portal-tong-the.md đến W05-duyet.md. Tài liệu nội bộ của nhóm đồ án.

[E11] Nhóm đồ án Phong Hỏa, “X01 — AI extractor: báo cáo văn bản → bản nháp STIX,” “X01 gold-pilot-v1” và “X01 — Bộ máy đánh giá chương 4,” docs/specs/X01-ai-extractor.md, X01-gold-pilot-v1.md, X01-eval-chapter4.md. Tài liệu nội bộ của nhóm đồ án.

[E12] Nhóm đồ án Phong Hỏa, “A01 — Trợ lý CTI ‘Lính Canh’ (Hermes Agent + MCP + Telegram),” docs/specs/A01-tro-ly-hermes.md. Tài liệu nội bộ của nhóm đồ án.

[E13] Nhóm đồ án Phong Hỏa, “Luồng hệ thống Phong Hỏa,” docs/LUONG-HE-THONG.md, 22/10/2026. Tài liệu nội bộ của nhóm đồ án.

[E14] Nhóm đồ án Phong Hỏa, “Hợp đồng API của portal” và các hợp đồng cục bộ W03, W04, W05, docs/specs/api-portal.md, docs/specs/*-local-contract.md, W05-draft-offline-contract.md. Tài liệu nội bộ của nhóm đồ án.

[E15] Nhóm đồ án Phong Hỏa, “DESIGN.md — Ngôn ngữ thiết kế của Phong Hỏa (SOC console)” và “W05-draft-handoff.md,” docs/design, 10–11/2026. Tài liệu nội bộ của nhóm đồ án.

[E16] Nhóm đồ án Phong Hỏa, “Báo cáo tiến độ ngày 12/11/2026,” docs/reports/2026-11-12/README.md. Tài liệu nội bộ của nhóm đồ án.
