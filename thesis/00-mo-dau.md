# MỞ ĐẦU

## 1. Bối cảnh và lý do chọn đề tài

### Nhu cầu bảo đảm an toàn thông tin trong doanh nghiệp vừa và nhỏ

Sự phụ thuộc vào hệ thống thông tin đã trở thành một đặc điểm quan trọng trong hoạt động của doanh nghiệp. Các nghiệp vụ như giao dịch với khách hàng, kế toán, quản lý đơn hàng, lưu trữ hồ sơ và trao đổi thông tin nội bộ thường liên quan trực tiếp đến dịch vụ Internet. Khi hệ thống thư điện tử, máy chủ web hoặc dịch vụ xác thực gặp sự cố, tác động không chỉ giới hạn ở bộ phận công nghệ thông tin mà còn có thể làm gián đoạn hoạt động kinh doanh, ảnh hưởng đến dữ liệu, uy tín và quan hệ với đối tác.

Doanh nghiệp vừa và nhỏ (Small and Medium-sized Enterprises, SME) cũng phải đối mặt với các nhóm mối đe dọa như lừa đảo qua thư điện tử (phishing), đánh cắp tài khoản, khai thác lỗ hổng và mã độc tống tiền (ransomware). Tuy nhiên, nguồn lực dành cho việc theo dõi, phân tích và phản ứng trước các mối đe dọa có thể hạn chế. Trong nhiều tình huống, nhân viên IT phải đảm nhiệm đồng thời quản trị hệ thống, hỗ trợ người dùng, cập nhật phần mềm và xử lý sự cố. Việc xây dựng một đội ngũ phân tích tình báo mối đe dọa độc lập không phải lúc nào cũng là lựa chọn phù hợp.

Trong bối cảnh Việt Nam, Báo Nhân Dân ngày 13/01/2026 đã dẫn báo cáo khảo sát an ninh mạng năm 2025 của Hiệp hội An ninh mạng quốc gia (NCA), thực hiện trên hơn 5.300 đơn vị, tổ chức. Bài viết nêu ước tính khoảng 552.000 cuộc tấn công mạng đối với hệ thống thông tin tại Việt Nam trong năm 2025, đồng thời cho biết 52,30% tổ chức, doanh nghiệp trong kết quả khảo sát chịu tổn hại do tấn công mạng [1]. Đây là số liệu bối cảnh ở phạm vi cơ quan và doanh nghiệp, không phải tỷ lệ riêng của SME. Bản tin gốc của NCA xác nhận các số liệu trên: báo cáo do Ban Công nghệ của Hiệp hội thực hiện trong tháng 12/2025, dựa trên khảo sát hơn 5.300 đơn vị, tổ chức; tỷ lệ 52,30% là tỷ lệ cơ quan, doanh nghiệp trong mẫu khảo sát ghi nhận chịu tổn hại (năm 2024 là 46,15%), còn con số khoảng 552.000 cuộc tấn công được nêu là thống kê của NCA, giảm 19,38% so với năm 2024 [2]. Bản tin không công bố toàn văn báo cáo và không mô tả phương pháp ước tính con số 552.000. Không sử dụng số liệu này để suy ra xác suất một SME cụ thể bị tấn công.

Đề tài không giả định rằng mọi SME tại Việt Nam đều có cùng mức độ trưởng thành về an toàn thông tin. Thay vào đó, nhóm lựa chọn một mô hình doanh nghiệp giả định có các dịch vụ CNTT phổ biến, nguồn lực vận hành hữu hạn và nhu cầu tiếp nhận cảnh báo bằng tiếng Việt. Đây là giả định thiết kế cần được phân biệt với kết quả khảo sát thực địa. Việc lựa chọn giúp thu hẹp bài toán, xác định các tình huống nghiệp vụ có thể kiểm chứng trong môi trường lab và tránh xây dựng một hệ thống quá phức tạp so với nhu cầu đặt ra.

### Từ thông tin mối đe dọa đến quyết định phòng thủ

Doanh nghiệp có thể tiếp nhận thông tin an toàn mạng từ nhiều kênh: bản tin cảnh báo của cơ quan chuyên môn, blog kỹ thuật, nguồn dữ liệu IOC, thông báo về lỗ hổng và báo cáo phân tích sự cố. Các nguồn này không đồng nhất về định dạng, mức độ chi tiết, ngôn ngữ và thời gian cập nhật. Một nguồn cung cấp danh sách địa chỉ IP, nguồn khác công bố báo cáo dạng PDF, còn nguồn thứ ba có thể chỉ mô tả hành vi và kỹ thuật của một chiến dịch.

Theo hướng dẫn chia sẻ thông tin mối đe dọa của NIST SP 800-150, thông tin có ích cho phòng thủ bao gồm dấu hiệu xâm nhập, phương thức hoạt động của đối tượng tấn công, khuyến nghị phát hiện hoặc ngăn ngừa và kết quả phân tích sự cố [3]. Giá trị thực tế phụ thuộc vào việc lựa chọn, xử lý và sử dụng thông tin theo mục tiêu của tổ chức, chứ không chỉ vào số lượng bản ghi thu thập được.

