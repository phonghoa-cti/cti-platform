# CHƯƠNG 2. KHẢO SÁT

Chương 1 đã trình bày các khái niệm và chuẩn làm nền cho đề tài. Chương này khảo sát ba nhóm nội dung theo khung đồ án [E2]: các nền tảng quản lý tình báo mối đe dọa (TIP), nguồn dữ liệu CTI có thể khai thác, và các nghiên cứu trích xuất CTI từ văn bản bằng NLP hoặc LLM. Phần cuối tổng hợp khoảng trống mà đề tài lựa chọn. Các so sánh trong chương là định tính, dựa trên tài liệu công bố; không phải kết quả benchmark do nhóm đo.

## 2.1. Threat Intelligence Platform (TIP) và OpenCTI

### 2.1.1. Chức năng của TIP

TIP là hệ thống tổ chức việc thu nhận, quản lý, phân tích và chia sẻ CTI. Một TIP có thể hỗ trợ các nguồn dữ liệu khác nhau, thống nhất biểu diễn, lưu quan hệ, tìm kiếm, làm giàu thông tin và cung cấp cơ chế phổ biến. Giá trị của TIP đối với một tổ chức không chỉ là tăng số IOC lưu trữ mà còn là giảm thao tác lặp và duy trì ngữ cảnh cần thiết trong quá trình sử dụng.

Feed cung cấp dữ liệu cập nhật; connector là thành phần tích hợp feed hoặc nguồn khác với nền tảng. Connector cần xử lý định dạng, quyền truy cập, thời gian cập nhật, lỗi nguồn, giới hạn truy vấn và sự lặp dữ liệu. Một feed ngừng cập nhật không đồng nghĩa dữ liệu trước đó tự động hết hạn; trạng thái nguồn và độ mới của từng bản ghi phải được biểu diễn riêng.

TIP có thể liên kết với SIEM để cung cấp CTI phục vụ phân tích sự kiện. Ngược lại, sự kiện đã kiểm chứng có thể bổ sung ghi nhận cho TIP. Trong Phong Hỏa, vòng phản hồi từ Wazuh (F12) đã được chuyển sang hướng phát triển. Không mô tả TIP như hệ thống SIEM, EDR hoặc SOAR tự động.

### 2.1.2. OpenCTI và MISP

OpenCTI là nền tảng quản lý CTI sử dụng mô hình dữ liệu dựa trên STIX và tổ chức tri thức qua thực thể, quan hệ. Nó cung cấp giao diện phân tích, API GraphQL và hệ sinh thái connector; các cơ chế nhập, xuất hoặc chia sẻ phụ thuộc cấu hình và phiên bản triển khai [4]. Các chức năng này phù hợp với việc biểu diễn báo cáo, IOC, kỹ thuật ATT&CK và những quan hệ có căn cứ.

MISP cũng là nền tảng mã nguồn mở hỗ trợ thu thập, tổ chức và chia sẻ thông tin mối đe dọa, với mô hình event, attribute và các cấu trúc ngữ cảnh [5]. Sự khác nhau về mô hình dữ liệu và thế mạnh tích hợp cần được xem xét theo nghiệp vụ. Không thể khẳng định một nền tảng luôn có độ chính xác, hiệu năng hoặc chi phí tốt hơn nền tảng kia khi chưa đo trong điều kiện tương đương.

| Tiêu chí | OpenCTI | MISP |
|---|---|---|
| Hướng tổ chức tri thức | Thực thể, quan hệ, mô hình dựa trên STIX | Sự kiện, thuộc tính, đối tượng và ngữ cảnh |
| Vai trò phù hợp trong đề tài | Lõi quản lý tri thức, tích hợp module riêng | Nguồn/feed có thể tích hợp theo quyền sử dụng |
| Yêu cầu nhóm cần đánh giá | API, connector, tài nguyên, tương thích nhập/xuất | Định dạng feed và mapping dữ liệu sang mô hình đích |

*Bảng 2.1 — So sánh định tính phục vụ lựa chọn kiến trúc, không phải kết quả benchmark [4], [5], [E3].*

ADR 0001 đã chốt OpenCTI làm lõi, không chạy thêm instance MISP trên cùng máy chủ [E3]. Việc tận dụng nền tảng giúp nhóm tập trung vào bốn thành phần bổ sung; đổi lại phải tuân thủ mô hình dữ liệu, cơ chế phân quyền và giới hạn tài nguyên của nền tảng được tích hợp.

