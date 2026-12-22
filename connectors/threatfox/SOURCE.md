# Nguồn ThreatFox — abuse.ch (IOC do cộng đồng gửi, có tên họ mã độc)

Đối chiếu ngày 22/12/2026.

- Tài liệu: https://threatfox.abuse.ch/api/ . Endpoint dùng: `POST https://threatfox-api.abuse.ch/api/v1/`, thân `{"query": "get_iocs", "days": 1}`. API cho `days` từ 1 đến 7 (theo first_seen). Tài liệu không ghi giới hạn số lần gọi, chỉ nhắc fair use.
- Khóa: bắt buộc header `Auth-Key`, lấy miễn phí ở https://auth.abuse.ch/ . Connector đọc biến môi trường `ABUSECH_AUTH_KEY`. Thiếu khóa thì scheduler bỏ qua nguồn (`skipped_no_key`), không tải nặc danh. Không dùng bản xuất tệp (`/v2/files/exports/<khóa>/...`) vì cách đó đặt khóa vào URL.
- Điều khoản: abuse.ch Terms of Use (https://abuse.ch/terms-of-use/, hiệu lực 04/11/2025, cập nhật 21/10/2026):
  - mục 3.1: người dùng đã xác thực được dùng miễn phí cho mục đích phi lợi nhuận, trong giới hạn sử dụng;
  - mục 4.1: dùng thương mại có thể cần gói trả phí do Spamhaus quản lý;
  - mục 7.3: không sao chép, sửa đổi hay tạo sản phẩm phái sinh từ nền tảng, và không dùng để huấn luyện AI, khi chưa được chấp thuận. Không đưa dữ liệu này vào huấn luyện.
  - [CẦN KIỂM] Phát lại IOC cho bên thứ ba qua blocklist/TAXII (F07) có cần abuse.ch chấp thuận không. Đồ án chỉ dùng nội bộ trên lab; triển khai cho doanh nghiệp thật phải hỏi abuse.ch trước.
- robots.txt: `threatfox-api.abuse.ch/robots.txt` trả 301 về trang tài liệu, không có quy tắc riêng. Connector đọc `https://threatfox.abuse.ch/robots.txt` trước mỗi lần tải (không cấm đường dẫn API).
- Trường dùng: `ioc`, `ioc_type`, `malware_printable`, `confidence_level`, `first_seen`, `last_seen` (có thể null), `is_compromised`, `tags`. Loại nhận: `ip:port` (bỏ cổng), `domain`, `url`, `md5_hash`, `sha1_hash`, `sha256_hash`; loại khác bị bỏ. Bỏ IOC có `confidence_level` dưới 50 (50 là mức mặc định khi gửi).
- Quan hệ: `malware_printable` là tên Malpedia, sinh Malware và quan hệ `indicates`. Tên bắt đầu bằng "Unknown" hoặc có ký tự lạ thì không tạo quan hệ.
- Hạn: `valid_until = last_seen + 180 ngày`, vì ThreatFox tự cho IOC hết hạn sau 6 tháng (áp dụng từ 01/05/2025).
- TLP:CLEAR (dữ liệu xem công khai trên trang; phản hồi API không ghi TLP) [CẦN KIỂM nhóm duyệt]. TLP không thay cho điều khoản ở trên.
- Admiralty đề xuất C [CẦN KIỂM nhóm duyệt]: IOC do cộng đồng gửi, thấp hơn Feodo (B). Một nguồn C cho khoảng 30 điểm F04 khi mới.
- Lịch: 60 phút. Dùng chung fetcher: timeout 15 giây, tối đa 5 lượt thử, không theo redirect, tối đa 2 MiB. Lần chạy thật dùng 1,64 MB (78% giới hạn). Ngày nào vượt 2 MiB thì lần đó báo lỗi và giữ bản cũ.
- Chạy thử live một lần (22/12/2026, không đẩy vào OpenCTI): 1.715 dòng, 0 dòng bị loại, 1.652 IOC khác nhau; 514 IOC có tên mã độc. 1.174 dòng nguồn ghi "Unknown ..." nên không có quan hệ. 337 dòng có `is_compromised = True`.
- Tài sản hợp pháp bị chiếm (`is_compromised = True` hoặc tag `compromised`): vẫn thu thập, Indicator mang nhãn `compromised`. Job đồng bộ ghi `no_export: true` cho các IOC này và mọi domain/URL cùng tên miền (URL trên host đó, tên miền con, tên miền cha), nên F07 (blocklist, Suricata, Sigma, TAXII) không xuất; tra cứu W02 và dashboard F06 vẫn thấy. Chọn đánh dấu thay vì bỏ lúc đọc feed vì người dùng cần tra được máy mình đã ghé một trang bị chiếm. Đánh dấu rộng như vậy vì ThreatFox thường chỉ gắn cờ domain, không gắn cờ URL hay bản `www.` của domain đó.
- Fixture `threatfox_synthetic.json` là DỮ LIỆU GIẢ LẬP (tên miền `.example`/`.invalid`, TEST-NET).
