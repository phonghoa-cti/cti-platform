# F03 — Làm giàu IOC (enrichment)

- Vai: Hạ tầng & Dữ liệu · Mốc: v0.5 · Trạng thái: Nháp (khớp mã ngày 19/12/2026: B37 lõi, B43 khối portal, B45 câu trung tính cho IT; chưa chạy với khóa thật)
- Mã: `core/phonghoa_core/enrich/` · Test: `core/tests/test_enrich*.py`, `portal_api/tests/test_ioc_lookup_enrich.py`

## Mục tiêu
Analyst xem một IOC thì thấy thêm: chủ sở hữu/ngày đăng ký tên miền, quốc gia/ASN của IP, điểm VirusTotal và
AbuseIPDB, cổng mở theo Shodan. Hai nguồn VirusTotal/AbuseIPDB được tính vào điểm F04 theo quy tắc công khai.

## Quyết định
Bản nháp cũ định dùng connector `internal-enrichment` của OpenCTI. B37 chọn tự viết thư viện nhỏ trong
`phonghoa_core` vì: chặn TLP, cache, rate limit nằm một chỗ và có test; chạy ngoại tuyến bằng fixture;
dùng chung được cho portal, CLI và MCP. Chỉ dùng stdlib (`urllib`, `sqlite3`), không thêm dependency.
Connector OpenCTI vẫn có thể thêm sau nếu nhóm muốn kết quả ghi thẳng vào OpenCTI.

## Provider
| Tên (`name`) | Nhãn | Loại IOC | Khóa (biến môi trường) | Trường trả về | Hạn mức đặt trong mã | Giới hạn/điều khoản nguồn |
|---|---|---|---|---|---|---|
| `rdap` | WHOIS/RDAP | IPv4, IPv6, domain | không cần | registered, expires, registrar, registrant, status; IP: network, country, range | 30 lượt/phút (tự đặt) | RDAP chuẩn RFC 9082/9083 qua `rdap.org` (chuyển hướng tới máy chủ của nhà đăng ký). Hạn mức của rdap.org và việc tên miền `.vn` có RDAP hay không: [CẦN KIỂM] |
| `geoip` | GeoIP/ASN | IPv4, IPv6 | `IPINFO_TOKEN` | country, country_name, asn, as_name, as_domain | 60 lượt/phút (tự đặt) | IPinfo Lite: miễn phí, cần token; dữ liệu theo CC BY-SA 4.0, phải ghi nguồn [CẦN KIỂM] |
| `virustotal` | VirusTotal | IP, domain, URL, MD5/SHA1/SHA256 | `VIRUSTOTAL_API_KEY` | malicious, suspicious, engines, reputation, last_analysis | 4 lượt/phút, 500 lượt/ngày | Public API: 4 lượt/phút, 500 lượt/ngày; không dùng cho sản phẩm thương mại [CẦN KIỂM điều khoản] |
| `abuseipdb` | AbuseIPDB | IPv4, IPv6 | `ABUSEIPDB_API_KEY` | confidence, reports, country, isp, usage, tor, whitelisted, last_reported | 1.000 lượt/ngày | Gói miễn phí khoảng 1.000 lượt `check`/ngày [CẦN KIỂM] |
| `shodan` | Shodan | IPv4, IPv6 | `SHODAN_API_KEY` | ports, hostnames, org, os, vulns (tối đa 20), last_update | 1 lượt/giây, 1.000 lượt/ngày (tự đặt) | API giới hạn 1 lượt/giây; tài khoản miễn phí có tra `host` được không: [CẦN KIỂM]. Shodan chỉ nhận khóa qua query string nên URL không bao giờ được in ra |

Không có cơ sở dữ liệu GeoIP cục bộ trong repo nên dùng nguồn miễn phí (IPinfo Lite). Nếu sau này có tệp
GeoLite2/DB-IP cục bộ thì thêm một provider đọc tệp; provider cục bộ không gửi dữ liệu ra ngoài.

## Luồng xử lý (mỗi provider)
1. **Chặn TLP**: chỉ `TLP:CLEAR` và `TLP:GREEN` được gửi ra ngoài. `TLP:AMBER`, `TLP:AMBER+STRICT`,
   `TLP:RED` và mọi giá trị lạ → trạng thái `blocked_tlp`, không đọc cache, không gọi mạng.
2. Provider không hỗ trợ loại IOC → bỏ qua (không xuất hiện trong kết quả).
3. **Thiếu khóa API** (biến môi trường rỗng) → `disabled`, không ném lỗi.
4. **Chế độ mạng thật mặc định TẮT** → `disabled` cho tới khi đặt `PHONGHOA_ENRICH_LIVE=1`.
5. **Cache SQLite 24 giờ** theo (provider, loại IOC, giá trị). Chỉ cache `ok` và `not_found`; lỗi không cache.
6. **Rate limit**: bảng `calls` trong cùng tệp SQLite đếm lượt gọi theo cửa sổ trượt; hết hạn mức → `rate_limited`
   ngay (không ngủ chờ). Vì nằm trong SQLite nên đúng cả giữa nhiều lần chạy CLI.