### 2.1.3. Kiến trúc khái niệm và connector OpenCTI

Theo tài liệu triển khai OpenCTI [4], hệ thống gồm platform, worker và các dịch vụ phụ trợ như Elasticsearch/OpenSearch, Redis, RabbitMQ và kho đối tượng tương thích S3. API và giao diện phục vụ truy vấn/điều phối; worker và connector hỗ trợ các tác vụ xử lý và tích hợp. Việc phân tách giúp tổ chức trách nhiệm nhưng kéo theo yêu cầu vận hành nhiều dịch vụ.

OpenCTI phân loại connector theo các nhóm chức năng, chẳng hạn nhập từ nguồn bên ngoài, làm giàu dữ liệu, phân tích nội bộ, nhập/xuất tệp và tích hợp stream. Connector không chỉ sao chép dữ liệu: nó phải chuyển đổi phù hợp, cung cấp metadata và kiểm soát lỗi. Cần phân biệt connector gọi nguồn với thành phần nhận đầu ra LLM; nguồn có cấu trúc có thể được kiểm tra theo chính sách nguồn, còn bản nháp AI phải có quyết định duyệt.

![Hình 2.1 — Kiến trúc khái niệm OpenCTI và phần nối với Phong Hỏa](hinh/hinh-2-1-kien-truc-opencti.png)

*Hình 2.1 — Kiến trúc khái niệm OpenCTI và phần nối với Phong Hỏa. Khối xám viền đậm là phần tái sử dụng, khối trắng là phần nhóm phát triển. Nét liền là phần đã có trong mã, nét đứt là phần dự kiến hoặc chưa nghiệm thu.*

Tài liệu triển khai cho thấy OpenCTI và các phụ thuộc cần tài nguyên đáng kể. Với máy Ubuntu i3/16 GB, nhóm dự kiến giảm số worker/connector hoạt động và đo mức dùng RAM, disk và độ ổn định trước khi tăng tải. Theo tài liệu triển khai chính thức, mức khuyến nghị tối thiểu là OpenCTI Core 2 nhân/≥ 8 GB RAM, ElasticSearch/OpenSearch 2 nhân/≥ 8 GB RAM/SSD ≥ 16 GB, Redis 1 nhân/≥ 1 GB, RabbitMQ 1 nhân/≥ 512 MB, MinIO/S3 1 nhân/≥ 128 MB và mỗi worker 1 nhân/≥ 128 MB [4]. Tổng RAM tối thiểu đã vượt 16 GB, nên máy i3/16 GB thấp hơn mức khuyến nghị và cần giảm tải hoặc có phương án thay thế. Nhóm đã chốt OpenCTI 7.261124.0 với cấu hình Docker Compose một worker trong gói triển khai thử nghiệm [E5]; mức RAM thực tế trên lab được đo ở mục 4.11.5 [CHỜ NHÓM]. Không lấy mức tài nguyên ước tính trong khung đồ án tháng 10 làm kết quả đo.

Tới ngày 19/12/2026, OpenCTI 7.261124.0 đã chạy trên lab với connector MITRE ATT&CK và CISA KEV (mục 4.9). Portal và các mô-đun của nhóm vẫn chưa kết nối trực tiếp với OpenCTI; vì vậy kết quả kiểm thử API/SQLite giả lập không được dùng để xác nhận GraphQL, connector của nhóm hoặc TAXII hoạt động trong lab.

### 2.1.4. Phiên bản Community, Enterprise và TIP thương mại

Khi lập đặc tả F18, nhóm ghi nhận một số chức năng của OpenCTI chỉ có trong bản Enterprise Edition (EE) trả phí; chẳng hạn, theo tài liệu thay đổi của OpenCTI được trích trong đặc tả F18, từ phiên bản 7.260224.0 việc định nghĩa và sử dụng chiến lược đăng nhập một lần (SSO) thuộc bản EE, còn bản Community Edition (CE) chỉ đăng nhập cục bộ [E4]. ADR 0018 đề xuất nhóm chỉ dùng bản CE, không đọc hay dùng mã EE và tự viết các dịch vụ thay thế bên ngoài lõi [E3]. Ma trận F18 liệt kê 15 tính năng EE cùng phương án thay thế; các lát cắt đầu tiên đã hiện thực là F19–F22 (mục 3.13 và 4.8).

