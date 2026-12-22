# Hướng dẫn 06 — Chạy đầu-cuối trên lab: nguồn → OpenCTI → ảnh chụp F07 → blocklist/TAXII

**Mục tiêu:** dữ liệu thật đi hết một vòng: scheduler tải IOC (Feodo, CERT-FR, IPsum), đẩy vào OpenCTI, đồng bộ
ra ảnh chụp F07, rồi firewall/SIEM lấy được blocklist và TAXII có IOC thật.

**Vì sao:** từng phần (scheduler B38, xuất F07 B36) đã có test trên dữ liệu giả lập. Chỉ chạy cả vòng trên lab
mới biết các phần nói chuyện được với nhau.

## Phương án
- **Khuyến nghị:** chạy `make smoke-e2e` (một lệnh, có PASS/FAIL từng bước, số liệu lưu vào `evidence.json`).
- Tự chạy từng lệnh ở mục 4–6 khi cần tìm lỗi ở một bước.

Lưu ý: smoke đầu-cuối **ghi dữ liệu** vào OpenCTI (IOC thật và vài IOC giả lập có nhãn `synthetic`). Chỉ chạy
trên lab, không chạy trên máy chủ thật của khách hàng.

## Các bước (Ubuntu/WSL, đứng ở thư mục gốc repo)

### 1. Kiểm cấu hình trước khi bật
```bash
cp deploy/demo/.env.example deploy/demo/.env   # chỉ lần đầu; điền secret bằng tay, KHÔNG commit .env
make config                                    # render compose lõi + MITRE + KEV; báo lỗi nếu thiếu biến
```
`make config` chỉ kiểm cú pháp và biến bắt buộc, không bật container.

### 2. Bật stack và chờ khỏe
```bash
make up                                        # bật lõi OpenCTI + connector MITRE + connector CISA KEV
docker ps --format '{{.Names}} {{.Status}}'    # mọi container phải "Up ... (healthy)" hoặc "Up"
```
OpenCTI cần 2–5 phút mới "healthy". Không dùng `make down -v` hay `docker volume rm`: mất toàn bộ dữ liệu.

### 3. Tạo môi trường Python (một lần)
```bash
python3.12 -m venv .venv                       # môi trường Python riêng của repo
.venv/bin/pip install -r requirements-api.lock -r requirements-stix-test.lock \
  -r extractor/requirements-local-ingest.lock -r mcp-server/requirements.lock   # đúng như CI
```

### 4. Chạy smoke đầu-cuối
```bash
DEMO_DIR=$PWD/deploy/demo PYTHON=.venv/bin/python make smoke-e2e
```
Lệnh đọc token trong `.env` ngay trong tiến trình (không in ra), rồi:
1. chạy scheduler ở chế độ fixture và live (Feodo, CERT-FR, IPsum) với `--publish` → đẩy bundle vào OpenCTI;
2. chờ worker nhập xong (số Indicator đứng yên 30 giây), kiểm mẫu ID đã có trong OpenCTI;
3. đồng bộ OpenCTI → `data/smoke-e2e/f07-snapshot.json`;
4. gọi route F07 thật của portal_api: blocklist 4 loại và TAXII `objects`;
5. chạy tiếp 8 mục smoke cũ (stack, HTTP, đăng nhập, ATT&CK, KEV, worker, portal_api, playbook).

Kết quả: các dòng `PASS ...`/`FAIL ...`, dòng cuối `SMOKE PASS`. Số liệu chi tiết (Indicator trước/sau, số IOC
trong ảnh chụp, 5 dòng blocklist đầu, 1 object TAXII) ở `data/smoke-e2e/evidence.json`.

