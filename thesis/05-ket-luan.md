# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. Kết quả đạt được so với mục tiêu

Đề tài đặt mục tiêu xây dựng nguyên mẫu nền tảng tình báo mối đe dọa cho doanh nghiệp vừa và nhỏ, lấy OpenCTI bản Community làm lõi và bổ sung bốn thành phần: connector nguồn tin tiếng Việt, AI extractor có kiểm bằng chứng, trợ lý qua MCP/Telegram và portal nghiệp vụ. Bảng KL.1 đối chiếu kết quả tại ngày 23/12/2026 với các mục tiêu M1–M6 ở phần Mở đầu. Các ô còn đánh dấu chờ sẽ được điền từ số liệu thực nghiệm ở mục 4.11.

| Mục tiêu | Kết quả hiện có | Còn thiếu |
|---|---|---|
| M1 — Thu thập và chuẩn hóa | Thư viện chuẩn hóa, khử trùng lặp, chấm điểm và gộp IOC liên nguồn; bộ lập lịch với hai feed IOC Feodo Tracker và CERT-FR đã chạy live một lần (796 bản ghi gộp thành 790 Indicator); trên lab, luồng đầu-cuối có thêm IPsum và ThreatFox, OpenCTI có 8.497 Indicator; connector MST và VSEC ở mức mã và fixture; OpenCTI trên lab đã nạp MITRE ATT&CK và CISA KEV; portal đọc ảnh chụp 5.783 CVE thật từ KEV và NVD | Thêm một feed IOC nữa để đủ ≥5 feed IOC [CHỜ NHÓM]; nguồn Việt Nam chạy live |
| M2 — Làm giàu, chấm điểm, xuất | Năm provider làm giàu có cache, hạn mức và chặn TLP; điểm ưu tiên có giải thích và allowlist; xuất blocklist TXT/CSV, luật Suricata/Sigma và TAXII 2.1 chỉ đọc; xuất bundle STIX từ bản nháp đã duyệt; trên lab xuất được 6.750 IOC qua blocklist và TAXII ở ngưỡng 20 từ ảnh chụp OpenCTI thật | Làm giàu với khóa API thật và hiệu quả allowlist có nhãn [CHỜ NHÓM]; ngưỡng mặc định 60 cần thêm nguồn mới xác nhận |
| M3 — Đánh giá trích xuất | Pipeline C1–C4, kiểm bằng chứng, bộ máy đánh giá tái lập; corpus 44 báo cáo và AnnoCTR; C1 trên AnnoCTR test: TTP precision 0,769, recall 0,301; C1 trên corpus: 0/1.282 IOC không định vị được sau khi sửa regex; injection: bộ quét 9/10 sau vá | P/R/F1 IOC trên corpus có nhãn [CHỜ NHÓM]; C2–C4 và injection với LLM thật [CHỜ LLM] |
| M4 — Hỗ trợ nghiệp vụ SME | Bảy màn portal: tổng quan, bảng điều khiển, tra cứu IOC có làm giàu, tài sản có xuất CSV, lỗ hổng, hàng đợi duyệt, xuất dữ liệu | Kết nối OpenCTI thật; khảo sát khả dụng [CHỜ NHÓM] |
| M5 — Trợ lý có kiểm soát | Máy chủ MCP tám công cụ chỉ đọc, chỉ trả TLP:CLEAR/GREEN; bot Telegram với đề xuất chờ người duyệt; chạy trên fixture | Chạy với OpenCTI và Telegram thật; bộ test yêu cầu nhạy cảm [CHỜ NHÓM] |
| M6 — Đánh giá hệ thống | 2.151 test Python và 475 test giao diện đạt trên nhánh chính; smoke đầu-cuối 12/12 trên lab, OpenCTI nhập 5.086 Indicator trong 932 giây; C1 xử lý khoảng 111 báo cáo/giây; xuất F07 với 100.000 IOC giả lập khoảng 10 giây lần đầu | RAM trên lab, p95 tra cứu với 100.000 IOC và ổn định 7 ngày [CHỜ NHÓM] |