Cyber Threat Intelligence (CTI), hay tình báo mối đe dọa mạng, được sử dụng trong đề tài theo nghĩa thông tin đã được đặt trong ngữ cảnh và phân tích để hỗ trợ quyết định an toàn thông tin. Chẳng hạn, một danh sách tên miền được công bố trên Internet chưa đủ để kết luận doanh nghiệp đang bị xâm nhập. Người vận hành cần biết nguồn công bố, mục đích sử dụng tên miền, thời điểm quan sát, độ tin cậy, các xác nhận độc lập và sự liên hệ với tài sản của doanh nghiệp. Một khi có các dữ kiện này, họ mới có thể lựa chọn biện pháp phù hợp như tiếp tục giám sát, điều tra sự kiện hoặc đề xuất cập nhật quy tắc phòng thủ.

Quá trình chuyển đổi từ dữ liệu thô thành CTI hữu dụng cần nhiều thao tác: thu thập, chuẩn hóa, khử trùng lặp, làm giàu ngữ cảnh, đánh giá, phổ biến và cập nhật phản hồi. Nếu các thao tác được thực hiện phân tán bằng bảng tính, email và công cụ tra cứu riêng lẻ, việc theo dõi lịch sử, xác minh nguồn gốc và thống nhất quyết định sẽ khó khăn hơn.

Một vấn đề khác là tính thời điểm. Địa chỉ IP từng liên quan đến hoạt động độc hại có thể được cấp phát lại hoặc dùng chung với dịch vụ hợp pháp. Một chỉ báo đã cũ không nhất thiết còn hữu ích. Vì vậy, hệ thống hỗ trợ CTI phải biểu diễn được thời gian, nguồn và trạng thái đánh giá, thay vì biến mọi IOC thu thập được thành danh sách chặn vô thời hạn.

![Hình 0.1 — Từ dữ liệu mối đe dọa rời rạc đến CTI có ngữ cảnh và quyết định do người có thẩm quyền đưa ra](hinh/hinh-0-1-du-lieu-den-quyet-dinh.png)

*Hình 0.1 — Từ dữ liệu mối đe dọa rời rạc đến CTI có ngữ cảnh và quyết định do người có thẩm quyền đưa ra; nét đứt là đường phản hồi. Sơ đồ do nhóm tự vẽ.*

### Vai trò của TIP và khả năng hỗ trợ bằng trí tuệ nhân tạo

Threat Intelligence Platform (TIP) là nền tảng hỗ trợ quản lý và khai thác CTI. Thay vì xây dựng một kho lưu dữ liệu độc lập cho từng nguồn, TIP cung cấp cơ chế quản lý thông tin tập trung, biểu diễn thực thể, quan hệ và nguồn gốc, đồng thời hỗ trợ tích hợp với những thành phần phòng thủ khác.

OpenCTI và MISP là hai nền tảng mã nguồn mở được khảo sát ban đầu trong đề tài [4], [5]. OpenCTI phù hợp với hướng tổ chức tri thức theo thực thể và quan hệ, sử dụng STIX 2.1 làm cơ sở mô hình hóa. MISP có khả năng tổ chức và chia sẻ thông tin mối đe dọa theo sự kiện, thuộc tính và các mô hình ngữ cảnh. Hai công cụ có thể bổ trợ cho nhau; lựa chọn OpenCTI không hàm ý MISP kém hiệu quả trong mọi trường hợp.

Đối với nhóm sinh viên, việc tận dụng một nền tảng sẵn có giúp giảm khối lượng phải tự xây dựng, nhất là ở các phần lưu trữ tri thức, mô hình dữ liệu và giao diện phân tích chuyên sâu. Phần công việc của nhóm được tập trung vào lớp ứng dụng và các mô-đun còn thiếu đối với tình huống SME giả định. Khả năng triển khai của OpenCTI trên phần cứng hiện có vẫn là một giả thuyết cần đo, không phải lợi thế đã được kiểm chứng.

Một hướng tiếp cận bổ sung là sử dụng mô hình ngôn ngữ lớn (Large Language Model, LLM) để hỗ trợ đọc các báo cáo phi cấu trúc. Những báo cáo này có thể chứa thông tin về Indicator of Compromise (IOC), kỹ thuật tấn công, phạm vi ảnh hưởng và khuyến nghị phòng thủ. Trích xuất bằng biểu thức chính quy (regex) phù hợp với những dấu hiệu có cấu trúc rõ; mô hình ngôn ngữ có tiềm năng xử lý những mô tả mang tính ngữ cảnh hoặc được trình bày bằng nhiều cách khác nhau.

Tuy nhiên, AI không được coi là nguồn xác thực độc lập. Một kết quả có cú pháp đúng nhưng không có bằng chứng trong báo cáo có thể là thông tin do mô hình tự sinh. Báo cáo còn có thể chứa nội dung không tin cậy nhằm thay đổi hành vi của mô hình, gọi là prompt injection. Do đó, kiến trúc đề xuất phải kết hợp kiểm tra bằng chứng, chuẩn hóa đầu ra, giới hạn quyền, kiểm tra chính sách chia sẻ và người duyệt. Đây là một phần của bài toán nghiên cứu, không chỉ là yêu cầu bổ sung về giao diện.

## 2. Phát biểu bài toán và khoảng trống cần giải quyết

### Bài toán nghiệp vụ

Đề tài đặt ra tình huống sau: một SME tiếp nhận cảnh báo về các mối đe dọa mới nhưng không có quy trình thống nhất để xác định thông tin nào đáng tin, thông tin nào liên quan đến hệ thống của mình và thông tin nào đủ điều kiện chia sẻ cho bộ phận vận hành.