### 5. Chạy scheduler định kỳ (sau khi smoke đạt)
Smoke ở bước 4 dùng token admin trong `.env` của lab (`CONNECTOR_PHONGHOA_TOKEN` nếu có, nếu không thì
`OPENCTI_ADMIN_TOKEN`); chỉ chấp nhận trên lab. **Khi chạy thật bắt buộc tạo tài khoản connector riêng** trong
OpenCTI, quyền tối thiểu: chỉ nhóm có quyền "Connectors"/CONNECTORAPI (đủ cho `registerConnector`,
`stixBundlePush`) và quyền đọc Indicator (cho `--sync-snapshot`), không quyền quản trị; đặt token đó vào
`CONNECTOR_PHONGHOA_TOKEN` hoặc `OPENCTI_TOKEN`. [CẦN KIỂM: đường dẫn menu tạo tài khoản trên OpenCTI 7.261124.0.]
```bash
export OPENCTI_URL=http://127.0.0.1:8080       # OpenCTI chỉ mở ở loopback
read -rs OPENCTI_TOKEN && export OPENCTI_TOKEN # dán token, không hiện ra màn hình, không lưu vào lịch sử lệnh
PYTHONPATH=core .venv/bin/python -m connectors.scheduler.run --live --publish --dry-run --state-dir data/scheduler
PYTHONPATH=core .venv/bin/python -m connectors.scheduler.run --live --publish \
  --sync-snapshot data/f07-snapshot.json --state-dir data/scheduler
```

**Khóa abuse.ch cho ThreatFox/URLhaus (tùy chọn, cần cho IOC mới có tên mã độc):**
1. Đăng ký miễn phí ở https://auth.abuse.ch/ rồi tạo Auth-Key. Khóa gắn với tài khoản cá nhân, không chia sẻ.
2. Dán khóa vào dòng `ABUSECH_AUTH_KEY=` của `deploy/demo/.env` (tệp này không được commit).
3. Nạp khóa vào biến môi trường trước khi chạy scheduler, không in ra màn hình:
```bash
export ABUSECH_AUTH_KEY="$(sed -n 's/^ABUSECH_AUTH_KEY=//p' deploy/demo/.env)"   # đọc đúng dòng đó, không hiện khóa
PYTHONPATH=core .venv/bin/python -m connectors.scheduler.run --live --only threatfox --state-dir data/thu-threatfox
```
Kết quả đạt: `{"threatfox": "ok"}`. `skipped_no_key` nghĩa là biến còn trống; `error` thường là khóa sai (HTTP 401) hoặc
phản hồi quá 2 MiB. URLhaus báo `skipped_terms` cho tới khi nhóm duyệt mục robots.txt trong
`connectors/urlhaus/SOURCE.md`. `make smoke-e2e` chưa chạy hai nguồn này; dùng lệnh ở mục này.

Trang hợp pháp bị chiếm quyền (ThreatFox đánh dấu) mang nhãn `compromised` trong OpenCTI và `no_export` trong ảnh chụp:
tra cứu và dashboard vẫn thấy, blocklist/Suricata/Sigma/TAXII không xuất. Dòng log `Ảnh chụp F07: {"no_export": N, ...}`
cho biết số IOC bị giữ lại. Dữ liệu abuse.ch chỉ dùng trong lab, chưa được phát lại cho bên ngoài.
Lần đẩy đầu có ThreatFox mất khoảng 30 phút để worker nhập xong; chạy lại lệnh sync sau đó để ảnh chụp đủ dữ liệu.

- Lệnh `--dry-run` chỉ in sẽ đẩy bao nhiêu Indicator, không gọi OpenCTI. Chạy nó trước để chắc chắn.
- Lệnh thứ hai đẩy thật và ghi ảnh chụp F07. Đặt vào cron 5 phút một lần như `connectors/scheduler/README.md`
  (biến `OPENCTI_URL`, `OPENCTI_TOKEN` đặt trong crontab hoặc tệp môi trường có quyền 600).