*Bảng KL.1 — Đối chiếu kết quả với mục tiêu tại ngày 23/12/2026.*

## 2. Trả lời các câu hỏi nghiên cứu

- RQ1 (tích hợp nguồn): Nguyên mẫu cho thấy OpenCTI CE chạy được trên lab với tri thức tham chiếu thật; feed IOC quốc tế được lấy theo lịch, chuẩn hóa và gộp thành Indicator STIX hợp lệ giữ nguồn gốc từng nguồn; các nguồn tiếng Việt có thể được chuyển thành bundle STIX giữ nguồn gốc. Lần chạy đầu-cuối trên lab cho thấy dữ liệu đi được từ feed qua OpenCTI tới blocklist và TAXII, và cơ chế suy giảm loại đúng IOC cũ khỏi bản xuất. Câu trả lời đầy đủ cần chạy theo lịch trong nhiều ngày và đủ số feed IOC [CHỜ NHÓM].
- RQ2 (chất lượng trích xuất): Mới có kết luận một phần. Phương pháp chỉ dựa trên luật (C1) có precision TTP khá (0,769) nhưng recall thấp (0,301) trên tập test của AnnoCTR, và không nhận được kỹ thuật nào trong báo cáo tiếng Việt vì các bài này không ghi mã ATT&CK. Mức cải thiện của các cấu hình có LLM (C2–C4) được trình bày ở mục 4.11.2 [CHỜ LLM].
- RQ3 (an toàn): Các lớp kiểm soát đã hiện thực gồm kiểm bằng chứng theo vị trí trong văn bản, bọc dữ liệu không tin cậy, chặn dữ liệu TLP hạn chế với provider và dịch vụ làm giàu bên ngoài, MCP chỉ đọc và duyệt bởi người khác người tạo. Với model giả lập luôn làm theo lệnh chèn, cách ly đoạn bị gắn cờ giảm số mẫu bị điều khiển từ 10/10 (không phòng thủ) xuống 1/10 sau khi vá; số đo với LLM thật ở mục 4.11.4 [CHỜ LLM].
- RQ4 (đáp ứng nhu cầu SME): Các luồng tra cứu và làm giàu IOC, bảng điều khiển, đối chiếu tài sản với CVE/KEV, duyệt bản nháp và xuất dữ liệu cho thiết bị phòng thủ đã chạy trên dữ liệu giả lập và ảnh chụp CVE thật. Mức đáp ứng trong giới hạn tài nguyên lab và đánh giá người dùng được bổ sung ở mục 4.11.5 và 4.11.8 [CHỜ NHÓM].

## 3. Đóng góp

- Quy trình thu nhận tin tiếng Việt có provenance, chuyển thành bundle STIX có nhãn TLP, kèm bộ kiểm thử dựa trên fixture.
- Pipeline trích xuất lai regex, LLM và RAG với kiểm bằng chứng bắt buộc và bốn cấu hình có thể so sánh đối chứng trên cùng corpus.
- Lớp nghiệp vụ cho SME gồm portal tiếng Việt, hàng đợi duyệt có audit và trợ lý chỉ đọc, đặt mọi hành động ra bên ngoài sau bước duyệt của con người.
- Các dịch vụ mở rộng viết mới ngoài lõi OpenCTI CE (playbook, tóm tắt AI, báo cáo có duyệt, nhật ký chuỗi băm và PIR) thay cho một phần tính năng bản Enterprise.
- Bộ dữ liệu đánh giá gồm 44 báo cáo thật song ngữ có công cụ gán nhãn và đo đồng thuận, cùng bộ máy đánh giá ghi đủ nhật ký để chạy lại ra cùng số; nhãn gold của corpus do nhóm hoàn thành.

## 4. Hạn chế