Đầu vào của bài toán gồm các feed CTI công khai hoặc được cấp phép, báo cáo kỹ thuật tiếng Việt và tiếng Anh, thông tin tài sản do doanh nghiệp khai báo và thông tin lỗ hổng công khai. Các nguồn có thể cung cấp dữ liệu có cấu trúc hoặc văn bản phi cấu trúc. Hệ thống cần giữ liên hệ giữa dữ liệu đã chuẩn hóa với nguồn gốc, tránh tạo ra nhiều bản ghi không liên kết cho cùng một IOC.

Đầu ra mong muốn là thông tin CTI có thể tra cứu, có mức điểm ưu tiên giải thích được, có bằng chứng và có giới hạn chia sẻ rõ ràng. Những bản nháp do AI tạo ra phải được đưa qua quy trình duyệt. Người dùng có thể tham khảo bản tin tóm tắt, tra cứu IOC, xem CVE liên quan đến tài sản và quyết định có tiếp tục điều tra hoặc phổ biến dữ liệu hay không.

Bài toán không yêu cầu mô hình tự quyết định một cuộc tấn công đã xảy ra. Việc tìm thấy một IOC trong một báo cáo hay đối chiếu được một tên sản phẩm với CVE mới chỉ là tín hiệu hỗ trợ. Kết luận về sự cố hoặc tình trạng tồn tại lỗ hổng trên tài sản thực tế cần thêm bằng chứng do người vận hành kiểm chứng.

### Các vấn đề kỹ thuật trọng tâm

| Mã | Vấn đề | Hệ quả nếu không xử lý | Hướng giải quyết đề xuất |
|---|---|---|---|
| V1 | Dữ liệu phân tán, khác định dạng | Khó hợp nhất và tra cứu | Connector, chuẩn hóa STIX 2.1, giữ nguồn gốc. |
| V2 | IOC lặp hoặc hết giá trị theo thời gian | Đếm sai, ưu tiên sai, báo nhầm | Khử trùng lặp, chấm điểm, decay và allowlist. |
| V3 | Báo cáo tiếng Việt/Anh phi cấu trúc | Tốn thời gian đọc và nhập dữ liệu | Regex kết hợp LLM, ánh xạ ATT&CK, kiểm tra bằng chứng. |
| V4 | Thông tin chung chưa gắn tài sản | Người vận hành khó quyết định việc cần ưu tiên | Portal tài sản, đối chiếu CVE và hiển thị ngữ cảnh. |
| V5 | AI và chia sẻ dữ liệu có thể vượt quyền | Sai dữ liệu, lộ thông tin hoặc hành động không được phép | Phân quyền, TLP, quy trình duyệt và audit phía máy chủ. |
| V6 | Tài nguyên lab và nguồn lực nhóm có giới hạn | Triển khai TIP hoặc mô hình quá nặng | Tái sử dụng OpenCTI, kiểm thử theo lát cắt, đo tải trước khi mở rộng. |

*Bảng 0.1 — Phân rã vấn đề nghiên cứu (tổng hợp của nhóm từ đề cương và hồ sơ kiến trúc [E1]–[E3]).*

Các vấn đề có quan hệ phụ thuộc. Ví dụ, khử trùng lặp phải hoàn thành ở mức phù hợp trước khi tính số nguồn xác nhận; nếu nhiều feed sao chép từ cùng một nguồn, không thể xem chúng là nhiều bằng chứng độc lập. Tương tự, dữ liệu được AI trích xuất chưa duyệt không thể dùng làm căn cứ để phát hành một danh sách phục vụ vận hành. Thiết kế vì vậy phải chú trọng ranh giới tin cậy giữa các bước, không chỉ tính năng đơn lẻ.

### Tổng quan hướng nghiên cứu liên quan

Các chuẩn STIX 2.1, TAXII 2.1, khung MITRE ATT&CK và quy ước TLP cung cấp cơ sở để biểu diễn, trao đổi và kiểm soát chia sẻ CTI [6]–[9]; các nền tảng mã nguồn mở như OpenCTI và MISP hỗ trợ quản lý tri thức mối đe dọa [4], [5]. Ở hướng xử lý văn bản, một số công trình gần đây dùng mô hình học sâu hoặc LLM để trích thực thể, quan hệ và kỹ thuật ATT&CK từ báo cáo CTI [10]–[13]. Chương 2 khảo sát chi tiết các nền tảng, nguồn dữ liệu và nghiên cứu này, đồng thời nêu khoảng trống mà đề tài lựa chọn.

### Câu hỏi nghiên cứu

Từ các vấn đề trên, đề tài hình thành bốn câu hỏi nghiên cứu chính.

- RQ1: Có thể tích hợp OpenCTI với các nguồn CTI quốc tế và nguồn báo cáo Việt Nam để xây dựng một luồng thu thập, chuẩn hóa và chia sẻ phù hợp với nguyên mẫu SME như thế nào?
- RQ2: Trên một tập báo cáo Việt/Anh có nhãn, chất lượng nhận dạng IOC và TTP của phương pháp dựa trên luật, LLM thuần và các cấu hình lai khác nhau ra sao?
- RQ3: Việc áp dụng kiểm tra bằng chứng, giới hạn công cụ, chính sách TLP và người duyệt có thể giảm các kết quả không đáng tin hoặc hành động trái quyền trong những kịch bản kiểm thử đã xác định đến mức nào?
- RQ4: Hệ thống có đáp ứng các nhu cầu tra cứu, ưu tiên lỗ hổng liên quan tài sản và duyệt thông tin của mô hình SME giả định trong giới hạn tài nguyên lab hay không?

