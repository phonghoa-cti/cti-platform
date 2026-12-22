# Nguồn URLhaus — abuse.ch (URL đang phát tán mã độc)

Đối chiếu ngày 22/12/2026.

- Tài liệu: https://urlhaus-api.abuse.ch/ . Endpoint dùng: `GET https://urlhaus-api.abuse.ch/v1/urls/recent/` (URL thêm trong 3 ngày gần nhất, tối đa 1.000).
- Khóa: header `Auth-Key`, biến môi trường `ABUSECH_AUTH_KEY`, dùng chung với ThreatFox (`connectors/threatfox/src/fetch.py`). Thiếu khóa thì bỏ qua nguồn. Không dùng bản xuất tệp vì https://urlhaus.abuse.ch/api/ yêu cầu đặt khóa trong URL. Địa chỉ tải cũ (`/downloads/...`) trả 410 từ 21/10/2026.
- **ĐANG TẮT live (`terms_confirmed = false`).** `https://urlhaus-api.abuse.ch/robots.txt` ghi `User-agent: *` / `Disallow: /` (xem 22/12/2026). Tài liệu chính thức lại hướng dẫn gọi API này bằng chương trình với khóa cá nhân, nên có thể hiểu robots chỉ nhắm tới bot lập chỉ mục. Đó là cách hiểu của nhóm, chưa có xác nhận. Trước đây nhóm đã loại Emerging Threats vì robots tương tự, nên việc này để chủ quyết định. Đồng ý thì đổi `terms_confirmed = true` trong `connectors/scheduler/sources.toml`; không cần sửa mã (connector đọc robots của trang tài liệu `urlhaus.abuse.ch`).
- Điều khoản: như ThreatFox (Terms of Use mục 3.1, 4.1, 7.3), xem `connectors/threatfox/SOURCE.md`, gồm cả câu hỏi về phát lại qua F07.
- Trường dùng: `url`, `date_added` (first_seen = last_seen), `tags`.
- Quan hệ: URLhaus không có trường tên mã độc, chỉ có tag tự do. Chỉ tag nằm trong bảng `TAG_MALWARE` (`src/parse.py`, tên theo Malpedia) mới sinh Malware và `indicates`; tag khác bị bỏ qua, không đoán.
- Hạn: `valid_until = date_added + 90 ngày`, theo cửa sổ 90 ngày của bản xuất đầy đủ mà URLhaus công bố.
- TLP:CLEAR, Admiralty C: đề xuất [CẦN KIỂM nhóm duyệt], cùng lý do với ThreatFox.
- Lịch: 60 phút (nguồn yêu cầu không tải bản xuất dày hơn 5 phút một lần).
- Chạy thử live đúng một lần theo yêu cầu của chủ (22/12/2026, không đẩy vào OpenCTI; lịch tự động vẫn tắt): 1.000 URL (đúng mức tối đa, đều trong ngày 22/12), 0 dòng bị loại. Đa số tag không phải tên mã độc có trong bảng nên phần lớn URL không có quan hệ.
- Fixture `urlhaus_synthetic.json` là DỮ LIỆU GIẢ LẬP (tên miền `.example`/`.invalid`, TEST-NET).
