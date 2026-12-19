# Quyển báo cáo đồ án Phong Hỏa — hướng dẫn biên tập

## Thứ tự tệp

| Tệp | Nội dung |
|---|---|
| `00-mo-dau.md` | Mở đầu: bối cảnh, bài toán, câu hỏi nghiên cứu, mục tiêu, phạm vi, phương pháp, kết quả tới 19/12/2026, bố cục |
| `01-co-so-ly-thuyet.md` | Chương 1. Cơ sở lý thuyết |
| `02-khao-sat.md` | Chương 2. Khảo sát: TIP, nguồn dữ liệu, nghiên cứu liên quan, khoảng trống |
| `03-phan-tich-thiet-ke.md` | Chương 3. Phân tích và thiết kế hệ thống (kể cả F18–F22) |
| `04-trien-khai-thuc-nghiem.md` | Chương 4. Triển khai và thực nghiệm |
| `05-ket-luan.md` | Kết luận và hướng phát triển |
| `90-tai-lieu-tham-khao.md` | Tài liệu tham khảo bên ngoài, một danh sách IEEE đánh số liên tục |
| `91-phu-luc.md` | Phụ lục A–E: cài đặt, prompt, bộ dữ liệu, khai báo dùng AI, danh mục tài liệu nội bộ `[E1]`–`[E16]` |
| `hinh/` | Ảnh chụp màn hình dùng trong quyển; ảnh chạy trên dữ liệu giả lập phải ghi rõ trong chú thích |
| `CAU_HOI_NHOM.md` | Câu hỏi và quyết định chờ nhóm; không đưa vào quyển nộp |

Bản thảo theo chương cũ (`chuong-*.md`) vẫn nằm ngoài git ở thư mục `thesis/` của checkout gốc; nội dung đã được gộp vào các tệp trên, không sửa tiếp ở bản cũ.

## Quy ước đánh số

- Mục: Mở đầu và Kết luận đánh số 1, 2, 3…; chương đánh số `chương.mục.tiểu mục`.
- Bảng, hình, đoạn mã đánh số theo chương: Mở đầu dùng `0.x`, Chương 1–4 dùng `1.x`–`4.x`, Kết luận dùng `KL.x`, phụ lục dùng chữ cái (`A.1`, `E.1`).
- Trích dẫn: số trong ngoặc vuông theo thứ tự xuất hiện lần đầu khi đọc lần lượt 00 → 05 → 91; dãy từ ba số liên tiếp viết `[a]–[c]`. Tài liệu nội bộ của nhóm (đề cương, ADR, đặc tả, biên bản, kho mã) không vào danh mục tham khảo mà trích bằng mã `[En]` theo cùng quy tắc thứ tự, liệt kê ở Phụ lục E. Khi thêm hoặc bỏ trích dẫn phải đánh lại số toàn quyển.
- Không chèn mã commit, số PR hay mã việc nội bộ vào câu văn; mốc thời gian ghi bằng ngày.

## Marker

| Marker | Ý nghĩa | Ai xử lý |
|---|---|---|
| `[CẦN KIỂM]` | Nội dung chưa đối chiếu được với nguồn hoặc với mã, môi trường thật | Người phụ trách mục kiểm rồi xóa marker |
| `[CHỜ B42]` | Chờ luồng đầu-cuối trên lab: feed IOC → OpenCTI → ảnh chụp → tra cứu, bảng điều khiển, xuất; RAM và thông lượng trên lab | Điền khi bài kiểm đầu-cuối trên lab nghiệm thu |
| `[CHỜ LLM]` | Chờ chạy C2–C4, IOC bịa và prompt injection với LLM cục bộ | Điền từ artifact đánh giá, không ước lượng |
| `[CẬP NHẬT SAU B44R1]` | Số lấy từ nhánh đánh giá chưa gộp vào nhánh chính | Đối chiếu lại khi vòng sửa của nhánh đánh giá xong, rồi xóa marker |
| `[CHỜ NHÓM]` | Việc nhóm phải tự làm: gán nhãn corpus, đăng ký khóa API, chạy OpenCTI/Telegram thật, khảo sát SUS, kiểm quyền lưu văn bản | Nhóm |
| `[NHÓM ĐIỀN]` | Thông tin chỉ nhóm có (khai báo AI, thông tin cá nhân) | Nhóm |
| `[HÌNH: …]` | Chỗ đặt hình; mô tả nội dung cần vẽ hoặc chụp | Nhóm |

Ô bảng ghi `…` là số liệu chưa đo. Trước khi nộp, `grep -rn "\[CẦN KIỂM\|\[CHỜ\|\[NHÓM ĐIỀN\|\[HÌNH:" thesis/0*.md thesis/9*.md` phải ra 0 dòng (README và CAU_HOI_NHOM chứa marker làm ví dụ nên không tính).

## Hình đã có