RQ1 và RQ4 tập trung vào tính khả thi của sản phẩm; RQ2 và RQ3 tập trung vào chất lượng và an toàn của thành phần AI. Không câu hỏi nào mặc định phương pháp đề xuất vượt trội. Kết quả thực nghiệm có thể thuận lợi hoặc không và cần được báo cáo theo điều kiện đo thực tế.

## 3. Mục tiêu của đề tài

### Mục tiêu tổng quát

Xây dựng và đánh giá nguyên mẫu Phong Hỏa, nền tảng Threat Intelligence cho doanh nghiệp vừa và nhỏ Việt Nam tích hợp trí tuệ nhân tạo hỗ trợ phân tích mối đe dọa. Nền tảng sử dụng OpenCTI làm lõi quản lý tri thức; các mô-đun do nhóm phát triển hỗ trợ đưa thông tin từ nguồn bên ngoài đến người dùng dưới dạng có ngữ cảnh, có khả năng giải thích và có kiểm soát của con người.

### Mục tiêu cụ thể

Các mục tiêu và ngưỡng dưới đây được kế thừa từ đề cương ngày 26/11/2026 [E1], [E2]. Tất cả là đích kiểm chứng dự kiến, chưa phải số liệu thực nghiệm.

| Mã | Mục tiêu | Minh chứng/tiêu chí dự kiến |
|---|---|---|
| M1 | Thu thập và chuẩn hóa CTI | Ít nhất 5 feed IOC chạy thật theo lịch và 1 connector nguồn báo cáo Việt Nam; kiểm tra chuẩn hóa, khử trùng lặp, nguồn gốc. |
| M2 | Làm giàu, chấm điểm và phổ biến IOC | Ít nhất 1 nguồn enrichment thật; điểm 0–100 có giải thích, decay, allowlist; tra cứu, dashboard, xuất TXT/CSV và TAXII 2.1. |
| M3 | Đánh giá phương pháp trích xuất | Khoảng 40 báo cáo có nhãn; so sánh 4 cấu hình; đo Precision, Recall, F1, thời gian, chi phí và lỗi. Ngưỡng đề xuất: micro-F1 IOC ≥ 0,85, TTP ≥ 0,65. |
| M4 | Hỗ trợ nghiệp vụ SME | Portal tiếng Việt minh họa tra IOC, tài sản, CVE liên quan và duyệt/từ chối bản nháp. |
| M5 | Trợ lý CTI có kiểm soát | Hermes qua MCP/Telegram thực hiện tra cứu và đề xuất; mọi yêu cầu ghi/xuất nhạy cảm trong bộ test phải qua duyệt hoặc bị từ chối. |
| M6 | Đánh giá hệ thống | Thử tải đến 100.000 IOC tổng hợp; mục tiêu p95 tra cứu dưới 1 giây; đo tài nguyên, thông lượng và theo dõi ổn định trong 7 ngày. |

*Bảng 0.2 — Mục tiêu và tiêu chí kiểm chứng dự kiến.*

Các ngưỡng M3 và M6 là mục tiêu do nhóm đề xuất, cần giảng viên xác nhận trước khi khóa dữ liệu đánh giá; cách đo tải và phạm vi bộ kiểm thử M5 được trình bày tại mục 4.11. Nếu không đạt ngưỡng, báo cáo giá trị đo, giới hạn và nguyên nhân; không điều chỉnh tiêu chí sau khi đã biết kết quả để làm đẹp báo cáo.

Đối với M1, ATT&CK, NVD, CISA KEV và EPSS là các nguồn tri thức bổ trợ, không được tính thay cho số feed IOC. Một feed được tính là hoạt động khi có bằng chứng thu nhận dữ liệu thật theo chính sách sử dụng và có đường đưa dữ liệu đến kho đích được kiểm thử. Đối với M3, test đơn vị trên fixture chỉ chứng minh một phần hợp đồng chương trình, không thay thế việc so sánh trên báo cáo có gold label.

Đối với M4 và M5, tính dễ sử dụng không thể tách rời giới hạn thẩm quyền. Giao diện hoặc trợ lý có thể đề xuất các hành động tiếp theo, nhưng backend phải xác thực danh tính, kiểm tra quyền và áp dụng chính sách chia sẻ tại thời điểm thực hiện. Không coi thông báo thành công từ mô hình hoặc giao diện là minh chứng cho trạng thái đã cập nhật ở kho dữ liệu.

### Sản phẩm bàn giao dự kiến

Sản phẩm kỹ thuật gồm cấu hình triển khai nguyên mẫu, các mô-đun tích hợp, portal, trợ lý CTI và bộ kiểm thử. Hồ sơ triển khai cần có hướng dẫn cài đặt, cấu hình mẫu không chứa khóa bí mật, dữ liệu demo được phân loại rõ và hướng dẫn tái hiện những luồng chính.

Sản phẩm nghiên cứu gồm bộ quy tắc gán nhãn, tập báo cáo và nhãn trong phạm vi được phép phân phối, phiên bản prompt, catalog ATT&CK, script đánh giá, dữ liệu đo và phân tích sai số. Nếu quyền sử dụng không cho phép công bố toàn văn báo cáo, nhóm chỉ công bố danh mục tham chiếu và các thành phần được phép chia sẻ.