### 6. Bật xuất F07 cho portal_api
Thêm vào môi trường của portal_api (xem `deploy/.env.example`):
```bash
F07_EXPORT_SNAPSHOT_PATH=/duong/dan/data/f07-snapshot.json   # cùng tệp scheduler ghi
W02_IOC_SNAPSHOT_PATH=/duong/dan/data/f07-snapshot.json      # tra cứu /api/ioc đọc cùng tệp đó
W02_IOC_SNAPSHOT_MAX_AGE_HOURS=24   # ảnh chụp cũ hơn thì /api/ioc trả 503, không trả "không thấy"
F07_EXPORT_MIN_SCORE=60        # 20–100; 1 nguồn Admiralty B chỉ đạt tối đa 40 điểm, lab có thể hạ về 20
CF_ACCESS_SERVICE_CLIENT_IDS=<client-id>.access   # service token Cloudflare Access của firewall/SIEM
```
Firewall kéo blocklist qua Cloudflare Access bằng service token:
```bash
curl -fsS -H "CF-Access-Client-Id: $CF_ID" -H "CF-Access-Client-Secret: $CF_SECRET" \
  "https://<portal>/api/export/blocklist.txt?type=ipv4"   # Cloudflare đổi cặp khóa thành JWT cho portal
```
Service token chỉ nhận vai `export`: vào được route xuất F07 (`EXPORT_ROLES` trong `portal_api/export_api.py`),
không bao giờ có quyền của người dùng it/analyst/admin (tra IOC, nháp, nhật ký, sửa tài sản trả 403).

### 7. Chạy demo portal (tra cứu W02, dashboard F06, xuất F07, làm giàu F03)
Demo chạy trên máy của nhóm, đọc ảnh chụp thật do bước 5 ghi (`data/f07-snapshot.json`), và chỉ nghe ở
`127.0.0.1`. Cần venv ở bước 3 và Node.js 22.12 trở lên.

**Bước 1 — build portal web (một lần, hoặc sau mỗi lần đổi mã `portal/web`):**
```bash
cd portal/web && npm ci && npm run build && cd ../..   # cài đúng thư viện theo lock rồi build bản chạy
```

**Bước 2 — terminal thứ nhất: chạy portal web ở loopback, cổng 3002:**
```bash
cd portal/web && npx next start -H 127.0.0.1 -p 3002   # giao diện; chưa có API thì các trang báo "chưa sẵn sàng"
```

**Bước 3 — terminal thứ hai: chạy API và gateway trên ảnh chụp thật:**
```bash
make demo-portal                       # vai analyst, ảnh chụp data/f07-snapshot.json, CVE data/cve-feed.json
make demo-portal VAI=it                # xem như nhân viên IT: không thấy nguồn/quan hệ AMBER/RED
make demo-portal SNAPSHOT=data/smoke-e2e/f07-snapshot.json   # dùng ảnh chụp do make smoke-e2e ghi
make demo-portal CVE_FEED=data/cve-feed-khac.json            # snapshot KEV/NVD khác
```
`data/cve-feed.json` là snapshot KEV/NVD do `python -m portal_api.feeds.import_cves` ghi (mục 4.9.2 của quyển).
Thiếu hoặc hỏng tệp này thì demo từ chối khởi động. Gọi thẳng script mà bỏ `--cve-feed` thì demo vẫn chạy, nhưng
`/lo-hong` và `/tong-quan` báo lỗ hổng chưa sẵn sàng.

`make demo-portal` gọi `.venv/bin/python scripts/chay_portal.py --snapshot ... --cve-feed ... --vai ...`. Trên
Windows gọi thẳng: `.venv\Scripts\python.exe scripts\chay_portal.py --snapshot data\f07-snapshot.json --cve-feed
data\cve-feed.json`. Tham số thêm khi gọi
thẳng: `--cong` (cổng gateway, mặc định 8790), `--cong-ui` (cổng portal web, mặc định 3002), `--phut` (thời hạn
phiên, mặc định 120, tối đa 480), `--tuoi-toi-da-gio` (mặc định 24).

