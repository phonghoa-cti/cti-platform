# Nguồn IPsum — stamparm (IP độc hại tổng hợp từ 30+ blacklist công khai)

Đối chiếu ngày 19/12/2026.

- Trang: https://github.com/stamparm/ipsum . Endpoint dùng: https://raw.githubusercontent.com/stamparm/ipsum/master/levels/5.txt (IP có mặt trên ít nhất 5 danh sách, mỗi dòng một IP, không có tiêu đề). README nói các danh sách nguồn được tải và xử lý tự động mỗi 24 giờ; lịch sử commit "Automatic update" hằng ngày (commit gần nhất quan sát: 19/12/2026 02:05 UTC).
- Giấy phép: The Unlicense (tệp LICENSE của repo và huy hiệu trong README): dữ liệu thuộc phạm vi công cộng, dùng được cho mọi mục đích, cả thương mại lẫn phi thương mại. [CẦN KIỂM] IPsum tổng hợp từ các danh sách công khai mà maltrail theo dõi; điều khoản của từng danh sách gốc chưa được kiểm riêng. Nhóm dựa vào giấy phép do người phát hành bản tổng hợp công bố.
- Không cần tài khoản hay khóa API.
- robots.txt: `https://raw.githubusercontent.com/robots.txt` trả 404 (quan sát 19/12/2026). Theo RFC 9309 mục 2.3.1.3, 404 nghĩa là không có quy tắc hạn chế (`allow_missing_robots`, giống connector CERT-FR). Connector vẫn đọc robots trước mỗi lần tải.
- Chọn mức 5 thay vì mức 3 mà README gợi ý: mức 5 giữ IP được nhiều nguồn xác nhận hơn, và khoảng 4.300 IP mỗi ngày vừa sức lab OpenCTI trên laptop. Mức 3 khoảng 21.000 IP; tệp đầy đủ `ipsum.txt` (2,45 MB) vượt giới hạn 2 MiB của fetcher dùng chung.
- Thời điểm: tệp mức không ghi ngày. `fetch.py` thêm dòng `# phonghoa-fetched-at: <giờ UTC>` vào đầu bản lưu cache; `parse.py` lấy giờ này làm first_seen = last_seen. Khi nguồn trả 304 hoặc lỗi, scheduler đọc lại cache cũ nên IOC giữ đúng tuổi lần tải cuối và bị giảm điểm theo F04, không được "làm mới" giả. Bản lưu cache vì vậy không trùng byte với tệp gốc. Dòng `#` khác bị bỏ qua.
- Chạy thử live một lần (19/12/2026, qua scheduler): HTTP 200, 4.290 IP hợp lệ, 0 dòng bị loại, có ETag (GitHub không trả Last-Modified).
- Lưu ý chất lượng: danh sách có cả máy quét nghiên cứu (ví dụ Censys, modat) vì các blacklist gốc ghi nhận chúng. Allowlist F02 và ngưỡng F07 vẫn áp dụng; chặn tự động cần nhóm IT duyệt.
- TLP:CLEAR (dữ liệu công khai). Admiralty đề xuất C [CẦN KIỂM nhóm duyệt]: nguồn tự động, tổng hợp. Một nguồn mức C, IOC mới tải được khoảng 30 điểm theo F04 (100 × 0,6 × (1 − e^−0,7)); IP giảm 0,05 mỗi ngày.
- Lịch: 360 phút (sources.toml), GET có điều kiện (If-None-Match) nên lần chưa đổi chỉ tốn một phản hồi 304. Dùng chung fetcher: timeout 15 giây, tối đa 5 lượt thử, không theo redirect, tối đa 2 MiB và 50.000 dòng.
- Fixture `ipsum_synthetic.txt` là DỮ LIỆU GIẢ LẬP (ghi rõ ở dòng 2); không commit dữ liệu thật.

## Đã khảo sát và KHÔNG dùng (19/12/2026)

- abuse.ch URLhaus (`/downloads/csv_recent/`, `/downloads/text_online/`): HTTP 410 khi tải không có Auth-Key. Cần tài khoản abuse.ch (miễn phí); connector không tự đăng ký, để chủ quyết định.
- Emerging Threats `blockrules/compromised-ips.txt`: cập nhật hằng ngày, tệp `.rules` cùng thư mục ghi giấy phép BSD, nhưng `rules.emergingthreats.net/robots.txt` là `User-agent: *` / `Disallow: /`. Fetcher dùng chung tôn trọng robots nên không dùng.
- blocklist.de `lists/all.txt`: miễn phí, IP tấn công trong 48 giờ, nhưng trang Terms chỉ nói về tài khoản, không có giấy phép cho danh sách xuất [CẦN KIỂM]; robots.txt chuyển hướng 302 rồi 404.
- CINS Army `ci-badguys.txt`: không tìm thấy điều khoản dùng; robots.txt trả trang lỗi HTML.
- OpenPhish Community (GitHub `openphish/public_feed`): README ghi "Non-commercial use only".
- C2IntelFeeds (`drb-ra/C2IntelFeeds`): CC BY-NC-SA 4.0, phi thương mại.
- threatview.io: feed cộng đồng miễn phí, robots cho phép, nhưng chưa tìm thấy điều khoản sử dụng trên trang chính thức [CẦN KIỂM].
- DigitalSide Threat-Intel: MIT nhưng commit cuối 18/10/2024, không còn cập nhật.