Ngoài nền tảng mã nguồn mở, thị trường có các TIP thương mại cung cấp dưới dạng dịch vụ hoặc phần mềm cấp phép. [CẦN KIỂM] Nhóm chưa khảo sát có nguồn các TIP thương mại; cần bổ sung ít nhất hai sản phẩm kèm tài liệu chính thức (mô hình cấp phép, hỗ trợ STIX/TAXII, chi phí công bố) trước khi so sánh với lựa chọn OpenCTI CE.

## 2.2. Nguồn dữ liệu CTI

### 2.2.1. Nguồn CTI và provenance

Các nguồn CTI có thể cung cấp dữ liệu cấu trúc (feed IOC, JSON, CSV, STIX), hoặc nội dung phi cấu trúc (bản tin, HTML, báo cáo PDF/TXT). Với nguồn cấu trúc, pipeline cần biết kiểu dữ liệu, quy tắc chuẩn hóa, thông tin nguồn và mốc thời gian. Với báo cáo phi cấu trúc, trước hết cần chuyển tài liệu thành văn bản có thể xử lý và giữ căn cứ trích xuất.

Danh sách ứng viên trong đề tài gồm URLhaus, ThreatFox, Feodo Tracker, AlienVault OTX, OpenPhish và MISP feed; các cảnh báo NCSC/VNCERT hoặc blog bảo mật Việt Nam là ứng viên cho nguồn báo cáo tiếng Việt. Danh mục IntelMQ là tài liệu tham khảo để khảo sát feed [25], không phải cam kết mọi feed miễn phí, còn hoạt động hoặc cho phép phân phối lại.

Khi hiện thực F01, nhóm chọn trước các feed không cần khóa và có điều khoản cho phép phân phối: Feodo Tracker của abuse.ch (CC0) [26] và feed MISP công khai của CERT-FR, gồm IOC gắn TLP:CLEAR được phân phối tự do [27]. ThreatFox cần khóa Auth-Key của abuse.ch và đã được bật sau khi nhóm có khóa; dữ liệu chỉ dùng trong lab vì điều khoản hạn chế sao chép (mục 4.3.4). URLhaus dùng cùng loại khóa nhưng đang tắt, chờ nhóm duyệt điều khoản truy cập tự động; OTX cần khóa API riêng; feed SSL Blacklist của abuse.ch bị loại vì đã ngừng cập nhật từ 03/01/2025. Vì IOC của hai feed đầu đã cũ, nhóm bổ sung IPsum, một danh sách IP miễn phí, không cần tài khoản, cập nhật hằng ngày, giấy phép The Unlicense (mục 4.3.4). ATT&CK là catalog TTP; NVD, CISA KEV và EPSS cung cấp tri thức lỗ hổng, không được tính thay feed IOC.

Provenance mô tả xuất xứ và quá trình hình thành dữ liệu: URL hoặc định danh nguồn, thời điểm lấy, hash snapshot nếu phù hợp, phương thức xử lý và bằng chứng. Dữ liệu thiếu provenance cần được cách ly hoặc đánh dấu, không tự nhập như bản ghi đã kiểm chứng. Một connector khi gặp dữ liệu mới có thể tạo sự kiện thu nhận; nếu gặp dữ liệu đã biết, cần ghi lần xuất hiện mới theo hợp đồng mà không nhân bản không cần thiết.

### 2.2.2. Nguồn đã khai thác trong nguyên mẫu

Bảng 2.2 phân loại các nguồn theo mức minh chứng tại ngày 23/12/2026. Chỉ các nguồn có dòng "lab" hoặc "lượt nạp" đã được khai thác với dữ liệu thật.