- Phần lớn kiểm thử nghiệp vụ dùng dữ liệu giả lập hoặc tổng hợp; dữ liệu thật hiện gồm MITRE ATT&CK, CISA KEV, NVD, vài lượt chạy bốn feed IOC và corpus 44 báo cáo. Hai feed IOC Feodo Tracker và CERT-FR chứa dữ liệu cũ, điểm sau suy giảm dưới ngưỡng xuất; IOC mới của IPsum và ThreatFox chỉ đạt khoảng 30 điểm vì mỗi IOC thường chỉ có một nguồn, nên blocklist chỉ có dữ liệu ở ngưỡng thấp hơn mặc định.
- Chưa có LLM thật trong pipeline; các cấu hình C2–C4 mới chạy với provider giả lập. Corpus chưa có nhãn gold nên chưa có P/R/F1 IOC; số TTP hiện chỉ có trên tập tiếng Anh AnnoCTR.
- Mới có bốn feed IOC chạy được, chưa đạt tiêu chí năm feed IOC của đề cương; làm giàu IOC chưa chạy với khóa API thật.
- Trên lab, khối mã độc và heatmap của bảng điều khiển đã có dữ liệu thật từ ThreatFox, nhưng kỹ thuật ATT&CK được suy từ tri thức MITRE về mã độc trùng tên, không phải quan sát trên từng IOC. Khối nhóm tấn công vẫn trống, vì ThreatFox không ghi nhóm và quan hệ nhóm của CERT-FR thuộc IOC đã bị thu hồi.
- Hàm phạt báo nhầm của F04 có mã nhưng chưa được luồng nào gọi. Với vai IT, trạng thái error khi nguồn làm giàu lỗi vẫn cho phân biệt IOC thường với IOC bị chặn vì TLP.
- OpenCTI chạy trên lab nhưng portal, máy chủ MCP và playbook chưa đọc dữ liệu từ OpenCTI; mức RAM trên máy i3/16 GB chưa được đo dài hạn.
- Bot Telegram là chương trình riêng của nhóm, chưa tích hợp Hermes Agent và chưa có LLM hay lịch gửi bản tin.
- Đối chiếu CVE với tài sản chỉ dựa trên tên nhà cung cấp và sản phẩm, không xét phiên bản; EPSS chưa được thu thập.
- Đặc tả F18–F22 và ADR 0018 vẫn ở trạng thái chờ duyệt; các lát cắt tương ứng chưa có giao diện.

## 5. Hướng phát triển

Các hướng sau tiếp nối phần đã làm:

- Thêm feed IOC (URLhaus, OTX) và xin phép abuse.ch nếu muốn phát lại dữ liệu ThreatFox ra ngoài lab; nhập dữ liệu vào OpenCTI theo lịch và kiểm nhập lặp; chạy làm giàu với khóa API thật.
- Kết nối portal, máy chủ MCP và playbook với OpenCTI qua tài khoản dịch vụ chỉ đọc; chạy bot trong nhóm Telegram kín.
- Chạy LLM thật, ưu tiên mô hình cục bộ cho dữ liệu TLP hạn chế; mở rộng corpus tiếng Việt có nhãn.
- Bổ sung EPSS, đối chiếu phiên bản sản phẩm; bổ sung thu hồi IOC trên TAXII và kiểm luật Suricata/Sigma bằng công cụ thật.

Các chức năng sau đã được cắt khỏi phạm vi bản đồ án để ưu tiên phần đánh giá, và là hướng mở rộng khi có thêm thời gian:

- F12 — Đối chiếu IOC với log Wazuh hoặc Elastic trong lab để tạo sighting và cảnh báo, khép vòng phản hồi từ SIEM về TIP.
- F13 — Giám sát typosquatting và thương hiệu (tên miền giả mạo, nhật ký certificate transparency).
- F16 — Giám sát lộ lọt thông tin xác thực liên quan tên miền của doanh nghiệp trên nguồn công khai hợp pháp, không thử đăng nhập bằng thông tin phát hiện được.
- F17 — Phản ứng nhanh khi có lỗ hổng mới: từ advisory xác định tài sản bị ảnh hưởng và sinh luật phát hiện nháp để người duyệt kiểm trước khi dùng.
- Phần còn lại của F18 — Các tính năng bản Enterprise của OpenCTI chưa được thay thế bởi F19–F22, theo ma trận ưu tiên trong đặc tả F18 [E4].