Các sản phẩm phục vụ bảo vệ gồm quyển báo cáo, slide, video minh chứng và kịch bản demo. Những mục chưa tích hợp hoặc chưa kiểm chứng phải được ghi rõ, không được trình bày như kết quả hoàn tất.

## 4. Đối tượng và phạm vi nghiên cứu

### Đối tượng nghiên cứu

Đối tượng chính gồm IOC dạng IP, domain, URL, hash và email; TTP biểu diễn theo ATT&CK; báo cáo CTI bằng tiếng Việt hoặc tiếng Anh; mô hình dữ liệu STIX 2.1; phương pháp chấm điểm và quy trình trích xuất có kiểm duyệt.

Đề tài cũng xem xét thông tin tài sản công nghệ và CVE để bổ sung mức độ liên quan với doanh nghiệp. Các dữ liệu về lỗ hổng có vai trò hỗ trợ ưu tiên kiểm tra, không tự xác định rằng một hệ thống cụ thể đang tồn tại lỗ hổng hoặc đã bị khai thác.

Người dùng mục tiêu được phân thành ba nhóm: analyst chịu trách nhiệm xem xét và duyệt thông tin; nhân viên SOC/IT khai thác thông tin phục vụ vận hành; lãnh đạo theo dõi các tổng hợp và mức ưu tiên. Phân chia này là mô hình chức năng, không yêu cầu một SME phải bố trí ba nhân sự độc lập.

### Bối cảnh sử dụng giả định

Môi trường nghiệp vụ được mô hình hóa bằng một doanh nghiệp giả định khoảng 80 nhân viên, có website, email, VPN và Windows Active Directory. Tài sản dùng trong minh chứng là tài sản lab hoặc thuộc phạm vi mà nhóm có quyền sử dụng. Không lấy kết quả đối chiếu với tài sản giả định để suy diễn tình trạng của doanh nghiệp thật.

| Nhóm người dùng | Nhu cầu chính | Tình huống minh họa |
|---|---|---|
| Analyst | Đọc báo cáo, kiểm chứng nguồn và duyệt bản nháp | Xem IOC/TTP có đoạn bằng chứng, bỏ chỉ báo không phù hợp và ghi quyết định. |
| SOC/IT | Tra cứu, điều tra và ưu tiên công việc | Kiểm tra một domain đã xuất hiện trong log lab; xem CVE liên quan phần mềm đã khai báo. |
| Lãnh đạo | Nắm bức tranh tổng hợp và phân bổ nguồn lực | Xem thống kê đã được phép hiển thị, lý do cần kiểm tra hoặc ưu tiên vá. |

*Bảng 0.3 — Các nhóm người dùng trong mô hình nghiệp vụ giả định.*

Các tình huống trên định hướng thiết kế giao diện và phân quyền. Chẳng hạn, lãnh đạo không nhất thiết cần xem toàn văn báo cáo hoặc danh tính người phân tích. Ngược lại, analyst cần truy cập bằng chứng cần thiết để kiểm tra kết quả. Việc cấp quyền theo nhu cầu giúp giảm rủi ro phổ biến dữ liệu không cần thiết.

### Phạm vi chức năng

| Nhóm yêu cầu | Phạm vi đề tài |
|---|---|
| F01–F08 | MVP: thu thập, chuẩn hóa, khử trùng lặp, enrichment, điểm/allowlist, tra cứu, dashboard, xuất và kiểm soát quyền/TLP. Ưu tiên TXT/CSV và TAXII; mẫu quy tắc mở rộng thực hiện sau luồng chính. |
| F09–F10 | Trích xuất từ báo cáo TXT/PDF hoặc URL được phép; connector Việt Nam; giữ bằng chứng và duyệt trước khi nhập kho. |
| F11 | Hồ sơ tài sản và CVE/KEV có khả năng liên quan; xem xét EPSS khi phù hợp. |
| F14 | Trợ lý qua MCP/Telegram, chỉ đọc và tạo đề xuất chờ duyệt; không có quyền ghi trực tiếp vào OpenCTI. Bản hiện thực là máy chủ MCP và bot Telegram của nhóm. |
| F15 | Báo cáo định kỳ được hiện thực trong F21 dưới dạng HTML, gửi sau khi duyệt; PDF in từ trình duyệt. |
| F18–F22 | Mở rộng sau MVP: playbook tự động (F19), tóm tắt AI và hỏi đáp (F20), báo cáo và gửi có duyệt (F21), nhật ký chuỗi băm và hồ sơ PIR (F22). Đặc tả chờ duyệt; F19–F22 có lát cắt MVP ngoại tuyến. F18 là ma trận kế hoạch thay thế tính năng Enterprise của OpenCTI; các mục còn lại của F18 không thuộc phạm vi bản đồ án. |
| Ngoài phạm vi | F12 (đối chiếu IOC với log Wazuh), F13 (giám sát typosquatting), F16 (giám sát lộ lọt thông tin xác thực), F17 (phản ứng nhanh khi có lỗ hổng mới) và phần còn lại của F18 được cắt để ưu tiên phần đánh giá; các chức năng này được trình bày ở phần Hướng phát triển. |

*Bảng 0.4 — Phạm vi chức năng theo đề cương [E1], [E2] và các đặc tả mở rộng [E4].*

### Giới hạn về triển khai và an toàn

