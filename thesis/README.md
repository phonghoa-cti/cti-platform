# Quyển báo cáo đồ án Phong Hỏa — hướng dẫn biên tập

## Thứ tự tệp

| Tệp | Nội dung |
|---|---|
| `00-mo-dau.md` | Mở đầu: bối cảnh, bài toán, câu hỏi nghiên cứu, mục tiêu, phạm vi, phương pháp, kết quả tới 23/12/2026, bố cục |
| `01-co-so-ly-thuyet.md` | Chương 1. Cơ sở lý thuyết |
| `02-khao-sat.md` | Chương 2. Khảo sát: TIP, nguồn dữ liệu, nghiên cứu liên quan, khoảng trống |
| `03-phan-tich-thiet-ke.md` | Chương 3. Phân tích và thiết kế hệ thống (kể cả F18–F22) |
| `04-trien-khai-thuc-nghiem.md` | Chương 4. Triển khai và thực nghiệm |
| `05-ket-luan.md` | Kết luận và hướng phát triển |
| `90-tai-lieu-tham-khao.md` | Tài liệu tham khảo bên ngoài, một danh sách IEEE đánh số liên tục |
| `91-phu-luc.md` | Phụ lục A–E: cài đặt, prompt, bộ dữ liệu, khai báo dùng AI, danh mục tài liệu nội bộ `[E1]`–`[E16]` |
| `hinh/` | Ảnh dùng trong quyển; nguồn sửa được của sơ đồ ở `hinh/nguon/`; ảnh chạy trên dữ liệu giả lập phải ghi rõ trong chú thích |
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
| `[CHỜ LLM]` | Chờ chạy C2–C4, IOC bịa và prompt injection với LLM cục bộ | Điền từ artifact đánh giá, không ước lượng |
| `[CHỜ NHÓM]` | Việc nhóm phải tự làm: gán nhãn corpus, đăng ký khóa API, chạy OpenCTI/Telegram thật, khảo sát SUS, kiểm quyền lưu văn bản | Nhóm |
| `[NHÓM ĐIỀN]` | Thông tin chỉ nhóm có (khai báo AI, thông tin cá nhân) | Nhóm |
| `[HÌNH: …]` | Chỗ đặt hình; mô tả nội dung cần vẽ hoặc chụp | Nhóm |

Ô bảng ghi `…` là số liệu chưa đo. Trước khi nộp, `grep -rn "\[CẦN KIỂM\|\[CHỜ\|\[NHÓM ĐIỀN\|\[HÌNH:" thesis/0*.md thesis/9*.md` phải ra 0 dòng (README và CAU_HOI_NHOM chứa marker làm ví dụ nên không tính).

## Hình đã có

