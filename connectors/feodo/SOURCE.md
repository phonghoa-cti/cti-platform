# Nguồn Feodo Tracker — abuse.ch (blocklist IP máy chủ điều khiển botnet)

Đối chiếu ngày 19/12/2026.

- Trang: https://feodotracker.abuse.ch/blocklist/ . Endpoint dùng: https://feodotracker.abuse.ch/downloads/ipblocklist.json (bộ "Standard IOCs", JSON). Trang nói blocklist sinh lại mỗi 5 phút, khuyến nghị cập nhật ít nhất 15 phút một lần. Không dùng bản "Aggressive" vì trang cảnh báo bản này gây báo nhầm.
- Giấy phép: abuse.ch Terms of Use (https://abuse.ch/terms-of-use/, hiệu lực 04/11/2025, cập nhật 21/10/2026) mục 3.4: Feodo Tracker, SSL Blacklist và YARAify dùng tự do theo CC0, cả mục đích thương mại lẫn phi thương mại; dữ liệu "best effort", abuse.ch không chịu trách nhiệm báo nhầm. Mục 7.3 cấm thu thập khối lượng lớn tự động và cấm dùng dữ liệu để huấn luyện AI khi chưa có chấp thuận bằng văn bản. [CẦN KIỂM] điều cấm AI ở mục 7.3 có áp cho bộ dữ liệu CC0 hay không; mặc định không đưa dữ liệu này vào huấn luyện.
- Không cần Auth-Key (trang blocklist không yêu cầu; chạy thử 19/12/2026 thành công không có khóa).
- robots.txt quan sát 19/12/2026: `User-agent: *` / `Disallow:` (không cấm). Connector vẫn đọc robots trước mỗi lần tải.
- Trường JSON quan sát: ip_address, port, status, hostname, as_number, as_name, country, first_seen (UTC, "YYYY-MM-DD HH:MM:SS"), last_online (ngày hoặc null), malware. Connector lấy IP, first_seen, last_online; last_seen = max(first_seen, last_online). Trường malware (B48) sinh Malware + quan hệ `indicates` cho F06; tên chuẩn hóa theo bảng `MALWARE_NAMES` trong `src/parse.py` (alias lấy từ trang chủ Feodo Tracker và Malpedia), giá trị trống/lạ thì không tạo quan hệ. Chưa dùng port, AS.
- Chạy thử live một lần (19/12/2026, qua scheduler): HTTP 200, 1.763 byte, 5 IP hợp lệ, 0 dòng bị loại; ETag và Last-Modified có trả về (Last-Modified 30/06/2026; last_online mới nhất trong dữ liệu là 12/03/2026). [CẦN KIỂM] nguồn còn được cập nhật thường xuyên không: danh sách rất nhỏ và có vẻ ít thay đổi.
- TLP:CLEAR (dữ liệu công khai CC0). Admiralty đề xuất B [CẦN KIỂM nhóm duyệt]; confidence của Indicator tính bằng công thức F04 với số nguồn xác nhận.
- Lịch: 30 phút (sources.toml), GET có điều kiện (If-None-Match/If-Modified-Since) nên lần chạy không đổi chỉ tốn một phản hồi 304. Dùng chung fetcher: timeout 15 giây, cách request 5 giây, tối đa 5 lượt thử, không theo redirect, tối đa 2 MiB và 20.000 dòng.
- Fixture `feodo_synthetic.json` là DỮ LIỆU GIẢ LẬP (AS 64500 dành riêng, quốc gia ZZ, malware "SyntheticBot"); không commit dữ liệu thật.
- Đã khảo sát và KHÔNG dùng: SSLBL Botnet C2 IP Blacklist (https://sslbl.abuse.ch/blacklist/sslipblacklist.csv). Tệp tải ngày 19/12/2026 chỉ còn phần đầu và ghi "This list has been deprecated on 2025-01-03", 0 bản ghi.