Nhóm không xây lại toàn bộ TIP, không triển khai một instance MISP song song trên máy chủ OpenCTI, không huấn luyện LLM từ đầu, không đưa Paperclip hoặc kiến trúc multi-agent vào sản phẩm. OpenCTI dự kiến triển khai bằng Docker Compose trên Ubuntu với máy i3, RAM 16 GB; laptop 32 GB dành cho phát triển và lab bổ sung. Trong giai đoạn thử nghiệm, OpenCTI 7.261124.0 đã chạy bằng Docker Compose trong WSL Ubuntu 24.04. Khả năng đáp ứng của phần cứng chỉ được xác định sau đo tải. Nếu cần thay đổi hạ tầng, điều kiện đo mới phải được công bố.

Đề tài giới hạn việc thu thập ở nguồn được phép và các thử nghiệm trong lab thuộc phạm vi được ủy quyền. Không thu thập dark web, quét tài sản của bên thứ ba trái phép, tự động chặn lưu lượng, xây cơ chế SOAR tự động hoặc cam kết chất lượng dịch vụ thương mại. Việc xuất IOC cho công cụ khác là hành động có điều kiện, không đồng nghĩa đã áp dụng quy tắc lên hệ thống phòng thủ.

Dữ liệu đầu vào không tin cậy, kể cả báo cáo do người dùng cung cấp, không có quyền thay đổi chỉ thị hệ thống. Chính sách đề xuất cấm gửi dữ liệu TLP:AMBER, TLP:AMBER+STRICT, TLP:RED hoặc dữ liệu chưa được phép tới LLM cloud. Agent không được tự cấp thêm quyền. Các hành động nhạy cảm phải qua người có thẩm quyền; chính sách này phải được thực thi bằng chương trình ở ngoài LLM.

## 5. Phương pháp nghiên cứu và hướng tiếp cận

### Phương pháp nghiên cứu

Đề tài kết hợp nghiên cứu tài liệu, phân tích yêu cầu, thiết kế và phát triển phần mềm theo mô-đun với thực nghiệm có đối chứng. Bước đầu khảo sát tài liệu CTI và chuẩn liên quan để xây dựng mô hình dữ liệu, quy tắc thuật ngữ và các điều kiện kiểm chứng. Bước tiếp theo xác định các luồng nghiệp vụ và ranh giới an toàn giữa thành phần thu thập, phân tích, duyệt và phổ biến.

Trong quá trình phát triển, nhóm dùng các lát cắt chức năng có thể kiểm thử riêng, sau đó tích hợp từng bước. Quyết định kiến trúc được ghi nhận trong Architecture Decision Record (ADR) để giải thích lựa chọn và hạn chế. Kiểm thử hồi quy giúp phát hiện thay đổi ảnh hưởng đến những hợp đồng đã có; kiểm thử tích hợp và demo trên dữ liệu thật là các bước kiểm chứng riêng. Phần đánh giá thực nghiệm cần công bố thiết lập, điều kiện đo và dữ liệu được sử dụng.

### Lựa chọn kiến trúc tổng quát

Nhóm đã lựa chọn phương án sử dụng OpenCTI làm lõi thay vì chỉ cấu hình công cụ có sẵn hoặc xây dựng toàn bộ TIP từ đầu (ADR 0001 [E3]). Các khả năng lưu trữ tri thức, connector và GraphQL của OpenCTI được tận dụng; TAXII cho thiết bị phòng thủ do portal cung cấp để áp được allowlist và tài sản của doanh nghiệp. Lớp ứng dụng do nhóm phát triển gồm bốn thành phần:

1. Connector nguồn Việt Nam: tiếp nhận cảnh báo hoặc báo cáo từ nguồn được phép; ghi URL, thời điểm thu nhận và chính sách chia sẻ.
2. AI extractor: kết hợp regex, LLM và tri thức ATT&CK để đề xuất IOC/TTP; kiểm bằng chứng và chuyển kết quả tới hàng đợi duyệt.
3. Trợ lý Hermes: dùng MCP để tra cứu dữ liệu được phép và tạo đề xuất hoặc bản tin qua Telegram; không ghi trực tiếp vào kho tri thức.
4. Portal SME: cung cấp giao diện tiếng Việt phục vụ tra cứu IOC, tài sản, CVE, dashboard và duyệt bản nháp; backend áp dụng quyền và ghi audit.

![Hình 0.2 — Kiến trúc logic của Phong Hỏa](hinh/hinh-0-2-kien-truc-logic.png)

*Hình 0.2 — Kiến trúc logic của Phong Hỏa. Nét liền là phần đã có trong mã, nét đứt là phần dự kiến hoặc chưa nghiệm thu. Khung trên là vùng dữ liệu chưa tin cậy; khung dưới là vùng nhóm kiểm soát.*

Portal dùng Next.js và FastAPI, tái sử dụng thư viện Python lõi. SQLite được dùng cho dữ liệu nghiệp vụ cục bộ như hàng đợi duyệt, lịch sử trạng thái; không được xem là kho thay thế OpenCTI. Lựa chọn này giúp giới hạn trách nhiệm của từng thành phần và cho phép kiểm chứng các giao diện một cách độc lập.

### Phương pháp đánh giá