Khi thấy dòng `READY http://127.0.0.1:8790 (vai analyst, N IOC, ảnh chụp ...)`, mở trình duyệt:
- `http://127.0.0.1:8790/tra-cuu`: tra cứu IOC (W02); bấm "Làm giàu ngay" để chạy F03;
- `http://127.0.0.1:8790/bang-dieu-khien`: dashboard F06; mở `http://127.0.0.1:8790/` cũng vào trang này;
- `http://127.0.0.1:8790/xuat-du-lieu`: tải blocklist, luật Suricata/Sigma (F07);
- `http://127.0.0.1:8790/tai-san`: thêm tài sản của doanh nghiệp (W04), IOC trùng tài sản không bị xuất; tab
  Công nghệ khai báo nhà cung cấp/sản phẩm;
- `http://127.0.0.1:8790/lo-hong` và `/tong-quan`: CVE khớp công nghệ đã khai báo (W03). Phiên demo mới chưa có
  công nghệ nào nên danh sách rỗng; thêm ví dụ "Fortinet / FortiOS" ở tab Công nghệ rồi tải lại trang;
- `http://127.0.0.1:8790/duyet`: hàng chờ duyệt bản nháp; phiên demo mới có hàng chờ rỗng.

Phải gõ đúng `127.0.0.1`. Gõ `localhost` thì gateway từ chối (400 `invalid_host`).

**Đăng nhập demo:** không có trang đăng nhập và không có công tắc tắt xác thực. Mỗi lần chạy, script sinh một
khóa RSA tạm và ký một JWT cho tài khoản `demo-<vai>`, hết hạn sau `--phut` phút. API kiểm JWT bằng đúng bộ kiểm
của production (`AccessJwtVerifier`), chỉ khác là tin khóa tạm thay vì khóa Cloudflare. Gateway
(`tools/local_integration/gateway.mjs`) gắn JWT đó vào mọi yêu cầu `/api/*`. Gọi thẳng cổng API mà không có JWT sẽ
nhận 401. Muốn đổi vai thì dừng rồi chạy lại với `VAI` khác.

**Làm giàu F03:** gọi mạng thật mặc định TẮT, khối làm giàu hiện "chưa bật". Muốn gọi thật, đặt biến trước bước 3:
```bash
export PHONGHOA_ENRICH_LIVE=1                         # bật gọi VirusTotal/AbuseIPDB/Shodan thật
read -rs VIRUSTOTAL_API_KEY && export VIRUSTOTAL_API_KEY   # dán khóa, không hiện ra màn hình
read -rs ABUSEIPDB_API_KEY && export ABUSEIPDB_API_KEY
export PHONGHOA_ENRICH_DB=$PWD/data/enrich-cache.sqlite    # giữ cache giữa các lần chạy (mặc định: thư mục tạm)
```
IOC mang TLP:AMBER/RED không bao giờ được gửi ra ngoài, kể cả khi đã bật.

**Dừng:**
1. Terminal thứ hai: `Ctrl+C`. Script in `STOPPED`, dừng API và gateway, xóa thư mục tạm (nháp, tài sản, công nghệ,
   trạng thái CVE và cache làm giàu mặc định của phiên demo đều mất). Hết `--phut` phút script cũng tự dừng như vậy.
2. Terminal thứ nhất: `Ctrl+C` để dừng portal web.

Script không đụng stack Docker/OpenCTI; dừng demo không ảnh hưởng lab.

**Tự kiểm ngoại tuyến (không cần lab):**
```bash
make smoke-demo-portal   # dựng API + gateway thật trên ảnh chụp và CVE GIẢ LẬP, gọi route của mọi trang
```
Kết quả đạt: mười dòng `PASS ...` (duyệt, tài sản, công nghệ, CVE, trạng thái CVE, tra cứu, dashboard, blocklist,
làm giàu, và "gọi thẳng API không JWT HTTP 401") rồi dòng cuối `SMOKE PASS`.

