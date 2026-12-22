# F07 — Xuất dữ liệu cho firewall/SIEM

- Vai: Hạ tầng & Dữ liệu · Mốc: v0.5 · Trạng thái: Nháp (khớp mã ngày 19/12/2026: B36 xuất dữ liệu, B42 sync OpenCTI và service token; chờ nhóm duyệt)
- Liên quan: F04 (điểm, allowlist), F08 (TLP, vai), F22 (nhật ký), W02 (`LookupService`), W04 (tài sản).

## Mục tiêu
Đội SOC/IT tự động kéo IOC đã chấm điểm về firewall hoặc SIEM qua ba đường: TAXII 2.1 chỉ đọc,
blocklist TXT/CSV theo loại, luật Suricata/Sigma đơn giản.

## Người dùng và tình huống
- Firewall (pfSense, FortiGate...) đọc blocklist TXT mỗi giờ.
- SIEM/TIP khác (OpenCTI, MISP, Splunk...) kéo TAXII 2.1 theo `added_after`.
- Analyst tải luật Suricata/Sigma để nạp vào IDS hoặc SIEM.

## Đầu vào / Đầu ra
| | Mô tả | Ví dụ |
|---|---|---|
| Đầu vào | Ảnh chụp IOC dạng JSON (`F07_EXPORT_SNAPSHOT_PATH`), do job đồng bộ ghi ra | `{"generated_at": "...Z", "iocs": [{"value", "tlp", "sources": [...]}]}` |
| Đầu ra | `GET /api/export/blocklist.txt?type=ipv4\|domain\|url\|hash&min_score=60` | `45.137.21.9` (mỗi dòng một giá trị, không defang) |
| | `GET /api/export/blocklist.csv[?type=...][&min_score=]` | `type,value,score,tlp,first_seen,last_seen,sources` |
| | `GET /api/export/suricata.rules[?min_score=]` | `alert ip $HOME_NET any <> 45.137.21.9 any (msg:"PHONGHOA F07 ..."; sid:1600000; rev:1;)` |
| | `GET /api/export/sigma.yml[?min_score=]` | 0–3 luật YAML: `dns`, `proxy`, `process_creation` (hash) |
| | TAXII 2.1: `/taxii2/` → `/taxii2/phonghoa/` → `collections/` → `collections/{id}/objects/` | envelope `{"more", "next", "objects": [indicator...]}` |

Mọi đầu ra blocklist có header `X-Generated-At` (thời điểm ảnh chụp). Đường dẫn cũ `/api/blocklist.txt` trong
`api-portal.md` là đề xuất lịch sử; đường dẫn chính thức là `/api/export/...`.

## Lọc (một bộ lọc chung cho mọi định dạng — `portal_api/export.py::select_iocs`)
1. **TLP:** chỉ CLEAR/GREEN. Mỗi IOC đi qua đúng `LookupService` của W02 với vai IT, nên bản ghi AMBER/RED bị loại
   và nguồn AMBER/RED không được cộng vào điểm. Không có tham số nào mở rộng được TLP.
2. **Allowlist:** luôn áp allowlist mặc định của `phonghoa_core` và tài sản W04 của chính doanh nghiệp
   (IOC trùng tài sản không bao giờ bị xuất). Kho tài sản lỗi → 503 (fail-closed).
3. **Điểm:** tính bằng `phonghoa_core.score` (cùng công thức trang tra cứu). Ngưỡng mặc định 60, đổi bằng
   biến môi trường `F07_EXPORT_MIN_SCORE`; client có thể truyền `min_score`. Mọi ngưỡng phải trong [20, 100]
   (F04: điểm < 20 không xuất). Cấu hình sai → app từ chối khởi động.
4. Decay tính theo `generated_at` của ảnh chụp; job phải ghi lại ảnh chụp mỗi giờ.

## Xác thực và nhật ký
- Cùng cơ chế của portal_api: JWT Cloudflare Access ở header `Cf-Access-Jwt-Assertion`, vai tra theo `sub`
  trong cấu hình server. Vai được xuất: `it`, `analyst`, `admin` và vai máy `export`; vai khác → 403; thiếu/sai
  token → 401.
- Firewall/SIEM dùng service token Cloudflare Access (header `CF-Access-Client-Id`, `CF-Access-Client-Secret`).
  JWT của token có `sub` rỗng; Client ID nằm trong `CF_ACCESS_SERVICE_CLIENT_IDS` thì được vai `export`, chỉ gọi
  được route F07 (B42, có test).
- Không mở cổng mới: route gắn vào app `portal_api` sẵn có (harness cục bộ nghe 127.0.0.1); ra ngoài chỉ qua
  Cloudflare Access.
- Mỗi lần xuất ghi một dòng F22 (`export.blocklist.txt`, `export.blocklist.csv`, `export.suricata.rules`,
  `export.sigma.yml`, `export.taxii`) kèm `type`, `min_score`, `count`. Ghi nhật ký lỗi → 500, không trả dữ liệu.
- Phản hồi thành công và lỗi 4xx/503 có `Cache-Control: no-store`, `Vary: Cf-Access-Jwt-Assertion`.