7. **Gọi HTTPS** bằng `urllib`, timeout 10 giây, giữ kiểm tra TLS mặc định. HTTP 429/5xx hoặc lỗi mạng → thử lại
   tối đa 2 lần, chờ 1 rồi 2 giây; mỗi lần thử đều tính vào hạn mức. 404 → `not_found`; 401/403 → `error`.
   Thông báo lỗi chỉ ghi mã HTTP hoặc tên lỗi, không ghi URL/khóa.

Trạng thái: `ok`, `not_found`, `disabled`, `blocked_tlp`, `rate_limited`, `error`.

## Tác động lên điểm F04
Hàm riêng `phonghoa_core.enrich.score_with_enrichment(inp, report)`; công thức gốc `phonghoa_core.scoring` giữ nguyên.
- VirusTotal xác nhận độc hại khi ≥ 3 engine báo `malicious`; AbuseIPDB khi `abuseConfidenceScore` ≥ 75.
- Mỗi xác nhận = thêm 1 nguồn xác nhận độc lập, độ tin cậy Admiralty C (0,6); độ tin cậy chung là trung bình
  theo số nguồn. IOC chưa có trong feed nhưng VirusTotal xác nhận: 100 × 0,6 × (1 − e^−0,7) ≈ 30 điểm.
- Không có xác nhận ngoài → điểm bằng đúng `score(inp)`. IOC trong allowlist vẫn 0 điểm.
- RDAP, GeoIP, Shodan chỉ là ngữ cảnh, không cộng điểm. Lý do in thêm: "(có N xác nhận từ làm giàu: ...)".

## Cách dùng
- CLI: `python -m phonghoa_core.enrich <ioc> [--tlp TLP:GREEN] [--json] [--db tệp.sqlite]`
  (cache mặc định `~/.cache/phonghoa/enrich.sqlite` hoặc biến `PHONGHOA_ENRICH_DB`).
- Demo ngoại tuyến: `python -m phonghoa_core.enrich 45.137.21.9 --fixtures core/tests/fixtures/enrich`
  (phản hồi GIẢ LẬP, cache để trong RAM).
- Khi tra cứu: `LookupService(..., enricher=Enricher(EnrichStore(path)))` rồi gọi `lookup_enriched(raw, roles)`.
  Trả về `EnrichedLookup(response, enrichment, enriched_score)`; `response` giữ nguyên như `lookup()`.
  Mức TLP để chặn lấy từ bản ghi đầy đủ (mọi TLP) và các nguồn của IOC, không theo vai trò người hỏi; không đọc
  được mức TLP → coi như `TLP:RED`. IOC trong allowlist không được làm giàu.
- Portal: `GET /api/ioc/enrichment?value=...` (`portal_api/enrichment_api.py`, hợp đồng ở `api-portal.md`).
  Analyst/admin thấy `blocked_tlp`; vai IT nhận đúng phản hồi của IOC mà nguồn chưa có dữ liệu (`not_found`,
  hoặc `disabled` nếu provider chưa bật), để không suy ra được kho có dữ liệu AMBER/RED về IOC đó.

## Tiêu chí chấp nhận
- [x] 5 provider, mỗi provider có fixture giả lập và test parse.
- [x] Cache 24 giờ, rate limit từng provider, retry có giới hạn — có test.
- [x] Thiếu khóa → provider tự tắt; IOC TLP:AMBER/RED không gửi ra ngoài — có test.
- [x] Khóa API chỉ đọc từ biến môi trường, không có trong repo; test không gọi mạng.
- [ ] ≥ 3 nguồn chạy thật trên IP, domain, hash (cần khóa thật + `PHONGHOA_ENRICH_LIVE=1`).
- [ ] Không vượt giới hạn miễn phí trong 7 ngày chạy (ghi số lượt gọi vào devlog; đếm bằng bảng `calls`).
- [x] Portal hiển thị khối "Làm giàu" (B43); IT không phân biệt được IOC bị chặn TLP với IOC không có dữ liệu,
      có test so phản hồi giống hệt (B45).

## Không làm
- Không tự động làm giàu toàn bộ IOC từ feed (vượt hạn mức API); chỉ làm khi analyst yêu cầu.
- Không gửi IOC TLP:AMBER/RED ra ngoài, kể cả khi người dùng đổi tham số.

## Rủi ro và câu hỏi còn mở
- Điều khoản VirusTotal Public API với triển khai cho doanh nghiệp [CẦN KIỂM].
- Ngưỡng 3 engine / 75 điểm là lựa chọn của nhóm, cần nhóm AI & Agent duyệt cùng công thức F04.
- `deploy/.env.example` chưa có `SHODAN_API_KEY`, `IPINFO_TOKEN`, `PHONGHOA_ENRICH_LIVE`.