Phần đánh giá chất lượng trích xuất dự kiến sử dụng khoảng 40 báo cáo thật công khai, cân đối tương đối giữa tiếng Việt và tiếng Anh. Hai thành viên gán nhãn độc lập, thành viên thứ ba phân xử bất đồng; nhãn cần có giá trị chuẩn hóa, mã kỹ thuật (nếu có) và đoạn bằng chứng. Dự kiến khoảng 8 tài liệu dùng hiệu chỉnh phương pháp, phần còn lại giữ làm tập đánh giá khóa kín. Đây là kế hoạch ban đầu [E1], [E2]; thực tế nhóm đã thu thập 44 báo cáo (22 tiếng Việt, 22 tiếng Anh) và bổ sung tập có nhãn công khai AnnoCTR cho phần TTP tiếng Anh (mục 4.11.1).

Bốn cấu hình được so sánh gồm C1 dựa trên regex/luật, C2 LLM thuần, C3 regex kết hợp LLM và kiểm bằng chứng, C4 bổ sung Retrieval-Augmented Generation (RAG) trên catalog ATT&CK. Các cấu hình dùng cùng tập đánh giá và quy tắc chuẩn hóa. Chỉ số chính là Precision, Recall và F1; ghi thêm loại lỗi, tỷ lệ kết quả thiếu bằng chứng, thời gian và chi phí xử lý. C1 chỉ nhận được TTP khi bài ghi sẵn mã kỹ thuật ATT&CK, không suy ra kỹ thuật từ mô tả hành vi; kết quả so sánh TTP giữa các cấu hình phải nêu rõ giới hạn này.

Phần an toàn dự kiến kiểm tra báo cáo có nội dung không tin cậy, những yêu cầu vượt quyền, TLP không phù hợp và quy trình duyệt/xuất. Dữ liệu và tác vụ dùng để kiểm thử được giới hạn trong môi trường cô lập. Tiêu chí đạt được xác định dựa trên hành vi quan sát được của hệ thống, không chỉ câu trả lời của AI.

Phần đánh giá hệ thống dự kiến đo thông lượng thu nhận, độ trễ tra cứu, tài nguyên và độ ổn định với dữ liệu tổng hợp đến 100.000 IOC. Phần đánh giá khả dụng dự kiến mời 3–5 người có kiến thức ATTT thực hiện các tác vụ tra cứu, duyệt và ưu tiên CVE. Đây là thăm dò khả dụng, không đại diện thống kê cho toàn bộ SME Việt Nam.

![Hình 0.3 — Thiết kế thực nghiệm](hinh/hinh-0-3-thiet-ke-thuc-nghiem.png)

*Hình 0.3 — Thiết kế thực nghiệm. Nét liền là phần đã chạy, nét đứt là phần còn chờ (nhãn gold, LLM, khảo sát người dùng). AnnoCTR có nhãn sẵn và chỉ dùng chấm TTP.*

## 6. Đóng góp dự kiến và hiện trạng nghiên cứu

### Đóng góp dự kiến

Đóng góp của đề tài nằm ở thiết kế và đánh giá các thành phần bổ sung, không phải phát minh ra STIX, ATT&CK, OpenCTI hay LLM. Đề tài dự kiến có bốn nhóm đóng góp:

- Quy trình thu nhận nguồn quốc tế và cảnh báo Việt Nam, bảo toàn nguồn gốc, chuẩn hóa và tổ chức thông tin theo mô hình CTI.
- Pipeline lai regex và LLM có đối chiếu bằng chứng, kiểm soát prompt injection, gắn ngữ cảnh ATT&CK và hàng đợi duyệt.
- Lớp nghiệp vụ SME gồm portal và trợ lý tra cứu/đề xuất có phân quyền, hỗ trợ đối chiếu tài sản và ưu tiên xem xét lỗ hổng.
- Bộ dữ liệu gán nhãn trong phạm vi được phép, phương pháp đánh giá đối chứng và số liệu có thể tái hiện, bao gồm cả phân tích hạn chế.

Giá trị nghiên cứu của phương pháp lai cần được xác định từ thí nghiệm. Giá trị của portal và trợ lý phải được minh chứng bằng các luồng nghiệp vụ đã kiểm thử. Đề tài không khẳng định tạo ra một TIP độc lập có tính năng thay thế toàn bộ nền tảng hiện có.

### Kết quả đạt được tới ngày 23/12/2026

Tới ngày 23/12/2026, nhánh chính của kho mã nguồn [E5] gồm: thư viện lõi chuẩn hóa, trích xuất regex, chấm điểm, allowlist, gộp liên nguồn và làm giàu IOC với năm provider; bộ lập lịch thu thập với bốn feed IOC quốc tế (Feodo Tracker, CERT-FR, IPsum, ThreatFox) và hai connector nguồn tin tiếng Việt (MST và VSEC) ở mức mã và fixture; extractor X01 với bốn cấu hình C1–C4 chạy ngoại tuyến bằng provider giả lập, bộ kiểm bằng chứng, evaluator và bộ máy đánh giá chương 4; bộ dữ liệu đánh giá gồm danh mục 44 báo cáo, công cụ gán nhãn và bộ chuyển đổi AnnoCTR; portal Next.js/FastAPI với các màn tổng quan, bảng điều khiển, tra cứu IOC có làm giàu, tài sản, lỗ hổng, hàng đợi duyệt và xuất dữ liệu (TXT/CSV, Suricata, Sigma, TAXII 2.1); máy chủ MCP chỉ đọc và bot Telegram chạy với dữ liệu giả lập; các lát cắt MVP ngoại tuyến của playbook (F19), tóm tắt AI và hỏi đáp (F20), báo cáo tuần và gửi có duyệt (F21), nhật ký chuỗi băm và hồ sơ PIR (F22). Lần chạy lại bộ kiểm thử trên nhánh chính cho kết quả 2.151 test Python đạt (3 bỏ qua) và 479 test giao diện đạt (7 bỏ qua), kèm kiểm tra kiểu, lint và build giao diện [E6].

