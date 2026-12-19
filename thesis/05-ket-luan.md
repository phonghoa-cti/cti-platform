# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. Kết quả đạt được so với mục tiêu

Đề tài đặt mục tiêu xây dựng nguyên mẫu nền tảng tình báo mối đe dọa cho doanh nghiệp vừa và nhỏ, lấy OpenCTI bản Community làm lõi và bổ sung bốn thành phần: connector nguồn tin tiếng Việt, AI extractor có kiểm bằng chứng, trợ lý qua MCP/Telegram và portal nghiệp vụ. Bảng KL.1 đối chiếu kết quả tại ngày 19/12/2026 với các mục tiêu M1–M6 ở phần Mở đầu. Các ô còn đánh dấu chờ sẽ được điền từ số liệu thực nghiệm ở mục 4.11.

| Mục tiêu | Kết quả hiện có | Còn thiếu |
|---|---|---|
| M1 — Thu thập và chuẩn hóa | Thư viện chuẩn hóa, khử trùng lặp và chấm điểm IOC; connector MST và VSEC ở mức mã và fixture; OpenCTI trên lab đã nạp MITRE ATT&CK và CISA KEV; portal đọc ảnh chụp 5.783 CVE thật từ KEV và NVD | ≥5 feed IOC chạy theo lịch và gộp liên nguồn [CHỜ B38]; nguồn Việt Nam chạy live |
| M2 — Làm giàu, chấm điểm, xuất | Điểm ưu tiên có giải thích và allowlist; xuất bundle STIX từ bản nháp đã duyệt | Làm giàu IOC [CHỜ B37]; xuất TAXII, blocklist, Suricata/Sigma [CHỜ B36]; hiệu quả allowlist [CHỜ B39] |
| M3 — Đánh giá trích xuất | Pipeline C1–C4, kiểm bằng chứng, evaluator P/R/F1 chạy trên dữ liệu smoke tổng hợp | P/R/F1, tỷ lệ IOC bịa và chống prompt injection trên corpus thật [CHỜ B39] |
| M4 — Hỗ trợ nghiệp vụ SME | Năm màn portal: tổng quan, tra cứu IOC, tài sản có xuất CSV, lỗ hổng, hàng đợi duyệt | Dashboard đầy đủ; kết nối OpenCTI thật; khảo sát khả dụng [CHỜ B39] |
| M5 — Trợ lý có kiểm soát | Máy chủ MCP tám công cụ chỉ đọc, chỉ trả TLP:CLEAR/GREEN; bot Telegram với đề xuất chờ người duyệt; chạy trên fixture | Chạy với OpenCTI và Telegram thật; bộ test yêu cầu nhạy cảm [CHỜ NHÓM] |
| M6 — Đánh giá hệ thống | 1.671 test Python và 442 test giao diện đạt trên nhánh chính; smoke OpenCTI 8/8 trên lab | Tải 100.000 IOC, p95, RAM và ổn định 7 ngày [CHỜ B39] |

*Bảng KL.1 — Đối chiếu kết quả với mục tiêu tại ngày 19/12/2026.*

## 2. Trả lời các câu hỏi nghiên cứu

- RQ1 (tích hợp nguồn): Nguyên mẫu cho thấy OpenCTI CE chạy được trên lab với tri thức tham chiếu thật, và các nguồn tiếng Việt có thể được chuyển thành bundle STIX giữ nguồn gốc. Câu trả lời đầy đủ cần feed IOC chạy thật và đường nhập vào OpenCTI [CHỜ B38].
- RQ2 (chất lượng trích xuất): Chưa có kết luận. Kết quả so sánh C1–C4 trên corpus có nhãn được trình bày ở mục 4.11.2 [CHỜ B39].
- RQ3 (an toàn): Các lớp kiểm soát đã hiện thực gồm kiểm bằng chứng theo vị trí trong văn bản, bọc dữ liệu không tin cậy, chặn dữ liệu TLP hạn chế với provider không cục bộ, MCP chỉ đọc và duyệt bởi người khác người tạo. Hiệu quả định lượng trước kịch bản prompt injection được đo ở mục 4.11.4 [CHỜ B39].
- RQ4 (đáp ứng nhu cầu SME): Các luồng tra cứu, đối chiếu tài sản với CVE/KEV và duyệt bản nháp đã chạy trên dữ liệu giả lập và ảnh chụp CVE thật. Mức đáp ứng trong giới hạn tài nguyên lab và đánh giá người dùng được bổ sung ở mục 4.11.5 và 4.11.8 [CHỜ B39].

## 3. Đóng góp

- Quy trình thu nhận tin tiếng Việt có provenance, chuyển thành bundle STIX có nhãn TLP, kèm bộ kiểm thử dựa trên fixture.
- Pipeline trích xuất lai regex, LLM và RAG với kiểm bằng chứng bắt buộc và bốn cấu hình có thể so sánh đối chứng trên cùng corpus.
- Lớp nghiệp vụ cho SME gồm portal tiếng Việt, hàng đợi duyệt có audit và trợ lý chỉ đọc, đặt mọi hành động ra bên ngoài sau bước duyệt của con người.
- Các dịch vụ mở rộng viết mới ngoài lõi OpenCTI CE (playbook, tóm tắt AI, báo cáo có duyệt, nhật ký chuỗi băm và PIR) thay cho một phần tính năng bản Enterprise.
- Bộ dữ liệu đánh giá và phương pháp đo tái lập được [CHỜ B39], [CHỜ B40].

## 4. Hạn chế

- Phần lớn kiểm thử nghiệp vụ dùng dữ liệu giả lập hoặc tổng hợp; dữ liệu thật hiện chỉ gồm MITRE ATT&CK, CISA KEV và NVD.
- Chưa có LLM thật trong pipeline; các cấu hình C2–C4 mới chạy với provider giả lập.
- OpenCTI chạy trên lab nhưng portal, máy chủ MCP và playbook chưa đọc dữ liệu từ OpenCTI; mức RAM trên máy i3/16 GB chưa được đo dài hạn.
- Bot Telegram là chương trình riêng của nhóm, chưa tích hợp Hermes Agent và chưa có LLM hay lịch gửi bản tin.
- Đối chiếu CVE với tài sản chỉ dựa trên tên nhà cung cấp và sản phẩm, không xét phiên bản; EPSS chưa được thu thập.
- Đặc tả F18–F22 và ADR 0018 vẫn ở trạng thái chờ duyệt; các lát cắt tương ứng chưa có giao diện.

## 5. Hướng phát triển

- Hoàn thiện feed IOC theo lịch, gộp liên nguồn và làm giàu IOC; nhập dữ liệu vào OpenCTI qua connector và kiểm nhập lặp.
- Kết nối portal, máy chủ MCP và playbook với OpenCTI qua tài khoản dịch vụ chỉ đọc; chạy bot trong nhóm Telegram kín.
- Chạy LLM thật, ưu tiên mô hình cục bộ cho dữ liệu TLP hạn chế; mở rộng corpus tiếng Việt có nhãn.
- Xuất TAXII 2.1 và blocklist cho thiết bị phòng thủ; bổ sung vòng phản hồi từ SIEM như Wazuh nếu phạm vi cho phép.
- Bổ sung EPSS, đối chiếu phiên bản sản phẩm và các phần còn lại của ma trận F18.