| Tệp | Hình | Ảnh | Nguồn |
|---|---|---|---|
| 00-mo-dau.md | Hình 0.1 | `hinh/hinh-0-1-du-lieu-den-quyet-dinh.png` | `nguon/hinh-0-1-du-lieu-den-quyet-dinh.mmd` |
| 00-mo-dau.md | Hình 0.2 | `hinh/hinh-0-2-kien-truc-logic.png` | `nguon/hinh-0-2-kien-truc-logic.mmd` |
| 00-mo-dau.md | Hình 0.3 | `hinh/hinh-0-3-thiet-ke-thuc-nghiem.png` | `nguon/hinh-0-3-thiet-ke-thuc-nghiem.mmd` |
| 01-co-so-ly-thuyet.md | Hình 1.1 | `hinh/hinh-1-1-vong-doi-cti.png` | `nguon/hinh-1-1-vong-doi-cti.svg` |
| 01-co-so-ly-thuyet.md | Hình 1.2 | `hinh/hinh-1-2-vong-doi-ioc.png` | `nguon/hinh-1-2-vong-doi-ioc.mmd` |
| 01-co-so-ly-thuyet.md | Hình 1.3 | `hinh/hinh-1-3-pyramid-of-pain.png` | `nguon/hinh-1-3-pyramid-of-pain.svg` |
| 01-co-so-ly-thuyet.md | Hình 1.4 | `hinh/hinh-1-4-diamond-kill-chain.png` | `nguon/hinh-1-4-diamond-kill-chain.svg` |
| 01-co-so-ly-thuyet.md | Hình 1.5 | `hinh/hinh-1-5-cau-truc-attack.png` | `nguon/hinh-1-5-cau-truc-attack.mmd` |
| 01-co-so-ly-thuyet.md | Hình 1.6 | `hinh/hinh-1-6-knowledge-graph-stix.png` | `nguon/hinh-1-6-knowledge-graph-stix.mmd` |
| 01-co-so-ly-thuyet.md | Hình 1.7 | `hinh/hinh-1-7-stix-va-taxii.png` | `nguon/hinh-1-7-stix-va-taxii.mmd` |
| 01-co-so-ly-thuyet.md | Hình 1.8 | `hinh/hinh-1-8-cong-chia-se.png` | `nguon/hinh-1-8-cong-chia-se.mmd` |
| 01-co-so-ly-thuyet.md | Hình 1.9 | `hinh/hinh-1-9-rag-trong-extractor.png` | `nguon/hinh-1-9-rag-trong-extractor.mmd` |
| 01-co-so-ly-thuyet.md | Hình 1.10 | `hinh/hinh-1-10-ranh-gioi-tin-cay.png` | `nguon/hinh-1-10-ranh-gioi-tin-cay.mmd` |
| 01-co-so-ly-thuyet.md | Hình 1.11 | `hinh/hinh-1-11-telegram-mcp.png` | `nguon/hinh-1-11-telegram-mcp.mmd` |
| 02-khao-sat.md | Hình 2.1 | `hinh/hinh-2-1-kien-truc-opencti.png` | `nguon/hinh-2-1-kien-truc-opencti.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.1 | `hinh/hinh-3-1-use-case.png` | `nguon/hinh-3-1-use-case.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.2 | `hinh/hinh-3-2-trinh-tu-duyet.png` | `nguon/hinh-3-2-trinh-tu-duyet.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.3 | `hinh/hinh-3-3-kien-truc-tong-the.png` | `nguon/hinh-3-3-kien-truc-tong-the.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.4 | `hinh/hinh-3-4-trien-khai.png` | `nguon/hinh-3-4-trien-khai.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.5 | `hinh/hinh-3-5-connector-viet-nam.png` | `nguon/hinh-3-5-connector-viet-nam.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.6 | `hinh/hinh-3-6-x01.png` | `nguon/hinh-3-6-x01.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.7 | `hinh/hinh-3-7-dieu-huong-portal.png` | `nguon/hinh-3-7-dieu-huong-portal.svg` |
| 03-phan-tich-thiet-ke.md | Hình 3.8 | `hinh/hinh-3-8-doi-chieu-cve.png` | `nguon/hinh-3-8-doi-chieu-cve.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.9 | `hinh/hinh-3-9-trang-thai-duyet.png` | `nguon/hinh-3-9-trang-thai-duyet.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.10 | `hinh/hinh-3-10-trinh-tu-tro-ly.png` | `nguon/hinh-3-10-trinh-tu-tro-ly.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.11 | `hinh/hinh-3-11-erd-cuc-bo.png` | `nguon/hinh-3-11-erd-cuc-bo.mmd` |
| 03-phan-tich-thiet-ke.md | Hình 3.12 | `hinh/hinh-3-12-cac-lop-phong-ve.png` | `nguon/hinh-3-12-cac-lop-phong-ve.mmd` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.1 | `hinh/hinh-4-1-kien-truc-cuc-bo.png` | `nguon/hinh-4-1-kien-truc-cuc-bo.mmd` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.2 | `hinh/hinh-4-2-core-va-tra-cuu.png` | `nguon/ket-qua/hinh-4-2-core-va-tra-cuu.txt` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.3 | `hinh/hinh-4-3-connector-cli.png` | `nguon/ket-qua/hinh-4-3-connector-cli.txt` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.4 | `hinh/hinh-4-4-bundle-stix.png` | `nguon/ket-qua/hinh-4-4-bundle-stix.txt` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.5 | `hinh/hinh-4-5-pipeline-c1-c4.png` | `nguon/hinh-4-5-pipeline-c1-c4.mmd` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.6 | `hinh/hinh-4-6-ban-nhap-json.png` | `nguon/ket-qua/hinh-4-6-ban-nhap-json.txt` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.7 | `hinh/hinh-4-7-evaluator.png` | `nguon/ket-qua/hinh-4-7-evaluator.txt` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.8 | `hinh/duyet-ban-nhap.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.9 | `hinh/hinh-4-9-audit-va-bundle.png` | `nguon/ket-qua/hinh-4-9-audit-va-bundle.txt` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.10 | `hinh/tra-cuu-lam-giau-mau.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.10a | `hinh/tra-cuu-that-tim-thay.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.10b | `hinh/tra-cuu-that-khong-thay.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.10c | `hinh/tra-cuu-that-allowlist.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.10d | `hinh/tra-cuu-loi-nguon.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.11a | `hinh/tai-san-dai-ip.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.11b | `hinh/tai-san-cong-nghe.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.12 | `hinh/lo-hong-chi-tiet.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.13 | `hinh/lo-hong-trang-thai.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.14 | `hinh/bang-dieu-khien-mau.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.14a | `hinh/bang-dieu-khien-that.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.14b | `hinh/bang-dieu-khien-that-ma-doc.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.15 | `hinh/xuat-du-lieu.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.18 | `hinh/lo-hong-kev-nvd-that.png` | chụp màn hình |
| 04-trien-khai-thuc-nghiem.md | Hình 4.19 | `hinh/hinh-4-19-trinh-tu-harness.png` | `nguon/hinh-4-19-trinh-tu-harness.mmd` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.20 | `hinh/hinh-4-20-ma-tran-http.png` | `nguon/ket-qua/hinh-4-20-ma-tran-http.txt` |
| 04-trien-khai-thuc-nghiem.md | Hình 4.21 | `hinh/hinh-4-21-pytest-vitest.png` | `nguon/ket-qua/hinh-4-21-pytest-vitest.txt` |

Sơ đồ và ảnh kết quả chạy dựng lại từ `hinh/nguon/`; cách sửa và lệnh dựng ở [hinh/nguon/README.md](hinh/nguon/README.md).

Ảnh giao diện chụp lại ngày 23/12/2026. Hình 4.10a–c, 4.14a–b và 4.18 dùng dữ liệu thật, các ảnh giao diện còn lại dùng dữ liệu giả lập; chú thích trong quyển đã ghi rõ.

## Hình còn thiếu

| Tệp | Hình | Nội dung cần có | Vì sao chưa có |
|---|---|---|---|
| 04-trien-khai-thuc-nghiem.md | Hình 4.16 | Bot Telegram trả lời /ioc và /dexuat chan với dữ liệu fixture, có nút Duyệt/Từ chối | cần bot Telegram thật |
| 04-trien-khai-thuc-nghiem.md | Hình 4.17 | Giao diện OpenCTI trên lab với danh sách Attack-Pattern sau khi nạp MITRE ATT&CK và số Vulnerability từ KEV | cần đăng nhập OpenCTI trên lab |
| 04-trien-khai-thuc-nghiem.md | Hình 4.22 | Biểu đồ cột F1 theo cấu hình C1–C4, tách IOC và TTP | chờ kết quả LLM |

Tổng cộng 3 hình còn thiếu.