## Định dạng chi tiết
- **TXT:** một giá trị mỗi dòng, sắp theo giá trị; `type=hash` gồm MD5/SHA-1/SHA-256.
- **CSV:** ô bắt đầu bằng `= + - @` được thêm dấu `'` để chống CSV injection khi mở bằng Excel.
- **Suricata:** sid trong dải riêng 1.600.000–1.699.999 (vùng luật cục bộ), `rev:1`, `msg` ghi loại, giá trị,
  điểm và tên nguồn (đã lọc ký tự an toàn). IPv4 → `alert ip ... <>`; domain → `dns.query; dotprefix; endswith`
  (khớp tên miền và tên miền con); URL `http://` → `http.host` + `http.uri`. URL HTTPS và hash không có luật
  Suricata (Suricata không thấy được) — dùng Sigma.
- **Sigma:** `id` UUIDv5 cố định theo loại luật; `dns` (trường `query`), `proxy` (`cs-host` + `c-uri|contains`),
  `process_creation` (`Hashes|contains` dạng Sysmon `SHA256=...`). Mọi giá trị là chuỗi có ngoặc kép.
- **TAXII 2.1:** chỉ đọc (`can_write: false`), một collection; media type `application/taxii+json;version=2.1`
  (Accept khác → 406); object là `indicator` STIX 2.1 có `id` UUIDv5 ổn định theo IOC, `pattern` STIX, marking TLP
  chuẩn STIX 2.1 (CLEAR = TLP:WHITE cũ). `modified` = lần cuối thấy IOC. `date_added` = lúc hệ thống nhận IOC
  hoặc nhận lần thấy mới (`added_at` trong ảnh chụp), nên IOC nhập muộn vẫn tới máy khách. Hỗ trợ `added_after`,
  `limit` (1–1000, mặc định 100), `next` (khóa phân trang mờ), `match[type]`; tham số lạ → 400. Header
  `X-TAXII-Date-Added-First/Last`. Indicator không chứa điểm (điểm decay hằng ngày mà `modified` không đổi).

## Tiêu chí chấp nhận
- [x] Không có IOC trong allowlist hoặc trùng tài sản trong mọi đầu ra (test).
- [x] Không có IOC TLP:AMBER/RED; nguồn AMBER không làm tăng điểm (test).
- [x] Ngưỡng cấu hình được, ngoài [20, 100] bị từ chối (test).
- [x] TAXII đúng schema; indicator qua `stix2-validator` (test).
- [x] Luật Suricata đúng cú pháp tối thiểu, sid không trùng và trong dải riêng; Sigma là YAML hợp lệ, đủ trường (test).
- [ ] `suricata -T` và `sigma check` (pySigma) trên máy Ubuntu với tệp xuất thật.
- [ ] Wazuh trong lab sinh cảnh báo khi máy nạn nhân truy cập domain có trong blocklist.
- [ ] Job đồng bộ OpenCTI → ảnh chụp JSON chạy mỗi giờ.

## Giới hạn đã biết
- 100.000 IOC: lần lọc đầu ~10 giây (máy dev), các lần sau dùng bộ nhớ đệm 1 mục/tiến trình (~0,03 s cho TXT,
  ~1 s mỗi trang TAXII 1.000 object). Đọc lại tệp chỉ khi mtime/kích thước đổi; job nên ghi tệp tạm rồi đổi tên.
- TAXII chưa có `manifest`, `versions`, lấy object theo id, `match[id|version|spec_version]`; lỗi trả theo dạng
  chung của portal (`{"error": ...}`) thay vì error message TAXII.
- IOC bị hạ điểm dưới ngưỡng không có bản "revoke" trên TAXII; client nên kéo lại toàn bộ định kỳ.
- Suricata tối đa 100.000 luật (hết dải sid thì trả lỗi 500).
- `default`/`api_roots` của TAXII dựng từ URL của request; sau proxy cần bật proxy headers cho uvicorn [CẦN KIỂM].
- Tên miền/URL bị analyst đánh dấu sai sau khi đã xuất chỉ biến mất ở lần kéo kế tiếp.

## Không làm trong phạm vi này
- Danh sách CDB cho Wazuh; IPv6/email trong blocklist (vẫn có trong TAXII).

## Rủi ro và câu hỏi còn mở
- Service token mới thử bằng test và lab với token admin; chưa thử với token Cloudflare thật [CẦN KIỂM].
- Ảnh chụp cũ (job chết) làm điểm không decay tiếp; client nhìn `X-Generated-At` để phát hiện.

## Chia task
1. (Xong B36) Bộ lọc chung, 4 định dạng tệp, TAXII 2.1 chỉ đọc, audit F22, test offline.
2. (Xong B42) Job `connectors/scheduler/opencti_sync.py` ghi `F07_EXPORT_SNAPSHOT_PATH` (GraphQL, chỉ đọc);
   B45 ghi thêm `related` cho dashboard F06.
3. (Xong phần mã B42) Danh tính máy cho firewall/SIEM bằng service token; còn thử với pfSense/Wazuh trong lab.
4. Chạy `suricata -T`, `sigma check` trên Ubuntu; chụp bằng chứng cho báo cáo.