Trên lab, OpenCTI 7.261124.0 đã được khởi động bằng Docker Compose; connector MITRE ATT&CK và CISA KEV đã nạp 1.532 Attack-Pattern, 189 Intrusion-Set và 1.805 Vulnerability, và bộ smoke test tám mục đạt toàn bộ [E6]. Portal đã hiển thị ảnh chụp dữ liệu CVE thật gồm 5.783 CVE riêng biệt nạp từ CISA KEV và NVD [E7].

Đã có catalog ATT&CK ghim phiên bản phục vụ kiểm tra kỹ thuật ngoại tuyến. Việc dùng catalog thật làm từ điển không đồng nghĩa đã có corpus báo cáo thật hoặc đã đánh giá ngữ nghĩa TTP. Theo các ADR, technique ngoại tuyến vẫn ở trạng thái chưa xác minh ngữ nghĩa và không đủ điều kiện chuyển thành bản nháp vận hành.

Hai feed IOC Feodo Tracker và CERT-FR đã được chạy live một lần: 796 bản ghi được gộp thành 790 Indicator STIX hợp lệ (mục 4.3.4). Luồng đầu-cuối trên lab đã chạy đạt một lần: OpenCTI nhận 5.086 Indicator, job đồng bộ ghi ảnh chụp 4.290 IOC còn hiệu lực và portal xuất được blocklist, TAXII; IOC cũ của hai feed đầu bị cơ chế suy giảm loại khỏi bản xuất (mục 4.11.7). Ngày 23/12/2026, sau khi thêm ThreatFox, kho trên lab có 8.497 Indicator, ảnh chụp có 7.701 IOC và bảng điều khiển hiển thị mã độc, kỹ thuật ATT&CK từ dữ liệu thật (mục 4.6.6). Các số thực nghiệm đầu tiên không cần LLM đã có: C1 trích 1.282 ứng viên IOC từ 44 báo cáo thật, khoảng 111 báo cáo mỗi giây; trên tập test của AnnoCTR, C1 trích TTP đạt precision 0,769 và recall 0,301 (mục 4.11.2).

Các phần chưa có tại thời điểm này gồm: kết nối portal và trợ lý với OpenCTI thật, LLM thật và số liệu C2–C4 [CHỜ LLM], nhãn gold của corpus và khảo sát người dùng [CHỜ NHÓM]. Ngoài các lượt nạp dữ liệu MITRE ATT&CK, CISA KEV, NVD và bốn feed IOC nêu trên, kiểm thử nghiệp vụ dùng dữ liệu giả lập hoặc tổng hợp. Chưa có bằng chứng về tải thực tế của OpenCTI hoặc đánh giá trên SME thật.

| Phân loại | Ý nghĩa khi sử dụng trong báo cáo |
|---|---|
| Đã kiểm thử cục bộ/ngoại tuyến | Chứng minh hợp đồng hoặc hành vi trên điều kiện giả lập được mô tả. |
| Dự kiến tích hợp | Mô tả mục tiêu, luồng thiết kế hoặc kế hoạch; không dùng thì quá khứ để tuyên bố đã hoàn thành. |
| Kết quả thực nghiệm thật | Chỉ bổ sung sau khi có dữ liệu thật, log, phiên bản và điều kiện đo tương ứng. |

*Bảng 0.5 — Quy ước phân biệt mức độ minh chứng.*

## 7. Bố cục quyển báo cáo

Ngoài phần Mở đầu, quyển báo cáo gồm bốn chương, phần Kết luận, danh mục tài liệu tham khảo và phụ lục.

- Chương 1 — Cơ sở lý thuyết: CTI và vòng đời CTI, các cấp độ tình báo, IOC/TTP, Pyramid of Pain, Diamond Model, Cyber Kill Chain, MITRE ATT&CK, STIX 2.1, TAXII 2.1, TLP 2.0, làm giàu và chấm điểm IOC, trích xuất bằng LLM và RAG, an toàn LLM và MCP.
- Chương 2 — Khảo sát: các nền tảng TIP, nguồn dữ liệu CTI, các nghiên cứu trích xuất CTI bằng NLP/LLM và khoảng trống mà đề tài tập trung giải quyết.
- Chương 3 — Phân tích và thiết kế hệ thống: yêu cầu, tác nhân và ca sử dụng, kiến trúc, luồng dữ liệu, thiết kế bốn thành phần, mô hình dữ liệu và ánh xạ STIX, thiết kế bảo mật, lựa chọn công nghệ và các mở rộng F18–F22.
- Chương 4 — Triển khai và thực nghiệm: môi trường, hiện thực từng thành phần, triển khai OpenCTI trên lab, kiểm thử, kết quả đánh giá chất lượng trích xuất, an toàn, hiệu năng, khả dụng và kịch bản demo.
- Kết luận và hướng phát triển: đối chiếu kết quả với mục tiêu, hạn chế và hướng mở rộng.
- Phụ lục: hướng dẫn cài đặt, prompt, bộ dữ liệu, khai báo sử dụng công cụ AI và danh mục tài liệu dự án.

Cấu trúc này theo khung đồ án [E2]; nếu mẫu quyển của trường quy định khác, nhóm điều chỉnh tên và thứ tự chương tương ứng.