| Nguồn | Loại dữ liệu | Cách khai thác | Mức minh chứng |
|---|---|---|---|
| MITRE ATT&CK Enterprise | Catalog TTP dạng STIX | Connector MITRE của OpenCTI trên lab; snapshot v20.1 ghim cho extractor | Lab: 1.532 Attack-Pattern, 189 Intrusion-Set [E6] |
| CISA KEV | Lỗ hổng đã bị khai thác thực tế | Connector KEV của OpenCTI trên lab; CLI nạp ảnh chụp cho portal | Lab: 1.805 Vulnerability; lượt nạp 26/11/2026: 1.805 CVE [E6], [E7] |
| NVD API 2.0 | CVE, CVSS, cấu hình sản phẩm | CLI nạp theo cửa sổ ngày công bố cho portal | Lượt nạp 26/11/2026: 3.987 CVE trong cửa sổ 7 ngày [E7] |
| MST (mst.gov.vn) | Tin tiếng Việt, RSS | Connector của nhóm | Chỉ fixture, chưa chạy live |
| VSEC (vsec.com.vn) | Tin tiếng Việt, trang HTML | Connector của nhóm | Chỉ fixture, chưa chạy live |
| Feodo Tracker (abuse.ch) | IOC: IP máy chủ điều khiển botnet | Connector của nhóm, bộ lập lịch 30 phút | Chạy live 19/12/2026: 5 IP [E6] |
| CERT-FR, feed MISP công khai | IOC: IP, domain, URL, hash | Connector của nhóm, bộ lập lịch 6 giờ | Chạy live 19/12/2026: 791 IOC từ 10 sự kiện [E6] |
| IPsum (stamparm) | IOC: IP có mặt trên ít nhất 5 blacklist công khai, cập nhật hằng ngày | Connector của nhóm, bộ lập lịch 6 giờ | Chạy trên lab 19/12/2026: 4.290 IP; 23/12/2026: 3.935 IP [E6] |
| ThreatFox (abuse.ch) | IOC: IP, domain, URL, hash kèm tên mã độc | Connector của nhóm, bộ lập lịch 60 phút, cần Auth-Key | Chạy trên lab 23/12/2026: 1.919 dòng ở lượt gần nhất; chỉ dùng trong lab [E6] |
| OTX, URLhaus | IOC | Cần khóa API hoặc Auth-Key; URLhaus đã có connector | Chưa chạy; URLhaus chờ nhóm duyệt điều khoản, OTX chờ đăng ký tài khoản |

*Bảng 2.2 — Nguồn dữ liệu đã khai thác hoặc dự kiến, theo mức minh chứng.*

Với hai nguồn tiếng Việt, nhóm mới quan sát cấu trúc trang để thiết kế parser; quyền thu thập, lưu và chia sẻ nội dung phải được xác minh trước khi chạy live (mục 4.3).

## 2.3. Nghiên cứu trích xuất CTI bằng NLP và LLM

Bài toán trích xuất CTI từ báo cáo đã được nhiều nhóm nghiên cứu tiếp cận theo các hướng khác nhau. Nhóm chọn bốn công trình làm điểm xuất phát; thông tin xuất bản được đối chiếu với arXiv, ACM và kho khóa luận của University of Twente (truy cập 27/11/2026).

| Công trình | Bài toán | Dữ liệu (theo tóm tắt) | Thông tin xuất bản |
|---|---|---|---|
| AZERG — Lekssays, Sencar, Yu [10] | Trích thực thể và quan hệ STIX bằng LLM tinh chỉnh, bốn tác vụ | 141 báo cáo gán nhãn theo STIX | Preprint arXiv, được chấp nhận tại RAID 2025 |
| TTPXHunter — Rani, Saha, Maurya, Shukla [11] | Trích TTP (kỹ thuật ATT&CK) từ báo cáo hoàn chỉnh | 149 báo cáo; 39.296 câu tăng cường | Digital Threats: Research and Practice (ACM), 2024 |
| IntelEX/ThreatPilot — Xu và cộng sự [12] | Trích tình báo ở mức tấn công bằng LLM | 1.769 báo cáo thu thập; 16 báo cáo hiệu chỉnh thủ công | Preprint arXiv; bản v2 (21/12/2025) đổi tên thành ThreatPilot |
| M. Croquet Thorne [13] | Trích IOC từ báo cáo bằng LLM, so sánh với phương pháp dựa trên luật | [CẦN KIỂM] | Khóa luận cử nhân, University of Twente, 07/2025 |

*Bảng 2.3 — Các nghiên cứu liên quan được khảo sát.*