| Tệp | Hình | Ảnh |
|---|---|---|
| 04-trien-khai-thuc-nghiem.md | Hình 4.10 | `hinh/tra-cuu-lam-giau-mau.png` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.14 | `hinh/bang-dieu-khien-mau.png` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.15 | `hinh/xuat-du-lieu.png` |

Cả ba ảnh chụp trên dữ liệu giả lập; chú thích trong quyển đã ghi rõ.

## Hình còn thiếu

Các hình dưới đây mới là mô tả, chưa vẽ hoặc chụp. Danh sách sinh từ các marker `[HÌNH:]`:

| Tệp | Hình | Nội dung cần có |
|---|---|---|
| 00-mo-dau.md | Hình 0.1 | Từ dữ liệu mối đe dọa rời rạc đến CTI có ngữ cảnh và quyết định có người kiểm soát |
| 00-mo-dau.md | Hình 0.2 | Kiến trúc logic đề xuất của Phong Hỏa |
| 00-mo-dau.md | Hình 0.3 | Thiết kế thực nghiệm dự kiến: corpus và gold label → bốn cấu hình trích xuất → đối chiếu kết quả |
| 01-co-so-ly-thuyet.md | Hình 1.1 | Vòng đời CTI sáu giai đoạn: định hướng → thu thập → xử lý → phân tích → phổ biến → phản hồi → định hướng |
| 01-co-so-ly-thuyet.md | Hình 1.2 | Vòng đời IOC dự kiến: đầu vào, kiểm tra kiểu và chuẩn hóa, gộp nguồn, chấm điểm và duyệt, phổ biến có điều kiện, decay/thu hồi |
| 01-co-so-ly-thuyet.md | Hình 1.3 | Kim tự tháp Pyramid of Pain do nhóm vẽ lại: Hash values → IP addresses → Domain names → Network/host artifacts → Tools → TTPs |
| 01-co-so-ly-thuyet.md | Hình 1.4 | Diamond Model với bốn đỉnh và quan hệ ở mức khái niệm |
| 01-co-so-ly-thuyet.md | Hình 1.5 | Sơ đồ cấu trúc ATT&CK: tactic liên kết technique và sub-technique, có quan hệ với group/software/campaign và ví dụ hành vi |
| 01-co-so-ly-thuyet.md | Hình 1.6 | Minh họa knowledge graph STIX gồm Report tham chiếu các đối tượng, Malware liên hệ Attack Pattern, Indicator liên hệ đối tượng phù hợp và SCO biểu diễn domain |
| 01-co-so-ly-thuyet.md | Hình 1.7 | Phân biệt STIX (mô hình nội dung) với TAXII (cơ chế trao đổi): client được xác thực → discovery/API Root → Collection → đối tượng CTI được phép |
| 01-co-so-ly-thuyet.md | Hình 1.8 | Cổng kiểm soát chia sẻ: dữ liệu và marking + danh tính/vai trò + phạm vi nhận + trạng thái duyệt → bộ kiểm chính sách backend → cho phép có audit hoặc từ chối |
| 01-co-so-ly-thuyet.md | Hình 1.9 | RAG trong extractor: báo cáo và query → catalog ATT&CK ghim phiên bản → context tham chiếu |
| 01-co-so-ly-thuyet.md | Hình 1.10 | Ranh giới tin cậy của extractor và agent: báo cáo không tin cậy → cổng TLP/parser → model bị giới hạn → validator → hàng đợi người duyệt → backend có quyền tối thiểu → kho/bản xuất |
| 01-co-so-ly-thuyet.md | Hình 1.11 | Người dùng Telegram → Hermes/host → MCP client → MCP server công cụ hẹp → API Phong Hỏa/OpenCTI theo quyền đọc |
| 02-khao-sat.md | Hình 2.1 | Kiến trúc khái niệm OpenCTI gồm platform/API, worker, connector và các dịch vụ dữ liệu phụ trợ |
| 03-phan-tich-thiet-ke.md | Hình 3.1 | Sơ đồ use case tổng quát |
| 03-phan-tich-thiet-ke.md | Hình 3.2 | Sơ đồ trình tự UC07–UC08, từ tiếp nhận văn bản tới quyết định của analyst |
| 03-phan-tich-thiet-ke.md | Hình 3.3 | Kiến trúc tổng thể đề xuất Phong Hỏa. Tô rõ OpenCTI là lõi tích hợp và bốn thành phần nhóm tự phát triển |
| 03-phan-tich-thiet-ke.md | Hình 3.4 | Sơ đồ deployment dự kiến, phân biệt cổng Internet có xác thực (chưa triển khai), mạng dịch vụ nội bộ, máy lab Ubuntu và máy phát triển/kiểm thử riêng. |
| 03-phan-tich-thiet-ke.md | Hình 3.5 | Pipeline connector Việt Nam |
| 03-phan-tich-thiet-ke.md | Hình 3.6 | Sơ đồ X01 |
| 03-phan-tich-thiet-ke.md | Hình 3.7 | Cây điều hướng portal và mẫu bố cục W02/W05 theo DESIGN.md. Gợi ý Mermaid: flowchart TD |
| 03-phan-tich-thiet-ke.md | Hình 3.8 | Sơ đồ đối chiếu CVE–công nghệ, phân biệt dữ liệu tham chiếu với trạng thái khai báo. Gợi ý Mermaid: flowchart LR |
| 03-phan-tich-thiet-ke.md | Hình 3.9 | Sơ đồ trạng thái review bản nháp |
| 03-phan-tich-thiet-ke.md | Hình 3.10 | Sơ đồ trình tự Hermes tra cứu và đề xuất |
| 03-phan-tich-thiet-ke.md | Hình 3.11 | ERD logic cho nghiệp vụ cục bộ |
| 03-phan-tich-thiet-ke.md | Hình 3.12 | Các lớp phòng vệ |
| 04-trien-khai-thuc-nghiem.md | Hình 4.1 | Sơ đồ kiến trúc hiện thực cục bộ, từ TXT/PDF hoặc fixture đến core/extractor, SQLite, FastAPI, gateway và portal |
| 04-trien-khai-thuc-nghiem.md | Hình 4.2 | Kết quả kiểm thử core và ví dụ tra cứu fixture có thẻ giải thích điểm/allowlist |
| 04-trien-khai-thuc-nghiem.md | Hình 4.3 | Hai lượt CLI chạy fixture MST/VSEC và bảng số bài hợp lệ/bị loại |
| 04-trien-khai-thuc-nghiem.md | Hình 4.4 | Trích JSON STIX với Report, SCO, Vulnerability, marking, link nguồn và kết quả validator |
| 04-trien-khai-thuc-nghiem.md | Hình 4.5 | Pipeline X01 C1–C4 |
| 04-trien-khai-thuc-nghiem.md | Hình 4.6 | JSON draft mẫu có source SHA-256, evidence/span, mục keep=true, mục bị allowlist hoặc thiếu bằng chứng và injection_warning |
| 04-trien-khai-thuc-nghiem.md | Hình 4.7 | Ví dụ báo cáo evaluator synthetic-smoke, bảng TP/FP/FN và metric có nhãn dữ liệu giả lập |
| 04-trien-khai-thuc-nghiem.md | Hình 4.8 | Màn /duyet với evidence, mục bị loại và hai thao tác Lưu lựa chọn/Duyệt hoặc Từ chối |
| 04-trien-khai-thuc-nghiem.md | Hình 4.9 | Đối chiếu bản ghi draft/audit (ẩn định danh nhạy cảm) và bundle STIX final selection, checksum, số object |
| 04-trien-khai-thuc-nghiem.md | Hình 4.10 (bổ sung) | /tra-cuu ở các trạng thái allowlisted, not_found và lỗi nguồn |
| 04-trien-khai-thuc-nghiem.md | Hình 4.11 | /tai-san với tab domain/CIDR và tab công nghệ, thêm/sửa một bản ghi giả lập |
| 04-trien-khai-thuc-nghiem.md | Hình 4.12 | /lo-hong với KEV, điểm EPSS/CVSS, chi tiết công nghệ và cảnh báo chưa đánh giá phiên bản |
| 04-trien-khai-thuc-nghiem.md | Hình 4.13 | Panel trạng thái CVE–technology và lịch sử thay đổi cục bộ |
| 04-trien-khai-thuc-nghiem.md | Hình 4.16 | Bot Telegram trả lời /ioc và /dexuat chan với dữ liệu fixture, có nút Duyệt/Từ chối |
| 04-trien-khai-thuc-nghiem.md | Hình 4.17 | Giao diện OpenCTI trên lab với danh sách Attack-Pattern sau khi nạp MITRE ATT&CK và số Vulnerability từ KEV |
| 04-trien-khai-thuc-nghiem.md | Hình 4.18 | Trang /lo-hong với ảnh chụp KEV/NVD thật, nhãn nguồn và các CVE khớp tài sản demo |
| 04-trien-khai-thuc-nghiem.md | Hình 4.19 | Sơ đồ sequence cục bộ: extractor/ingest CLI → SQLite → Uvicorn → gateway → browser → audit → STIX file, chỉ rõ JWT giả lập và bước cleanup. |
| 04-trien-khai-thuc-nghiem.md | Hình 4.20 | Kết quả một ma trận HTTP/browser có trạng thái PASS và trace lỗi/phục hồi, ẩn bí mật, chỉ dùng fixture. |
| 04-trien-khai-thuc-nghiem.md | Hình 4.21 | Log pytest/Vitest của lần chạy ngày 19/12/2026 trên nhánh chính, phân biệt passed/skipped |
| 04-trien-khai-thuc-nghiem.md | Hình 4.22 | Biểu đồ cột F1 theo cấu hình C1–C4, tách IOC và TTP |

Tổng cộng 47 hình còn thiếu.
