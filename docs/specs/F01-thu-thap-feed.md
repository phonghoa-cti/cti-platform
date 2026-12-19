# F01 — Thu thập feed tự động

- Vai: Hạ tầng & Dữ liệu · Mốc: v0.1 (24/11/2026) · Trạng thái: Nháp (đã có mã scheduler B38, chờ nhóm duyệt)

## Mục tiêu
OpenCTI tự động nhận dữ liệu từ ít nhất 5 nguồn miễn phí theo lịch, không cần ai bấm tay.

## Cách làm
1. Nguồn có connector chính thức của OpenCTI (repo `OpenCTI-Platform/connectors`, thư mục `external-import`) thì chỉ thêm khối cấu hình vào docker-compose. OpenCTI tự chạy theo `CONNECTOR_DURATION_PERIOD`.
2. Nguồn chưa có connector thì nhóm tự viết theo skill `stix-connector`, rồi chạy bằng scheduler chung `connectors/scheduler`. Hướng dẫn chạy định kỳ (cron, Task Scheduler, Compose) nằm ở `connectors/scheduler/README.md`.

## Bảng nguồn (kiểm kê 19/12/2026, B38)

| Nguồn | Loại | Chạy bằng | Lịch | Giấy phép / điều khoản | Live mặc định |
|---|---|---|---|---|---|
| abuse.ch Feodo Tracker | JSON, IP botnet C2 | scheduler `feodo` | 30 phút | CC0 (abuse.ch ToU mục 3.4) | Bật |
| CERT-FR (ANSSI) feed MISP | JSON MISP, IP/domain/URL/hash | scheduler `certfr` | 6 giờ | IOC TLP:CLEAR phân phối tự do; site etalab-2.0 [CẦN KIỂM] | Bật |
| CISA KEV | JSON, CVE đã bị khai thác | scheduler `cve_feed` (gọi `portal_api/feeds/import_cves.py`) | 24 giờ | CC0 1.0 | Bật |
| NVD (NIST) | JSON API, CVE 7 ngày | cùng job `cve_feed` | 24 giờ | Công khai, kèm NVD notice | Bật |
| MST (Bộ KH&CN) | RSS tin cảnh báo | scheduler `mst` | 60 phút | Ghi nguồn; [CẦN KIỂM] quyền lưu/chia sẻ | Tắt (`terms_confirmed = false`) |
| VSEC | HTML trang tin | scheduler `vsec` | 60 phút | [CẦN KIỂM] điều khoản thu thập tự động | Tắt |
| MITRE ATT&CK | Connector chính thức OpenCTI | OpenCTI | theo compose | Điều khoản ATT&CK | Theo stack lab |

Đếm cho tiêu chí "≥ 5 nguồn": khi live mặc định có Feodo, CERT-FR, CISA KEV, NVD (scheduler) và MITRE ATT&CK (OpenCTI), tổng là 5. Khi nhóm xác nhận điều khoản MST và VSEC thì tổng là 7.
Đã khảo sát nhưng không dùng: SSLBL IP Blacklist (abuse.ch). Tệp nguồn ghi đã ngừng từ 03/01/2025 và có 0 bản ghi. URLhaus, ThreatFox cần Auth-Key và giới hạn fair use (B23), để sau khi nhóm đăng ký khóa.

## Tiêu chí chấp nhận
- [ ] ≥ 5 nguồn chạy theo lịch, thấy object mới trên OpenCTI mỗi ngày. Scheduler đã có và chạy thử live Feodo, CERT-FR (19/12/2026). Chưa có bước tự gửi vào OpenCTI, chưa chạy trên lab.
- [x] Mỗi object có nguồn (`created_by_ref` Phong Hỏa và `external_references` theo từng nguồn), nhãn TLP, link tham chiếu.
- [ ] Mỗi connector giới hạn RAM ≤ 256 MB; tổng RAM máy chủ còn ≥ 2 GB trống. Chưa đo.
- [x] Bảng nguồn ghi tên, giấy phép, giới hạn request, chu kỳ: bảng trên, `sources.toml` và `connectors/<nguồn>/SOURCE.md`.

## Không làm
Không thu thập dark web; không cào trang cấm robots. Không dùng hàng đợi ngoài (Celery, Redis); scheduler chỉ dùng thư viện chuẩn.

## Task
1. [x] Kiểm kê nguồn (bảng trên).
2. [ ] Bật MITRE + OTX trên lab, kiểm tra RAM. OTX cần khóa, chưa có.
3. [x] Scheduler: lịch từng nguồn, khóa chống chạy chồng, lưu trạng thái và ETag/Last-Modified, backoff khi lỗi.
4. [x] Connector Feodo Tracker và CERT-FR dùng `phonghoa_core.normalize`.
5. [ ] Gửi `bundles/merged-iocs.json` vào OpenCTI theo lịch (chờ nhóm duyệt cách: ImportFileStix hay `publish_bundle`).
