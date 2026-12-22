# Scheduler thu thập (F01) và gộp IOC liên nguồn (F02)

Chạy mọi nguồn trong `sources.toml` theo lịch riêng của từng nguồn, rồi gộp IOC thành
`<state-dir>/bundles/merged-iocs.json`, trong đó mỗi IOC là một Indicator STIX kèm danh sách nguồn đã báo nó.
Chỉ dùng thư viện chuẩn Python; không cần Celery hay Redis.

## Chạy một lần

```powershell
$env:PYTHONPATH = "core"                      # để Python tìm thấy phonghoa_core
# Mặc định đọc fixture (dữ liệu giả lập), không gọi mạng:
python -m connectors.scheduler.run --state-dir data/scheduler-demo
# Chạy thật; chỉ nguồn có terms_confirmed = true:
python -m connectors.scheduler.run --live --state-dir data/scheduler
# Chỉ một nguồn:
python -m connectors.scheduler.run --live --only feodo --state-dir data/scheduler
```

`data/` đã nằm trong `.gitignore`. Dùng thư mục riêng cho chế độ fixture và chế độ live; scheduler từ chối trộn hai loại dữ liệu trong cùng một thư mục.

Kết quả:
- `state.json`: lần chạy cuối, lần thành công cuối, số bản ghi, số lần lỗi liên tiếp, lần chạy kế tiếp, ETag/Last-Modified của từng nguồn.
- `cache/<nguồn>.raw`: dữ liệu thô lần tải thành công gần nhất. Khi nguồn trả 304 hoặc bị lỗi, scheduler dùng lại bản này.
- `bundles/merged-iocs.json`: Indicator gộp từ mọi nguồn IOC (Feodo Tracker, CERT-FR, IPsum, ThreatFox, URLhaus). IOC thuộc allowlist bị bỏ (gồm dải máy quét nghiên cứu Censys và modat).
- `bundles/mst.json`, `bundles/vsec.json`: bundle tin tức riêng của từng nguồn (Report và observable "unverified").
- `bundles/cve-feed.json`: snapshot KEV+NVD cho portal (chỉ có ở chế độ live). Trỏ `W03_CVE_FEED_PATH` tới tệp này.

Mã thoát: 0 nếu không có lỗi, 1 nếu có nguồn lỗi, 2 nếu cấu hình sai.

## Cơ chế
- Lịch: mỗi lần gọi, nguồn tới hạn (`next_run` đã qua) mới chạy. Vì vậy gọi lệnh dày (5 phút một lần) vẫn không tải dày hơn `interval_minutes`, và giá trị này không được nhỏ hơn 5 phút.
- Khóa chống chạy chồng: tệp `scheduler.lock` được tạo độc quyền. Lần gọi sau thấy khóa thì thoát ngay. Khóa cũ hơn 2 giờ được coi là của tiến trình đã chết và bị thay.
- Backoff khi lỗi: chờ 5 phút, rồi 10, 20, 40 phút, tối đa 24 giờ. Thành công một lần thì đếm lại từ đầu. Một nguồn lỗi không chặn các nguồn khác.
- Điều khoản: chế độ live bỏ qua nguồn có `terms_confirmed = false` (hiện là MST, VSEC và URLhaus, xem SOURCE.md của từng nguồn).
- Khóa: ThreatFox và URLhaus cần biến môi trường `ABUSECH_AUTH_KEY`. Thiếu khóa thì nguồn báo `skipped_no_key`, ghi một dòng cảnh báo, các nguồn khác vẫn chạy. Khóa chỉ đi trong header `Auth-Key`, không nằm trong URL, log, cache hay bundle.
- Hạn IOC: nguồn công bố thời hạn (ThreatFox 180 ngày, URLhaus 90 ngày) thì Indicator có `valid_until = last_seen + số ngày đó`. Nguồn khác để OpenCTI tự tính.

## Chạy định kỳ

Linux (cron), 5 phút một lần:
```cron
*/5 * * * * cd /opt/cti-platform && PYTHONPATH=core .venv/bin/python -m connectors.scheduler.run --live --state-dir data/scheduler >> data/scheduler.log 2>&1
```

Windows (Task Scheduler), 5 phút một lần:
```powershell
schtasks /Create /TN "PhongHoa-Scheduler" /SC MINUTE /MO 5 /TR "cmd /c cd /d E:\cti-platform && set PYTHONPATH=core&& .venv\Scripts\python -m connectors.scheduler.run --live --state-dir data\scheduler >> data\scheduler.log 2>&1"
```

Docker Compose: chạy một service với `--loop`. Tiến trình tự ngủ tới lần chạy kế tiếp, tối thiểu 1 phút và tối đa 1 giờ. Ví dụ (chưa thêm vào `deploy/`, chưa chạy thử trên lab):
```yaml
  scheduler:
    image: python:3.12-slim
    working_dir: /app
    volumes: [".:/app"]
    environment: [PYTHONPATH=core]
    command: python -m connectors.scheduler.run --live --loop --state-dir data/scheduler
    mem_limit: 256m
    restart: unless-stopped
```

## Thêm nguồn mới
1. Viết `connectors/<nguồn>/src/fetch.py` và `parse.py`, kèm SOURCE.md và fixture giả lập (theo skill `stix-connector`).
2. Thêm một `Job` vào `JOBS` trong `jobs.py`. Đặt `merges=True` nếu nguồn trả về Sighting IOC.
3. Thêm mục `[sources.<nguồn>]` vào `sources.toml`. Chỉ đặt `terms_confirmed = true` sau khi đã kiểm điều khoản.

## Đẩy vào OpenCTI và đồng bộ ảnh chụp F07
```powershell
$env:OPENCTI_URL = "http://127.0.0.1:8080"   # OpenCTI của lab
$env:OPENCTI_TOKEN = "<token tài khoản connector>"  # nhập tay, không ghi vào tệp trong repo
python -m connectors.scheduler.run --live --publish --sync-snapshot data/f07-snapshot.json --state-dir data/scheduler
python -m connectors.scheduler.run --live --publish --dry-run --state-dir data/scheduler   # chỉ in sẽ đẩy gì
```
- `--publish`: đẩy `bundles/merged-iocs.json` qua mutation `stixBundlePush` dưới tên connector "Phong Hoa Scheduler"
  (ID cố định, đổi bằng `PHONGHOA_CONNECTOR_ID`). Chỉ đẩy khi nội dung đổi (so SHA-256 lưu trong `state.json`);
  OpenCTI gộp theo ID tất định nên đẩy lại không tạo bản trùng. Worker nhập bất đồng bộ, vài phút mới thấy đủ.
- `--sync-snapshot <tệp>`: đọc mọi Indicator từ OpenCTI, ghi ảnh chụp cho F07 (`F07_EXPORT_SNAPSHOT_PATH`) theo kiểu
  ghi tệp tạm rồi đổi tên. Chạy khi vừa đẩy xong hoặc tệp cũ hơn 1 giờ. Chỉ giữ TLP:CLEAR/GREEN, bỏ Indicator
  thu hồi/hết hạn/nhãn `synthetic`. IOC có nhãn `compromised` (trang hợp pháp bị chiếm, từ ThreatFox) và domain/URL
  cùng tên miền được ghi `no_export: true`: tra cứu và dashboard thấy, F07 không xuất. Quy tắc chi tiết ở đầu `opencti_sync.py`.
- Lỗi OpenCTI làm lệnh thoát mã 1 và chỉ ghi tên lỗi, không ghi URL hay token.

Hướng dẫn chạy cả vòng trên lab: `docs/huong-dan/chay-lab-dau-cuoi.md`.