Các công trình trên gợi ý ba hướng: trích thực thể và quan hệ theo mô hình STIX, phân loại kỹ thuật ATT&CK, và so sánh phương pháp dựa trên luật với LLM. Mô tả dữ liệu và phương pháp ở Bảng 2.3 lấy từ tóm tắt; nhóm cần đọc toàn văn trước khi so sánh định lượng. Chương này không trích lại các giá trị F1 của các công trình khi chưa đối chiếu điều kiện thí nghiệm, vì khác biệt về tập dữ liệu, quy tắc gán nhãn và cách so khớp khiến các con số không so sánh trực tiếp được với kết quả của Phong Hỏa.

Khung đồ án gợi ý dùng thêm các tập có nhãn công khai như AnnoCTR, TRAM của MITRE hoặc bộ dữ liệu của AZERG để so sánh phần tiếng Anh [E2]. Nhóm chọn AnnoCTR [28], gồm 400 báo cáo CTI của các hãng bảo mật, trong đó 120 báo cáo được chuyên gia gán nhãn kỹ thuật và chiến thuật ATT&CK, phát hành theo giấy phép CC BY-SA 4.0. AnnoCTR chỉ dùng để chấm TTP vì không có nhãn IOC; cách chuyển nhãn sang định dạng của nhóm được trình bày ở mục 4.11.1. TRAM chưa được dùng vì quyền của văn bản báo cáo bên thứ ba trong bộ dữ liệu chưa rõ.

## 2.4. Khoảng trống và định vị đề tài

Đề tài xác định khoảng trống ở cấp độ ứng dụng: kết hợp tiếp nhận báo cáo tiếng Việt, trích xuất IOC/TTP có bằng chứng, quản lý bản nháp, chuẩn hóa theo STIX và đối chiếu thông tin với tài sản của một SME trong một quy trình thống nhất. Một hướng đánh giá thực nghiệm là so sánh các cấu hình trích xuất trên báo cáo Việt/Anh với cùng quy tắc gán nhãn và đo khả năng chống prompt injection.

| Nhu cầu của mô hình SME | Cách tiếp cận của Phong Hỏa | Trình bày tại |
|---|---|---|
| Tiếp nhận cảnh báo tiếng Việt có nguồn gốc rõ | Connector MST, VSEC; envelope giữ URL, thời điểm và TLP | Mục 3.6, 4.3 |
| Trích IOC/TTP có bằng chứng từ báo cáo Việt/Anh | Extractor lai regex, LLM và RAG; kiểm quote/span; hàng đợi duyệt | Mục 3.7, 4.4 |
| Đánh giá đối chứng các cấu hình trích xuất | So sánh C1–C4 trên cùng corpus: P/R/F1, IOC bịa, prompt injection | Mục 4.11 |
| Gắn CTI với tài sản của doanh nghiệp | Hồ sơ tài sản, đối chiếu CVE/KEV, điểm ưu tiên có yếu tố tài sản | Mục 3.8, 4.6 |
| Giới hạn quyền của AI và kiểm soát chia sẻ | TLP và RBAC ở backend, MCP chỉ đọc, người duyệt trước mọi hành động ra ngoài | Mục 3.9, 3.11, 4.7 |

*Bảng 2.4 — Khoảng trống được chọn và cách đề tài tiếp cận.*

Đây là khoảng trống mà nhóm chọn để tập trung nghiên cứu, không phải kết luận rằng chưa từng có nền tảng tương tự hoặc chưa có nghiên cứu CTI tiếng Việt. Khẳng định về tính mới của đề tài cần dựa trên tổng quan tài liệu có tiêu chí và chỉ được giới hạn trong phạm vi đóng góp cụ thể được kiểm chứng.

## 2.5. Tiểu kết chương

Khảo sát cho thấy OpenCTI và MISP là hai nền tảng mã nguồn mở phù hợp với bài toán quản lý CTI; đề tài chọn OpenCTI bản Community làm lõi và bổ sung các dịch vụ bên ngoài lõi. Nguồn dữ liệu được phân biệt giữa feed IOC, tri thức tham chiếu (ATT&CK, CVE, KEV, EPSS) và báo cáo phi cấu trúc; tới thời điểm hiện tại, nguyên mẫu mới khai thác thật các nguồn tri thức tham chiếu. Các nghiên cứu trích xuất CTI bằng LLM là cơ sở để thiết kế bốn cấu hình so sánh. Chương 3 chuyển các nhận định này thành yêu cầu và thiết kế hệ thống.