Giới hạn hiện tại:
- Theo thiết kế, ảnh chụp F07 chỉ chứa IOC TLP:CLEAR/GREEN (scheduler bỏ IOC AMBER/RED khi đồng bộ). Vì vậy trên
  demo, vai analyst cũng không thấy IOC AMBER/RED; chỉ quan hệ (mã độc, nhóm, kỹ thuật) có thể mang AMBER. Muốn xem
  IOC AMBER/RED thì vào thẳng OpenCTI.
- Khối CVE trên dashboard chỉ đếm CVE khớp công nghệ đã khai báo trong phiên demo.
- Nhãn đầu trang `/tra-cuu` lấy theo header `X-Phonghoa-Data-Source` của API: "Ảnh chụp F07 đồng bộ từ OpenCTI" khi
  đọc ảnh chụp, "Dữ liệu tổng hợp cục bộ" khi là fixture. Trước lần tra cứu đầu tiên, nhãn chưa khẳng định nguồn nào.

## Kiểm tra
- `make smoke-e2e` kết thúc bằng `SMOKE PASS`.
- `docker ps` sau khi chạy: các container vẫn "healthy".
- Mở OpenCTI → Observations → Indicators: thấy Indicator do "Phong Hỏa" tạo, mỗi cái có external reference
  ghi nguồn (Feodo Tracker, CERT-FR, IPsum) và marking TLP.

## Gỡ lỗi nhanh
| Triệu chứng | Nguyên nhân hay gặp | Cách xử lý |
|---|---|---|
| `FAIL scheduler --publish ... lỗi: ['feodo']` | mạng không tới nguồn | chạy lại sau; scheduler tự chờ 5→10→20 phút |
| Indicator không tăng, mẫu ID thiếu | worker chưa nhập xong hoặc lỗi | `docker logs --since 10m phonghoa-f01-demo-worker-1` |
| `sync: ảnh chụp F07 có 0 IOC` | IOC đều cũ (điểm giảm theo thời gian) hoặc không phải TLP:CLEAR/GREEN | xem `evidence.json`, kiểm marking trong OpenCTI |
| `FAIL ảnh chụp ... thiếu, hỏng hoặc cũ hơn 24 giờ` | chưa chạy bước 5 hoặc scheduler đã ngừng | chạy lại `--sync-snapshot`; demo ảnh chụp cũ thì thêm `--tuoi-toi-da-gio 168` |
| Mọi IOC của một nguồn cùng một `last_seen` | Indicator nạp trước bản sửa B57: OpenCTI gộp tham chiếu cùng URL, mốc bị đè | đẩy lại bằng `--publish`; IOC không còn trong feed lấy `valid_from` làm mốc, không tính là mới |
| Trang tra cứu báo "nguồn không khả dụng" giữa buổi demo | ảnh chụp vừa quá tuổi tối đa, hoặc JWT demo hết hạn (401) | đồng bộ lại ảnh chụp, hoặc dừng và chạy lại `make demo-portal` |
| `400 invalid_host` | mở bằng `localhost` | mở `http://127.0.0.1:8790` |
| `blocklist: {...0...}` dù ảnh chụp có IOC | điểm dưới ngưỡng | hạ `min_score` (tối thiểu 20); 1 nguồn mức C mới tải chỉ khoảng 30 điểm |

## Học thêm
- **Bundle STIX:** một tệp JSON gom nhiều object (Indicator, nguồn, marking) để gửi một lần.
- **Idempotent:** chạy lại bao nhiêu lần kết quả vẫn như chạy một lần; ở đây nhờ ID tất định và so SHA-256.
- **Ghi atomic:** ghi ra tệp tạm rồi đổi tên, nên người đọc không bao giờ thấy tệp ghi dở.
- **JWT:** chuỗi đã ký số ghi "ai, vai gì, hết hạn lúc nào"; API kiểm chữ ký nên không giả được nếu không có khóa.
- **Service token:** cặp Client ID/Secret cho máy (firewall) đăng nhập qua Cloudflare Access thay cho người dùng.
