# Nguồn CERT-FR (ANSSI) — feed MISP công khai

Đối chiếu ngày 19/12/2026.

- Tài liệu nguồn: https://cert.cyber.gouv.fr/ioc/CERTFR-2022-IOC-001/ (phiên bản cuối 14/02/2023). Feed: https://misp.cert.ssi.gouv.fr/feed-misp (định dạng "MISP feed": `manifest.json` liệt kê sự kiện, mỗi sự kiện một tệp `<uuid>.json`). Không cần khóa API.
- Quyền dùng: trang tài liệu ghi các IOC được gắn TLP:CLEAR "dont la diffusion est libre" (phân phối tự do). Chân trang site ghi nội dung theo giấy phép etalab-2.0 trừ khi có ghi chú quyền bên thứ ba. [CẦN KIỂM] etalab-2.0 có áp cho dữ liệu feed hay không; Etalab 2.0 yêu cầu ghi nguồn và ngày cập nhật, connector giữ tên nguồn và URL sự kiện trong `external_references`. Không chuyển dữ liệu này đi huấn luyện AI khi chưa kiểm.
- robots.txt (https://misp.cert.ssi.gouv.fr/robots.txt) trả HTTP 404 khi kiểm ngày 19/12/2026 (máy chủ lưu tệp tĩnh). Theo RFC 9309 mục 2.3.1.3, robots 4xx nghĩa là không có quy tắc hạn chế; fetcher chỉ chấp nhận 404 cho nguồn bật `allow_missing_robots`, lỗi khác (403, 5xx) vẫn dừng.
- Mỗi lần chạy: robots, `manifest.json` (GET có điều kiện theo ETag), rồi tối đa 10 sự kiện cập nhật gần nhất, cách nhau 5 giây (khoảng 1 phút). Manifest không đổi thì nguồn trả 304 và không tải lại sự kiện. Lịch 6 giờ (sources.toml).
- Chỉ lấy thuộc tính `to_ids` = true thuộc loại ip-src/ip-dst (kể cả `|port`), domain, hostname, url, md5, sha1, sha256, filename|hash; cả thuộc tính nằm trong Object. Bỏ email (dữ liệu cá nhân), URL có thông tin đăng nhập, IP nội bộ, giá trị hỏng. Khóa sự kiện phải là uuid hợp lệ (manifest là dữ liệu không tin cậy, không cho chèn đường dẫn).
- TLP lấy theo tag sự kiện: tlp:white/clear → CLEAR, green, amber, red; không có tag → CLEAR (theo tuyên bố của nguồn); nhãn khác (ví dụ amber+strict) → bỏ cả sự kiện để không hạ mức chia sẻ.
- first_seen = last_seen = `timestamp` của thuộc tính (lần cập nhật gần nhất trong MISP), không phải giờ phát hiện thật.
- Chạy thử live một lần (19/12/2026, qua scheduler): manifest 18.509 byte (Last-Modified 18/11/2026); 10 sự kiện, 1.005 thuộc tính, 791 IOC hợp lệ, 214 bị loại. Theo loại: domain 292, md5 149, ipv4 135, sha256 91, sha1 87, url 37. Cả 10 sự kiện gắn tlp:clear.
- Admiralty đề xuất B cho CERT quốc gia [CẦN KIỂM nhóm duyệt]. Giới hạn: mỗi tệp 2 MiB (sự kiện lớn hơn làm lần chạy lỗi, scheduler giữ dữ liệu cũ và backoff) [CẦN KIỂM], tổng 50.000 thuộc tính mỗi lần.
- Fixture `certfr_synthetic.json` là DỮ LIỆU GIẢ LẬP (miền .example, uuid giả); không commit dữ liệu thật.
