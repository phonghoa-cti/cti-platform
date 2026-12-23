# CHƯƠNG 1. CƠ SỞ LÝ THUYẾT

Chương này trình bày các khái niệm, mô hình và chuẩn làm cơ sở cho việc xây dựng nền tảng Phong Hỏa. Phần đầu tập trung vào tình báo mối đe dọa mạng, dữ liệu kỹ thuật và biểu diễn hành vi. Phần tiếp theo trình bày các cơ chế chuẩn hóa, chia sẻ, quản lý dữ liệu và phân tích hỗ trợ quyết định. Phần cuối giải thích phương pháp trích xuất thông tin bằng AI, những rủi ro phát sinh và nguyên tắc tích hợp trợ lý qua MCP. Các nền tảng, nguồn dữ liệu và nghiên cứu cụ thể được khảo sát ở Chương 2.

Các ví dụ nghiệp vụ và dữ liệu minh họa trong chương là giả định, không đại diện cho một cuộc tấn công thực tế hoặc kết quả đo của hệ thống. Những đoạn liên hệ Phong Hỏa phân biệt giữa cơ sở lý thuyết, quyết định thiết kế và khả năng đã kiểm thử ngoại tuyến.

## 1.1. Tình báo mối đe dọa mạng (Cyber Threat Intelligence)

### 1.1.1. Khái niệm và vai trò

Cyber Threat Intelligence (CTI) là lĩnh vực thu thập, xử lý, phân tích và sử dụng thông tin về các mối đe dọa mạng nhằm hỗ trợ việc nhận diện, đánh giá và ra quyết định phòng thủ. NIST SP 800-150 trình bày các loại thông tin mối đe dọa có giá trị như IOC, TTP, khuyến nghị phát hiện hoặc ngăn ngừa và kết quả phân tích sự cố; đồng thời nhấn mạnh việc tổ chức hoạt động chia sẻ theo mục tiêu và quy tắc phù hợp [3].

Trong phạm vi đề tài, cần phân biệt dữ liệu, thông tin và intelligence. Dữ liệu có thể là một chuỗi ký tự biểu diễn địa chỉ IP, một sự kiện log hoặc một dòng văn bản. Khi dữ liệu được gắn ý nghĩa, ví dụ xác định một IP được nhắc tới trong báo cáo tại một thời điểm, dữ liệu trở thành thông tin có ngữ cảnh. Khi thông tin được đánh giá về độ tin cậy, đối chiếu với mục tiêu và tạo ra nhận định hỗ trợ quyết định cụ thể, thông tin có thể trở thành intelligence. Sự phân biệt này có ý nghĩa thiết kế hơn là một quy tắc phân loại cứng.

Ví dụ, giả sử báo cáo công khai đề cập địa chỉ 192.0.2.10 trong một tình huống minh họa. Nếu chỉ lưu địa chỉ, người dùng chưa biết mục đích, thời điểm hoặc mức độ liên quan. Nếu hệ thống lưu nguồn, đoạn văn bản, ngữ cảnh, các lần quan sát và kết quả đối chiếu với dữ liệu lab, analyst có thể quyết định tiếp tục kiểm tra. Địa chỉ trên thuộc dải dùng cho tài liệu; tình huống không phải kết luận về một IP độc hại.

CTI có thể hỗ trợ nhiều chức năng an toàn thông tin: xây dựng yêu cầu giám sát, ưu tiên phân tích sự kiện, bổ sung ngữ cảnh cho điều tra, chuẩn bị hành động phòng thủ và trao đổi thông tin với các tổ chức được phép. CTI không đồng nghĩa với công cụ phát hiện thời gian thực. Một kho CTI có thể không trực tiếp đọc log hoặc ngăn chặn lưu lượng. Security Information and Event Management (SIEM) tập trung thu nhận và phân tích sự kiện, trong khi TIP tập trung quản lý thông tin và tri thức mối đe dọa. Security Operations Center (SOC) là chức năng hoặc tổ chức vận hành giám sát và ứng phó, có thể sử dụng cả SIEM lẫn TIP [E2], [E8].

Một nguyên tắc quan trọng là phân biệt khả năng xảy ra mối đe dọa với bằng chứng về sự cố. Việc tìm thấy một IOC trong feed hoặc một CVE trong danh sách cảnh báo không chứng minh doanh nghiệp đã bị xâm nhập. Phản ứng thích hợp phụ thuộc vào ngữ cảnh, mức độ ảnh hưởng, nguồn và bằng chứng tại hệ thống của doanh nghiệp.

### 1.1.2. Thuộc tính của CTI có ích

Không có một điểm số đơn lẻ nào mô tả đầy đủ chất lượng CTI. Trong thiết kế Phong Hỏa, các thuộc tính sau được sử dụng để phân tích yêu cầu:

| Thuộc tính | Câu hỏi đánh giá | Hệ quả thiết kế |
|---|---|---|
| Tính liên quan | Thông tin có giúp giải đáp nhu cầu hiện tại của tổ chức không? | Đối chiếu tài sản và mục đích người dùng. |
| Tính kịp thời | Lần quan sát diễn ra khi nào, thông tin còn giá trị không? | Lưu mốc thời gian và áp dụng decay khi phù hợp. |
| Độ tin cậy | Nguồn và nhận định có cơ sở nào? | Giữ nguồn gốc, đánh giá và bằng chứng độc lập. |
| Tính chính xác | Giá trị, kiểu dữ liệu và ngữ cảnh có đúng không? | Chuẩn hóa, kiểm lỗi, kiểm bằng chứng, duyệt. |
| Tính khả dụng | Người nhận có thể dùng thông tin vào công việc nào? | Tra cứu, tóm tắt, liên kết và xuất theo định dạng phù hợp. |
| Khả năng kiểm chứng | Có thể truy lại lý do của nhận định và lịch sử thay đổi không? | Provenance, ghi phiên bản và audit. |
| Khả năng chia sẻ | Thông tin được phổ biến tới ai và theo điều kiện nào? | Kiểm soát TLP, quyền, phạm vi và kênh xuất. |

*Bảng 1.1 — Thuộc tính chất lượng CTI và ý nghĩa đối với thiết kế; tổng hợp của nhóm từ [3], [E1], [E2], [E8].*

Tính liên quan không phải lúc nào cũng cố định. Một báo cáo về lỗ hổng có thể ít hữu ích với doanh nghiệp không dùng sản phẩm bị ảnh hưởng nhưng trở thành ưu tiên cao khi doanh nghiệp triển khai sản phẩm đó. Tương tự, một IOC liên quan đến hạ tầng đã bị vô hiệu hóa có thể ít phù hợp với danh sách giám sát hiện tại nhưng vẫn hữu ích cho việc điều tra quá khứ.

Chất lượng còn phụ thuộc vào nguồn gốc. Một nhận định được sao chép qua nhiều bản tin không tự động có độ tin cậy cao hơn. Phải phân biệt nhà cung cấp feed, đơn vị công bố báo cáo ban đầu và tác nhân thực hiện phân tích. Phong Hỏa định hướng lưu nguồn và thời điểm cho từng bản ghi, cho phép người dùng hiểu lý do một IOC được ưu tiên hoặc không đủ điều kiện phổ biến.

### 1.1.3. Vòng đời CTI

Vòng đời CTI mô tả một quy trình lặp, trong đó kết quả phân tích và phản hồi giúp cải thiện bước định hướng. Tài liệu nội bộ của đề tài sử dụng mô hình sáu giai đoạn [E2], [E8], phù hợp với cách tổ chức bài toán theo nhu cầu và quy trình chia sẻ trong [3].

Giai đoạn định hướng (direction/planning) xác định người dùng, mục tiêu và câu hỏi cần giải đáp. Đối với SME giả định, câu hỏi có thể là liệu một cảnh báo mới có liên quan đến phần mềm đang sử dụng hay liệu một domain xuất hiện trong log có cần được phân tích thêm. Việc đặt câu hỏi trước giúp hệ thống không thu thập dữ liệu một cách dàn trải.

Giai đoạn thu thập (collection) tiếp nhận dữ liệu từ feed, báo cáo, nguồn lỗ hổng và thông tin tài sản. Nguồn được lựa chọn theo chất lượng, mức độ phù hợp, chính sách truy cập và quyền sử dụng. Dữ liệu đầu vào có thể có cấu trúc (JSON, CSV) hoặc phi cấu trúc (văn bản, PDF).

Giai đoạn xử lý (processing) biến dữ liệu về dạng có thể sử dụng cho phân tích. Các thao tác gồm nhận dạng kiểu, kiểm tra cú pháp, chuẩn hóa giá trị, khử trùng lặp, trích xuất trường và lưu liên kết đến nguồn. Không được loại bỏ các thông tin cần thiết để đánh giá ngữ nghĩa chỉ nhằm giảm kích thước dữ liệu.

Giai đoạn phân tích (analysis) đánh giá mức độ tin cậy và liên quan, liên kết thực thể, kiểm tra các giả thuyết và xác định khuyến nghị. AI extractor có thể đề xuất thực thể hoặc TTP; người có thẩm quyền xác định kết quả nào được dùng. Phân tích phải chỉ rõ giới hạn bằng chứng, tránh trình bày suy đoán như dữ kiện.

Giai đoạn phổ biến (dissemination) đưa thông tin đã được xử lý đến người hoặc hệ thống nhận phù hợp. Định dạng và mức độ chi tiết phụ thuộc vào vai trò và mục đích. Có thể cung cấp màn hình tra cứu, bản tin tổng hợp, bản xuất tệp hoặc collection TAXII trong phạm vi cho phép. Phải kiểm tra điều kiện chia sẻ trước khi phổ biến.

Giai đoạn phản hồi (feedback) thu nhận thông tin về mức độ hữu ích, lỗi và thay đổi trong nhu cầu. Người dùng có thể báo một IOC không phù hợp, yêu cầu cập nhật trạng thái CVE, hoặc chỉ ra kết quả trích xuất thiếu bằng chứng. Phản hồi có thể dẫn đến thay đổi chính sách hoặc yêu cầu thu thập ở chu kỳ tiếp theo.

![Hình 1.1 — Vòng đời CTI sáu giai đoạn và mô-đun Phong Hỏa tương ứng](hinh/hinh-1-1-vong-doi-cti.png)

*Hình 1.1 — Vòng đời CTI sáu giai đoạn và mô-đun Phong Hỏa tương ứng (đối chiếu Bảng 1.2). Sơ đồ do nhóm tự vẽ.*

| Giai đoạn | Thành phần tương ứng trong thiết kế Phong Hỏa |
|---|---|
| Định hướng | Hồ sơ SME, tài sản và nhu cầu tra cứu. |
| Thu thập | Feed connector và connector báo cáo Việt Nam. |
| Xử lý | Bộ chuẩn hóa IOC, nạp báo cáo, AI extractor, kiểm tra STIX. |
| Phân tích | Làm giàu, chấm điểm, bằng chứng, duyệt và đối chiếu tài sản. |
| Phổ biến | Portal, bản tin Hermes, TXT/CSV, TAXII. |
| Phản hồi | Lịch sử duyệt, ghi chú CVE, báo nhầm và rà soát chính sách. |

*Bảng 1.2 — Ánh xạ vòng đời CTI sang thiết kế dự kiến.*

Ánh xạ này không hàm ý mỗi giai đoạn chỉ có một service. Một connector có thể đảm nhiệm cả thu thập và xử lý sơ bộ, còn portal phục vụ định hướng, phân tích và phản hồi. Điểm quan trọng là mọi bước trong vòng đời đều có đầu vào, đầu ra và trách nhiệm rõ ràng.

### 1.1.4. Các cấp độ tình báo

Có nhiều cách phân chia cấp độ CTI. Đề tài sử dụng cách phân chia bốn cấp trong tài liệu nền [E2], [E8]: Strategic (chiến lược), Operational (tác nghiệp), Tactical (chiến thuật) và Technical (kỹ thuật). Các cấp không loại trừ nhau; cùng một thông tin có thể được tổng hợp để phục vụ nhiều cấp.

| Cấp độ | Nội dung chính | Người dùng tiêu biểu | Ví dụ đầu ra giả định |
|---|---|---|---|
| Chiến lược | Xu hướng, rủi ro, tác động đến tổ chức | Lãnh đạo, người phân bổ nguồn lực | Tổng hợp nhóm rủi ro cần ưu tiên trong kỳ. |
| Tác nghiệp | Bối cảnh chiến dịch, nhóm mục tiêu, thời gian, phương thức tổng quát | Analyst, SOC | Bản tin về chiến dịch liên quan lĩnh vực doanh nghiệp. |
| Chiến thuật | TTP và hành vi, năng lực phát hiện cần rà soát | Analyst, kỹ sư phòng thủ | Danh sách kỹ thuật ATT&CK có bằng chứng. |
| Kỹ thuật | IOC và dữ liệu quan sát được | SOC/IT, công cụ phòng thủ | Danh sách domain/hash đã duyệt, có nguồn và thời gian. |

*Bảng 1.3 — Bốn cấp độ CTI theo cách phân chia sử dụng trong đề tài [E2], [E8].*

CTI chiến lược hướng đến các quyết định ở cấp tổ chức. Người đọc quan tâm nhiều hơn đến xu hướng và tác động so với từng IOC. Việc tổng hợp cần tránh dùng số IOC thô để suy diễn mức độ rủi ro; lượng dữ liệu thu thập có thể tăng đơn giản do thêm feed.

CTI tác nghiệp mô tả mối đe dọa theo bối cảnh cụ thể hơn, chẳng hạn mục tiêu hoặc một chiến dịch được báo cáo. Nhận định về danh tính hoặc nguồn gốc của đối tượng cần bằng chứng và độ tin cậy; không nên tự suy diễn quy kết từ một IOC dùng chung.

CTI chiến thuật mô tả cách thức thực hiện hành vi ở mức TTP. Đây là cơ sở cho việc xem xét khả năng phát hiện, kiểm tra mức bao phủ dữ liệu và xây dựng kế hoạch phòng thủ. CTI kỹ thuật phục vụ các tác vụ tra cứu và đối chiếu IOC cụ thể. Nó có thể được xử lý tự động hơn nhưng thường nhạy cảm với sự thay đổi của hạ tầng.

Phong Hỏa ưu tiên cấp kỹ thuật và chiến thuật vì các cấp này phù hợp với dữ liệu đầu vào, phương pháp trích xuất và tiêu chí thực nghiệm. Ngữ cảnh tác nghiệp từ báo cáo và tổng hợp chiến lược cơ bản phục vụ giao diện, nhưng đề tài không đánh giá khả năng quy kết tác nhân hay dự báo chiến lược ở quy mô quốc gia.

## 1.2. IOC, TTP và các mô hình mô tả mối đe dọa

### 1.2.1. Indicator of Compromise (IOC)

IOC là dấu hiệu kỹ thuật có thể hỗ trợ nhận diện hoặc điều tra một hoạt động xâm nhập. Trong thực hành, thuật ngữ IOC thường được dùng cho giá trị cụ thể như địa chỉ IP, tên miền, URL hoặc hash có ngữ cảnh liên quan tới mối đe dọa. Không phải mọi observable đều là IOC. Observable có thể chỉ là một giá trị quan sát được mà chưa có căn cứ về tính độc hại.

| Loại dữ liệu | Ý nghĩa | Ví dụ vô hại | Điểm cần lưu ý |
|---|---|---|---|
| IP | Địa chỉ định danh ở tầng mạng | 192.0.2.10 | Kiểm IPv4/IPv6; địa chỉ dùng chung hoặc cấp phát lại. |
| Domain | Tên miền | example.invalid | Không suy rộng sang domain mẹ hoặc mọi subdomain. |
| URL | Địa chỉ tài nguyên, có thể có đường dẫn/tham số | https://example.invalid/a | Path và query có thể ảnh hưởng ý nghĩa. |
| File hash | Giá trị băm của nội dung tệp | SHA-256 biểu diễn bằng 64 ký tự hex | Hash không mô tả toàn bộ hành vi; phải biết thuật toán. |
| Email | Địa chỉ thư điện tử | analyst@example.invalid | Cần phân biệt địa chỉ gửi, nhận và dữ liệu cá nhân. |

*Bảng 1.4 — Các loại IOC thường gặp trong phạm vi đề tài; giá trị minh họa không phải danh sách độc hại.*

Một giá trị có thể xuất hiện ở nhiều báo cáo với các ngữ cảnh khác nhau. Ví dụ, IP xuất hiện trong phần tham khảo, danh sách máy chủ hợp pháp hoặc mô tả ví dụ không nhất thiết là IOC. Khi trích xuất tự động, hệ thống cần phân biệt sự tồn tại của chuỗi ký tự với nhận định về vai trò của nó.

Đối với hash, MD5, SHA-1 và SHA-256 thường có dạng biểu diễn hexadecimal dài tương ứng 32, 40 và 64 ký tự. Độ dài là dấu hiệu nhận dạng ban đầu, không bảo đảm chuỗi là hash hợp lệ của một tệp cụ thể. Hash giống nhau theo một thuật toán là cơ sở đối chiếu kỹ thuật, không tự chứng minh file nguy hiểm; các thuật toán cũ cũng có hạn chế về chống va chạm. SHA-256 có thể được dùng để ghi nhận tính toàn vẹn của snapshot báo cáo và artifact.

Defang là cách biểu diễn IOC nhằm giảm khả năng kích hoạt nhầm liên kết, ví dụ viết example[.]invalid thay cho example.invalid hoặc thay đổi phần scheme trong hiển thị URL. Refang là phục hồi giá trị tương ứng để xử lý trong chương trình. Hệ thống phải tách dạng hiển thị an toàn với giá trị chuẩn hóa nội bộ; không tự truy cập URL chỉ vì nó xuất hiện trong báo cáo.

### 1.2.2. Chuẩn hóa, trùng lặp và vòng đời IOC

Chuẩn hóa là chuyển đổi biểu diễn sang dạng nhất quán trong phạm vi ngữ nghĩa của mỗi kiểu. Domain có thể được chuẩn hóa về dạng chữ thường và quy tắc mã hóa tên quốc tế đã xác định; IP được parse bằng kiểu dữ liệu địa chỉ; hash hexadecimal được kiểm tra độ dài, ký tự và thuật toán. Đối với URL, phải thận trọng vì thay đổi đường dẫn, query hoặc mã hóa có thể làm thay đổi tài nguyên. Không áp dụng quy tắc chuyển chữ thường của domain cho toàn bộ URL.

Đề tài sử dụng khóa logic gồm loại và giá trị chuẩn hóa để phát hiện IOC lặp. Việc hợp nhất khóa không được làm mất các lần thu nhận, nguồn tham chiếu hoặc bằng chứng mâu thuẫn. Nếu cùng IOC xuất hiện ở nhiều nguồn, hệ thống cần ghi nhận xuất xứ và xem xét các nguồn có độc lập hay chỉ sao chép. Trạng thái đánh giá cần được cập nhật theo chính sách, thay vì luôn lấy điểm lớn nhất.

Một số trường thời gian cần được phân biệt: thời điểm quan sát đầu tiên, quan sát gần nhất, thời điểm nguồn công bố, thời điểm thu nhận và thời điểm cập nhật trong nền tảng. Một tài liệu mới có thể kể về chiến dịch đã diễn ra từ lâu. Dùng thời gian ingest thay cho last_seen mà không ghi rõ sẽ khiến thuật toán đánh giá độ mới sai lệch.

Vòng đời IOC có thể gồm các trạng thái nghiệp vụ: tiếp nhận, kiểm tra, phân tích hoặc chờ duyệt, đủ điều kiện phổ biến, hết hạn hoặc thu hồi. Các trạng thái này là thiết kế ứng dụng, không phải danh sách trạng thái bắt buộc của STIX. Việc hết hạn có thể loại IOC khỏi bản xuất hiện hành nhưng vẫn bảo toàn lịch sử phục vụ điều tra và audit.

![Hình 1.2 — Vòng đời IOC trong thiết kế của Phong Hỏa, có nhánh allowlist và giữ lịch sử](hinh/hinh-1-2-vong-doi-ioc.png)

*Hình 1.2 — Vòng đời IOC trong thiết kế của Phong Hỏa, có nhánh allowlist và giữ lịch sử. Các trạng thái là của ứng dụng, không phải của STIX.*

### 1.2.3. Tactics, Techniques and Procedures (TTP)

TTP mô tả hành vi của đối tượng tấn công theo ba mức. Tactic thể hiện mục tiêu chiến thuật hoặc lý do thực hiện hành vi; technique mô tả cách đạt mục tiêu ở mức khái quát; procedure là một cách thực hiện cụ thể được ghi nhận trong ngữ cảnh thực tế [8].

Ví dụ ở mức khái niệm, đối tượng có thể tìm cách giành quyền truy cập ban đầu (tactic) thông qua phishing (technique). Một báo cáo phân tích có thể mô tả đặc điểm của các thư điện tử đã quan sát trong một chiến dịch (procedure). Đối với người phòng thủ, thông tin về hành vi giúp xác định loại sự kiện cần theo dõi và những giả thuyết cần kiểm tra. Ví dụ này không mô tả cách tạo hoặc thực hiện một chiến dịch tấn công.

IOC và TTP bổ sung cho nhau. Một IOC có thể được so khớp nhanh với một giá trị cụ thể, còn TTP có thể giúp suy nghĩ về khả năng phát hiện hành vi ngay cả khi giá trị kỹ thuật đã thay đổi. Tuy nhiên, phát hiện hành vi đòi hỏi dữ liệu và quy tắc phân tích phù hợp; chỉ gắn một nhãn TTP không làm hệ thống có khả năng phát hiện kỹ thuật tương ứng.

Trong trích xuất báo cáo, nhận dạng TTP khó hơn nhận dạng nhiều loại IOC vì kỹ thuật có thể được mô tả bằng diễn đạt tự nhiên mà không có mã ATT&CK. Một đoạn văn có thể liên quan nhiều kỹ thuật hoặc không đủ chi tiết để ánh xạ sub-technique. Kết quả cần mã tham chiếu và đoạn bằng chứng; trường hợp mơ hồ phải để trạng thái chưa xác minh hoặc yêu cầu người đánh giá, thay vì tự chọn kỹ thuật chi tiết nhất.

### 1.2.4. Pyramid of Pain

Pyramid of Pain là mô hình khái niệm dùng để giải thích mức độ khó khăn tương đối mà đối tượng tấn công phải đối mặt khi một dạng dấu hiệu hoặc hành vi bị hệ thống phòng thủ phát hiện và xử lý hiệu quả [E2], [E8]. Các tầng thông dụng, theo thứ tự từ đáy lên đỉnh, gồm hash, IP, tên miền, dấu vết mạng/máy chủ, công cụ và TTP.

![Hình 1.3 — Pyramid of Pain, nhóm vẽ lại](hinh/hinh-1-3-pyramid-of-pain.png)

*Hình 1.3 — Pyramid of Pain, nhóm vẽ lại. Đây là mô hình khái niệm, không phải thang điểm định lượng.*

Các tầng đáy thường dễ thay đổi hơn. Chẳng hạn một nội dung tệp thay đổi có thể tạo hash khác; hạ tầng mạng cũng có thể thay đổi địa chỉ. Ở những tầng cao hơn, việc thay đổi công cụ hoặc quy trình hoạt động có thể đòi hỏi nhiều công sức hơn. Mô hình khuyến khích người phân tích không chỉ tập trung vào các giá trị dễ đối chiếu mà còn tìm hiểu ngữ cảnh và hành vi.

Điều này không có nghĩa mọi TTP luôn có giá trị hơn mọi IOC. Một IOC có độ tin cậy cao, được quan sát gần đây và liên quan trực tiếp đến tài sản doanh nghiệp có thể cần được xử lý ngay. Ngược lại, một nhãn TTP quá rộng hoặc suy diễn thiếu căn cứ có thể không giúp đưa ra hành động nào. Giá trị phụ thuộc vào mục tiêu phòng thủ, nguồn và dữ liệu hiện có.

Phong Hỏa vì vậy lựa chọn trích xuất cả IOC và TTP. IOC hỗ trợ tra cứu, khử trùng lặp, chấm điểm và chia sẻ; TTP hỗ trợ biểu diễn hành vi và bổ sung ngữ cảnh. Mô hình Pyramid of Pain không được dùng trực tiếp làm công thức điểm 0–100 của IOC.

Từ điển CTI và khung đồ án [E2], [E8] có nêu mô hình này. Tài liệu gốc là bài viết “The Pyramid of Pain” của David J. Bianco trên blog *Enterprise Detection & Response*, đăng ngày 01/03/2013 và cập nhật ngày 17/01/2014 với phiên bản hình sửa đổi [14]. Trang gốc không nêu giấy phép tái sử dụng hình, vì vậy nhóm tự vẽ lại có dẫn nguồn thay vì dùng hình gốc.

### 1.2.5. Diamond Model và Cyber Kill Chain

Diamond Model xem xét một sự kiện xâm nhập qua bốn thành phần liên quan: đối tượng thực hiện (adversary), năng lực (capability), hạ tầng (infrastructure) và nạn nhân (victim). Mô hình hữu ích khi đặt một IOC hoặc hành vi vào ngữ cảnh rộng hơn, chẳng hạn xác định hạ tầng được đề cập trong báo cáo liên quan đến năng lực và đối tượng bị ảnh hưởng như thế nào.

Cyber Kill Chain mô tả các giai đoạn khái niệm của một quá trình tấn công. Mô hình giúp người phòng thủ tổ chức suy nghĩ về khả năng quan sát và ngăn ngừa ở các giai đoạn khác nhau. Không nên suy ra rằng mọi sự cố luôn tuân theo một chuỗi tuyến tính cố định hoặc tất cả giai đoạn đều được quan sát. ATT&CK tiếp cận hành vi theo các mục tiêu chiến thuật và kỹ thuật, có thể bổ sung góc nhìn khác [E2], [8], [E8].

![Hình 1.4 — Diamond Model với bốn đỉnh](hinh/hinh-1-4-diamond-kill-chain.png)

*Hình 1.4 — Diamond Model với bốn đỉnh (trái); cách nhìn theo giai đoạn của Cyber Kill Chain và cách nhìn theo mục tiêu, hành vi của ATT&CK (phải). Nhóm vẽ lại ở mức khái niệm.*

Hai mô hình trên được dùng để giải thích cách tổ chức thông tin CTI, không phải đối tượng cần triển khai thuật toán riêng trong MVP. Tài liệu công bố gốc là báo cáo kỹ thuật của Caltagirone, Pendergast và Betz (2013) cho Diamond Model [15] và bài báo của Hutchins, Cloppert và Amin (Lockheed Martin, 2011) cho Cyber Kill Chain [16]; đoạn này không sử dụng số liệu hoặc hình của công trình gốc.

## 1.3. MITRE ATT&CK

### 1.3.1. Khái quát và cấu trúc tri thức

MITRE ATT&CK là cơ sở tri thức về hành vi của đối tượng tấn công được tổng hợp từ các quan sát thực tế. Cơ sở tri thức hỗ trợ sử dụng một hệ thống thuật ngữ chung giữa analyst, kỹ sư phát hiện và các nhóm đánh giá an toàn thông tin [8]. ATT&CK không phải là danh sách tất cả hành vi có thể tồn tại và cũng không tự xác định một hệ thống đã được bảo vệ đầy đủ.

ATT&CK có các miền tri thức phục vụ những môi trường khác nhau như Enterprise, Mobile và ICS. Đề tài tập trung vào Enterprise để phù hợp với phạm vi SME giả định, trong đó các hệ thống CNTT thông thường là đối tượng chính. Catalog cần có phiên bản cụ thể vì tên gọi, quan hệ hoặc trạng thái kỹ thuật có thể thay đổi giữa các lần phát hành.

Tactic được tổ chức dưới các mục tiêu chiến thuật; technique và sub-technique cung cấp mức độ mô tả chi tiết hơn. Ngoài ra, ATT&CK có tri thức về đối tượng, phần mềm, chiến dịch, ví dụ quy trình và thông tin liên quan đến phòng thủ. Các thành phần có thể liên kết với nhau, hỗ trợ phân tích theo ngữ cảnh thay vì chỉ liệt kê mã kỹ thuật.

| Thành phần | Vai trò | Cách khai thác dự kiến |
|---|---|---|
| Tactic | Mục tiêu chiến thuật của hành vi | Nhóm kỹ thuật theo mục tiêu phân tích. |
| Technique | Phương thức đạt mục tiêu | Gắn mã tham chiếu vào bản nháp TTP. |
| Sub-technique | Mô tả hành vi cụ thể hơn | Chỉ chọn khi bằng chứng đủ mức chi tiết. |
| Procedure example | Ví dụ cách thực hiện được ghi nhận | Tham khảo cách diễn đạt, không dùng làm bằng chứng thay báo cáo đang đọc. |
| Group/software/campaign | Ngữ cảnh đối tượng, phần mềm và hoạt động | Tham khảo quan hệ; tránh tự quy kết. |

*Bảng 1.5 — Các thành phần ATT&CK và hướng sử dụng trong đề tài [8].*

![Hình 1.5 — Cấu trúc ATT&CK ở mức khái niệm](hinh/hinh-1-5-cau-truc-attack.png)

*Hình 1.5 — Cấu trúc ATT&CK ở mức khái niệm: tactic, technique, sub-technique và quan hệ với group, software, campaign.*

### 1.3.2. Ánh xạ báo cáo sang ATT&CK

Một technique có mã định danh như T1566 (Phishing); sub-technique có mã mở rộng theo quy ước ATT&CK. Mã giúp trao đổi và đối chiếu dữ liệu nhất quán. Tên kỹ thuật và mã đều cần được tra cứu theo phiên bản catalog dùng trong thí nghiệm.

Khi đọc báo cáo, người phân tích trước hết xác định đoạn mô tả hành vi được quan sát; sau đó tìm các technique phù hợp, đối chiếu mô tả và xem xét mức chi tiết. Một từ khóa đơn lẻ không đủ để kết luận. Chẳng hạn, từ “phishing” có thể xuất hiện trong phần khuyến nghị hoặc mô tả chung, không nhất thiết là hành vi đã quan sát trong báo cáo. Nếu tài liệu chỉ nói chung về phishing, không tự suy ra sub-technique cụ thể.

Quy trình đề xuất phải bảo toàn ba loại thông tin riêng biệt: văn bản bằng chứng thuộc báo cáo, tri thức tham chiếu thuộc catalog, và nhận định ánh xạ của mô hình hoặc analyst. Nếu sử dụng đoạn mô tả từ catalog làm bằng chứng rằng báo cáo có hành vi đó, hệ thống đã nhầm nguồn tri thức nền với dữ kiện của vụ việc. RAG phải tôn trọng ranh giới này.

Một mã hợp lệ có thể không đúng ngữ nghĩa. Kiểm tra catalog chỉ chứng minh mã tồn tại, phiên bản và trạng thái đáp ứng quy tắc đã định. Kiểm tra đoạn văn bản xuất hiện trong báo cáo chỉ chứng minh bằng chứng có nguồn. Cần đánh giá riêng việc đoạn văn bản thực sự hỗ trợ technique được chọn. Đây là lý do Phong Hỏa không đánh đồng kiểm tra mã và kiểm tra ngữ nghĩa.

### 1.3.3. Phiên bản, provenance và giới hạn của catalog ngoại tuyến

Catalog ATT&CK có thể được sử dụng trực tuyến hoặc dưới dạng snapshot dữ liệu. Dùng snapshot ghim phiên bản giúp quá trình chạy lại ít phụ thuộc vào thay đổi của nguồn bên ngoài. Metadata cần lưu gồm miền tri thức, release, digest, xuất xứ và trạng thái đối tượng; các kỹ thuật đã bị thu hồi hoặc deprecated cần được xử lý rõ ràng.

Theo ADR 0004–0008 của đề tài [E3], nhóm đã xây dựng lát cắt catalog hạn chế ngoại tuyến, chấp nhận fixture tổng hợp và một snapshot Enterprise ATT&CK v20.1 đã được nhóm review. Loader chỉ xử lý phần STIX cần cho kiểm tra attack-pattern, phiên bản và quan hệ sub-technique. Đây không phải trình đọc toàn bộ STIX hoặc cơ chế cập nhật mọi release tự động.

Một bước audit kiểm tra hash của nguồn, quote và trạng thái mã theo catalog. Bước truy hồi lexical ngoại tuyến cung cấp thông tin ATT&CK trước generation, khác với exact-ID lookup sau generation. Các ADR xác định mọi technique ngoại tuyến vẫn mang trạng thái semantic unverified và không đủ điều kiện ghi draft vận hành. Không có kết quả F1 TTP thật từ các kiểm tra này.

Trong thí nghiệm tương lai, cần ghim catalog và ghi digest, dùng cùng phiên bản khi gán nhãn và chấm kết quả; nếu thay đổi phiên bản phải mô tả cách xử lý ánh xạ. Theo trang Version History của MITRE, phiên bản hiện hành là ATT&CK v20.1 (từ 13/10/2026); v19.2 có hiệu lực từ 28/04/2026 đến 12/10/2026 [8]. Điều khoản sử dụng của MITRE cấp giấy phép không độc quyền, miễn phí bản quyền để dùng ATT&CK cho nghiên cứu, phát triển và thương mại; bản sao được phép nếu giữ nguyên thông báo bản quyền của MITRE và giấy phép này [8]. Phiên bản ATT&CK dùng cho corpus đánh giá và quy tắc xử lý parent/sub-technique được chốt trước khi khóa tập đánh giá. Không mặc định snapshot đã review ngày 11/11 là phiên bản cuối cùng của toàn bộ thí nghiệm.

### 1.3.4. ATT&CK trong hoạt động phòng thủ

ATT&CK hỗ trợ mô tả khoảng trống quan sát hoặc khả năng phát hiện bằng cách liên hệ hành vi với dữ liệu và biện pháp phân tích phù hợp. Một bảng thống kê technique được nhắc đến trong báo cáo có thể giúp analyst lựa chọn nội dung nghiên cứu. Tuy nhiên, số lần một technique xuất hiện trong feed không phải tần suất thực tế của hành vi trong doanh nghiệp.

Một heatmap ATT&CK có thể biểu diễn độ bao phủ của tập dữ liệu, số báo cáo theo technique hoặc kết quả kiểm thử phát hiện nếu có. Mỗi cách biểu diễn phải ghi rõ ý nghĩa. Không gọi heatmap của các kỹ thuật đã nhập là độ bao phủ phòng thủ khi chưa có dữ liệu về sensor, log, quy tắc và kết quả kiểm thử tương ứng.

## 1.4. STIX 2.1 — Mô hình dữ liệu CTI

### 1.4.1. Mục đích và các nhóm đối tượng

Structured Threat Information Expression (STIX) là ngôn ngữ biểu diễn CTI có cấu trúc. Phiên bản 2.1 được OASIS công bố thành chuẩn năm 2021 [6]. STIX cung cấp mô hình đối tượng, thuộc tính và quan hệ, giúp các hệ thống trao đổi tri thức với ngữ nghĩa nhất quán hơn so với các danh sách văn bản đơn thuần.

STIX sử dụng biểu diễn JSON. Các nhóm đối tượng quan trọng đối với đề tài bao gồm STIX Domain Objects (SDO), STIX Cyber-observable Objects (SCO) và STIX Relationship Objects (SRO); bên cạnh đó có các đối tượng phục vụ việc đánh dấu và mở rộng. Các nhóm có trách nhiệm khác nhau, không nên dùng thay thế cho nhau chỉ vì chúng cùng xuất hiện trong một bundle.

| Nhóm | Một số kiểu đối tượng | Mục đích |
|---|---|---|
| SDO | Indicator, Malware, Threat Actor, Attack Pattern, Report, Vulnerability, Observed Data | Biểu diễn thực thể và nhận định ở cấp tri thức. |
| SCO | ipv4-addr, ipv6-addr, domain-name, url, file, email-addr | Biểu diễn đối tượng/dữ liệu có thể quan sát. |
| SRO | Relationship, Sighting | Biểu diễn quan hệ và ghi nhận việc nhìn thấy đối tượng theo mô hình STIX. |
| Đối tượng bổ trợ | Marking Definition, Extension Definition | Biểu diễn marking và cơ chế mở rộng theo chuẩn. |

*Bảng 1.6 — Các nhóm đối tượng STIX 2.1 liên quan đề tài [6]; bảng chỉ liệt kê ví dụ, không phải danh sách đầy đủ.*

Một Report có thể tập hợp tham chiếu tới nhiều đối tượng CTI liên quan. Một Attack Pattern có thể mô tả kỹ thuật, một Malware mô tả phần mềm độc hại, một Vulnerability mô tả lỗ hổng và tham chiếu mã CVE. Các quan hệ kết nối đối tượng, giúp người phân tích tìm đường liên hệ từ thông tin kỹ thuật đến ngữ cảnh.

![Hình 1.6 — Minh họa knowledge graph STIX với dữ liệu giả định](hinh/hinh-1-6-knowledge-graph-stix.png)

*Hình 1.6 — Minh họa knowledge graph STIX với dữ liệu giả định (example.invalid). Nét đậm là đối tượng quan hệ (SRO), nét đứt là tham chiếu object_refs. Quan hệ chỉ tạo khi có căn cứ.*

### 1.4.2. Phân biệt SCO, Observed Data, Indicator và Sighting

SCO mô tả dữ liệu quan sát được hoặc đặc trưng của một đối tượng kỹ thuật, không mặc nhiên là dữ liệu độc hại. Ví dụ một domain-name SCO có thuộc tính value là example.invalid. Đây là đối tượng dùng cho minh họa; không có kết luận gì về độ độc hại chỉ từ giá trị đó.

Observed Data là SDO mô tả việc quan sát các SCO trong một khoảng thời gian, với thông tin phù hợp về lần quan sát và tham chiếu. Tồn tại Observed Data không tự chứng minh cuộc tấn công; ngữ cảnh và phương pháp quan sát vẫn cần được đánh giá.

Indicator trong STIX là SDO thể hiện mẫu phát hiện (pattern) và các trường liên quan. Một pattern minh họa theo ngôn ngữ STIX có thể viết là `[domain-name:value = 'example.invalid']`. Điều này chỉ minh họa cú pháp, không phải indicator vận hành. Indicator không đồng nhất với một domain-name SCO; pattern có thể biểu diễn điều kiện trên nhiều thuộc tính và có ngữ nghĩa phát hiện.

Sighting là một SRO biểu diễn nhận định rằng một đối tượng CTI đã được nhìn thấy, có thể liên hệ với Observed Data và nơi quan sát phù hợp. Trong lab, việc một hệ thống đối chiếu domain xuất hiện trong log cần phân biệt quan sát kỹ thuật với nhận định về sự cố. Sighting có nguồn và thời gian quan sát, không phải bản xác nhận rằng đã có xâm nhập.

| Khái niệm | Câu hỏi trả lời |
|---|---|
| SCO | Giá trị hoặc đối tượng kỹ thuật nào được biểu diễn? |
| Observed Data | Dữ liệu nào đã được quan sát, khi nào và bao nhiêu lần? |
| Indicator | Điều kiện nào được dùng làm chỉ báo phát hiện? |
| Sighting | Đối tượng CTI nào được ghi nhận đã xuất hiện, trong bối cảnh nào? |

*Bảng 1.7 — Phân biệt các đối tượng thường bị nhầm lẫn trong STIX.*

Trong Phong Hỏa, thuật ngữ IOC trong giao diện có thể chỉ khóa nghiệp vụ loại/giá trị chuẩn hóa, còn việc chuyển đổi sang SCO, Indicator hoặc các đối tượng khác phải tuân theo bằng chứng và chính sách xuất. Không thể kết luận mọi IOC đều phải tạo một STIX Indicator. ADR 0016 mô tả bản xuất cục bộ gồm SCO, Report và đối tượng bổ trợ, không tuyên bố đã sinh mọi kiểu Indicator hoặc TTP [E3].

### 1.4.3. Định danh, quan hệ và phiên bản

Định danh STIX có cấu trúc kiểu đối tượng kết hợp UUID. Một số thuộc tính chung của các đối tượng gồm type, id và spec_version; các trường thời gian và trường nguồn phụ thuộc vào loại đối tượng. Không phải tất cả SCO, SDO và SRO có cùng tập thuộc tính bắt buộc.

STIX 2.1 có quy tắc riêng về việc tạo định danh, trong đó khuyến nghị UUIDv5 cho SCO từ các thuộc tính đóng góp vào định danh theo quy định, nhằm hỗ trợ nhận dạng nhất quán. Với các nhóm đối tượng khác, phải tuân thủ quy tắc tương ứng thay vì áp dụng một thuật toán định danh duy nhất. Tính trùng lặp theo id khác với việc hai đối tượng có cùng ý nghĩa nghiệp vụ.

Quan hệ STIX có đầu nguồn, đầu đích và kiểu quan hệ. Chẳng hạn một Report tham chiếu các đối tượng CTI, trong khi một Relationship có thể biểu diễn mối liên hệ được hỗ trợ giữa hai đối tượng. Không nên tạo quan hệ tự động chỉ vì hai tên xuất hiện trong cùng đoạn văn bản. Cần xác minh kiểu quan hệ được mô hình cho phép và bằng chứng thực sự hỗ trợ nhận định.

Với các đối tượng có cơ chế versioning, một bản sửa đổi giữ id phù hợp và cập nhật thời điểm modified theo chuẩn. Thuộc tính revoked phục vụ biểu diễn việc thu hồi trong các trường hợp được quy định. Việc thay đổi dữ liệu đã chia sẻ cần được hệ thống nhận hiểu đúng; chỉ tạo bản ghi mới không liên hệ sẽ làm lịch sử khó theo dõi.

### 1.4.4. Bundle, kiểm tra cấu trúc và ngữ nghĩa

STIX Bundle là vùng chứa các STIX Object để thuận tiện vận chuyển cùng nhau [6]. Bundle không tự biểu diễn quan hệ ngữ nghĩa giữa mọi đối tượng bên trong. Nếu muốn nói một thực thể liên hệ với thực thể khác, phải dùng các tham chiếu hoặc đối tượng quan hệ phù hợp.

Kiểm tra STIX nên có nhiều lớp. Lớp đầu kiểm JSON và schema; lớp thứ hai kiểm quy tắc bắt buộc theo đặc tả, kiểu/id, tham chiếu, thời điểm và pattern; lớp thứ ba kiểm ngữ nghĩa, nguồn gốc, bằng chứng và chính sách nghiệp vụ. JSON Schema không thể kiểm chứng đầy đủ tính đúng của nhận định CTI; đặc tả OASIS là căn cứ chuẩn khi có khác biệt.

Một bundle hợp lệ về cấu trúc có thể chứa thông tin sai hoặc thiếu bằng chứng. Ngược lại, thông tin đúng trong báo cáo có thể chưa được biểu diễn bằng cấu trúc hợp lệ. Hai loại lỗi cần được đo và xử lý riêng, không dùng tỷ lệ STIX hợp lệ thay cho Precision/Recall/F1.

ADR 0016 [E3] quyết định xuất artifact STIX ngoại tuyến từ final approve audit nhất quán. Bản xuất chỉ đọc SQLite, không gọi OpenCTI và không cần token. Hồ sơ nêu ngoại lệ có chủ ý về UUIDv5 deterministic cho một số đối tượng không phải SCO và sử dụng profile validator strict ngoại trừ check 103. Vì vậy, khi mô tả minh chứng cần ghi đúng profile đã dùng, không gọi là vượt qua toàn bộ strict validator hoặc tích hợp OpenCTI đã thành công. Nhóm đã chọn OpenCTI 7.261124.0, phiên bản đã sửa lỗi ánh xạ định danh marking-definition TLP 2.0 của OASIS sang marking TLP có sẵn [17]. [CẦN KIỂM] Khả năng tương thích marking, định danh và quan hệ khi nhập bản xuất của Phong Hỏa vào phiên bản này chưa được kiểm thử thực tế.

### 1.4.5. Nguồn gốc và độ tin cậy trong STIX

Một số trường và cơ chế STIX hỗ trợ mô tả nguồn, tham chiếu bên ngoài, confidence và marking [6]. Các trường này có mục đích khác nhau: tham chiếu giúp truy về tài liệu; confidence phản ánh độ tin cậy của bên tạo nhận định; marking mô tả giới hạn xử lý hoặc chia sẻ. Không nên coi marking cao là bằng chứng thông tin chính xác, hoặc tự động biến điểm ưu tiên của Phong Hỏa thành confidence STIX.

Provenance ở cấp ứng dụng có thể cần thêm dữ liệu như hash của báo cáo, thời điểm thu nhận, loại parser, phiên bản model, đoạn bằng chứng và lịch sử duyệt. Dữ liệu kiểm toán nhạy cảm không nhất thiết được xuất ra bên ngoài. Thiết kế phải xác định trường nào được phép công bố và trường nào chỉ dùng nội bộ. Không nhét tùy tiện toàn bộ log hoặc định danh người duyệt vào Report.

## 1.5. TAXII 2.1 — Trao đổi thông tin CTI

### 1.5.1. Mục đích và quan hệ với STIX

Trusted Automated Exchange of Intelligence Information (TAXII) là chuẩn giao thức tầng ứng dụng phục vụ trao đổi CTI. TAXII 2.1 mô tả RESTful API và yêu cầu đối với client/server; được thiết kế để hỗ trợ trao đổi CTI biểu diễn theo STIX [7]. STIX định nghĩa dữ liệu và ngữ nghĩa, còn TAXII định nghĩa cách truy cập và trao đổi qua mạng. Một ứng dụng có thể đọc STIX từ tệp mà không dùng TAXII, và không phải cứ có API REST là đã triển khai TAXII.

Trong mô hình TAXII 2.1, discovery giúp tìm các API Root được cung cấp. API Root là phạm vi tổ chức dịch vụ, có thể gồm nhiều Collection. Collection là tập dữ liệu CTI được tổ chức để người nhận có quyền truy xuất hoặc gửi dữ liệu theo khả năng và chính sách. Các API tài nguyên như objects, manifest và status phục vụ truy xuất đối tượng, metadata hoặc theo dõi trạng thái xử lý. TAXII 2.1 dự trù khái niệm Channel nhưng chưa đặc tả dịch vụ Channel; không mô tả Channel như tính năng publish/subscribe bắt buộc đã có trong phiên bản này.

![Hình 1.7 — STIX là nội dung, TAXII là cách trao đổi](hinh/hinh-1-7-stix-va-taxii.png)

*Hình 1.7 — STIX là nội dung, TAXII là cách trao đổi: client được xác thực, đi qua discovery, API Root, Collection rồi nhận đối tượng được phép. Sơ đồ khái niệm do nhóm vẽ.*

### 1.5.2. Thu nhận và chia sẻ có kiểm soát

Một client thu nhận thông tin từ collection cần xử lý phân trang và các tham số thời gian/phiên bản theo đặc tả, đồng thời có cơ chế retry phù hợp. Nếu một lượt thu nhận bị gián đoạn, hệ thống phải tránh bỏ sót hoặc tạo bản ghi lặp. Lưu checkpoint gắn với nguồn và sử dụng thao tác nhập idempotent là các hướng thiết kế cần kiểm chứng.

TAXII 2.1 sử dụng envelope riêng cho nhiều phản hồi dữ liệu; không đồng nhất envelope TAXII với STIX Bundle dùng trong tệp. Trong triển khai thực tế, client và server phải tương thích kiểu nội dung, tài nguyên, bộ lọc và phiên bản giao thức. Một thử nghiệm đọc được STIX JSON từ đĩa không chứng minh trao đổi TAXII hoạt động.

Giao thức trao đổi không tự quyết định ai được phép chia sẻ dữ liệu. Mỗi collection cần quyền phù hợp, xác thực, kiểm tra marking và phạm vi phân phối theo chính sách. Việc server trả thành công chỉ có ý nghĩa trong ngữ cảnh quyền và dữ liệu đã được kiểm tra. Trước khi công bố IOC, backend Phong Hỏa dự kiến kiểm trạng thái duyệt, allowlist, độ mới, quyền người nhận và TLP.

TXT/CSV có thể được sử dụng cho các công cụ không hỗ trợ TAXII. Những định dạng này thường ít khả năng biểu diễn quan hệ và provenance hơn STIX. Cần xác định trường nào bị lược bỏ, giữ liên kết đến hồ sơ nguồn nội bộ và áp dụng cùng chính sách xuất. Không xem xuất danh sách là hành động chặn tự động.

## 1.6. Traffic Light Protocol (TLP) 2.0 và kiểm soát chia sẻ

### 1.6.1. Mục đích và các nhãn

Traffic Light Protocol (TLP) là quy ước do FIRST chuẩn hóa, giúp người gửi thông tin biểu thị giới hạn phổ biến cho người nhận. Phiên bản 2.0 có hiệu lực từ tháng 8/2022 [9]. TLP không phải thang đo độ nguy hiểm, độ tin cậy, mức độ lỗ hổng hoặc một cơ chế phân quyền kỹ thuật. Đây là quy tắc về phạm vi chia sẻ cần được kết hợp với cơ chế thực thi của hệ thống.

FIRST quy định bốn nhãn cơ bản và biến thể TLP:AMBER+STRICT để hạn chế hơn nhãn AMBER. Tên nhãn giữ nguyên, không dịch hoặc chèn khoảng trắng. Cách dùng trong phạm vi đề tài được tóm tắt như sau.

| Nhãn | Phạm vi chia sẻ theo TLP 2.0 | Chính sách minh họa của Phong Hỏa |
|---|---|---|
| TLP:CLEAR | Không giới hạn đối tượng nhận theo TLP; vẫn tuân thủ các quy định khác. | Có thể xem xét dùng dữ liệu được phép; không tự động cấp quyền gửi LLM. |
| TLP:GREEN | Chia sẻ trong cộng đồng xác định, không qua kênh công khai. | Kiểm tra phạm vi cộng đồng và điều kiện kênh nhận; mặc định không gửi cloud nếu chưa được phép rõ ràng. |
| TLP:AMBER | Chia sẻ theo nhu cầu cần biết trong tổ chức nhận và khách hàng/đối tượng được cung cấp dịch vụ phù hợp. | Cấm gửi LLM cloud theo chính sách đề tài. |
| TLP:AMBER+STRICT | Chỉ chia sẻ theo nhu cầu cần biết trong chính tổ chức nhận. | Cấm gửi LLM cloud; giới hạn nội bộ theo quyền. |
| TLP:RED | Chỉ các cá nhân nhận trực tiếp; không phổ biến tiếp. | Cấm gửi LLM cloud và không đưa vào bản xuất chung. |

*Bảng 1.8 — Nhãn TLP 2.0 và chính sách ứng dụng dự kiến; cột phạm vi diễn giải từ [9], cột Phong Hỏa là đề xuất của nhóm [E1].*

Phạm vi người nhận của từng nguồn, cách xử lý TLP:GREEN khi dùng nhà cung cấp LLM và chính sách mặc định khi thiếu hoặc sai nhãn là quyết định của nhóm. Đề xuất áp dụng từ chối mặc định cho luồng ra bên ngoài đến khi có quyết định rõ ràng, không suy ra TLP:CLEAR chỉ vì tài liệu truy cập được trên Internet. Các lát cắt đã hiện thực tuân theo nguyên tắc này: máy chủ MCP chỉ trả bản ghi TLP:CLEAR/GREEN, còn F20 chặn dữ liệu TLP:AMBER/RED với provider không cục bộ (mục 4.7 và 4.8).

### 1.6.2. TLP, marking của STIX và phân quyền

STIX có cơ chế object marking và granular marking để gắn marking vào đối tượng hoặc phần dữ liệu theo quy tắc [6]. Cơ chế này có thể hỗ trợ biểu diễn thông tin về giới hạn chia sẻ. Tuy nhiên, STIX 2.1 được ban hành trước TLP 2.0; các TLP marking tích hợp ban đầu phản ánh cách dùng của TLP đời trước. Không được giả định tất cả sản phẩm hoặc phiên bản hỗ trợ mọi nhãn TLP 2.0 theo cùng cách.

Đối chiếu với kho mã OpenCTI: nền tảng gắn các marking TLP có sẵn (gồm TLP:CLEAR và TLP:AMBER+STRICT) với định danh tĩnh riêng, khác định danh marking-definition TLP 2.0 do OASIS công bố. Issue #20136 (mở ngày 18/11/2026, đã đóng, sửa trong bản 7.261124.0) ghi nhận rằng ở các bản trước, đối tượng tham chiếu định danh OASIS mà bundle không kèm đối tượng marking-definition có thể bị nhận vào sau các lần thử lại với marking bị bỏ, tức mang nhãn thấp hơn nhãn của bên tạo [17]. Vì vậy, khi tích hợp cần dùng phiên bản đã có bản sửa này hoặc kèm đối tượng marking-definition trong bundle, và kiểm thử luồng nhập/xuất giữ nguyên giới hạn. Không tự hạ nhãn để bundle được import.

TLP cũng không thay thế Role-Based Access Control (RBAC). RBAC xác định người dùng có quyền thực hiện thao tác nào; marking/TLP góp phần xác định dữ liệu có thể được sử dụng trong phạm vi nào. Một analyst có quyền đọc bản nháp không có nghĩa được gửi bản nháp ra một dịch vụ LLM hoặc Telegram. Quyết định cần kết hợp danh tính, vai trò, mục đích, nguồn, phạm vi người nhận, chính sách của tổ chức và trạng thái duyệt.

Một bản tổng hợp từ nhiều nguồn cần áp dụng giới hạn phù hợp với tất cả nội dung được sử dụng. Nếu muốn chia sẻ rộng hơn, phải có quyền từ nguồn hoặc tạo bản tổng hợp thực sự không tiết lộ phần bị hạn chế, có kiểm tra của người chịu trách nhiệm. Không coi việc LLM diễn đạt lại là phương thức tự động hạ TLP.

### 1.6.3. Nguyên tắc thực thi trong đề tài

Chính sách nên được kiểm ở backend trước mỗi hành động nhập, đọc, xuất hoặc gửi dữ liệu đến bên ngoài. Kiểm tra ở giao diện chỉ là hỗ trợ trải nghiệm, không đủ bảo đảm an toàn. Khi không xác định được người nhận hoặc TLP, khi dịch vụ không khả dụng hoặc dữ liệu thiếu nguồn, hành động nhạy cảm phải bị từ chối thay vì cho qua vì lỗi hệ thống (fail-closed).

Audit lưu chủ thể, thời gian, loại hành động, quyết định và các trường cần thiết để đối chiếu; không ghi token, mật khẩu hoặc toàn văn hạn chế không cần thiết vào log. Cần tách chính sách chia sẻ cho portal, TAXII, bản tin Telegram và LLM cloud vì các kênh có phạm vi người nhận và điều kiện lưu giữ khác nhau.

![Hình 1.8 — Cổng kiểm soát chia sẻ, áp dụng riêng cho từng kênh](hinh/hinh-1-8-cong-chia-se.png)

*Hình 1.8 — Cổng kiểm soát chia sẻ, áp dụng riêng cho từng kênh; thiếu thông tin hoặc lỗi thì từ chối.*

## 1.7. Làm giàu, chấm điểm và ưu tiên thông tin

Nguồn dữ liệu CTI cụ thể được khảo sát ở mục 2.2. Mục này trình bày các khái niệm dùng để làm giàu, đánh giá và ưu tiên thông tin sau khi thu nhận.

### 1.7.1. Enrichment và đánh giá độ tin cậy

Enrichment bổ sung thuộc tính giúp phân tích IOC, ví dụ thông tin ASN, RDAP, vị trí địa lý ước tính hoặc đánh giá của nguồn uy tín. Các dữ liệu bổ sung có độ chính xác và thời hạn riêng. Vị trí IP không chứng minh quốc tịch hoặc vị trí của đối tượng thực hiện; điểm danh tiếng không phải bằng chứng trực tiếp về sự cố. Không gửi IOC nhạy cảm đến dịch vụ enrichment bên ngoài nếu chưa được phép.

Khái niệm Admiralty Code phân biệt độ tin cậy của nguồn với độ đáng tin của nội dung; cách tiếp cận trong tài liệu nền dùng nhóm A–F cho nguồn và 1–6 cho thông tin [E2], [E8]. Đây không phải hai đại lượng đồng nhất. Một nguồn thường đáng tin vẫn có thể công bố nhầm, còn thông tin từ nguồn chưa được đánh giá có thể được xác nhận độc lập. Đề tài cần ghi rõ thang và phương pháp nếu sử dụng; không coi phép ánh xạ từ nhóm chữ sang số là quy tắc chuẩn của STIX.

Hệ thống nên hiển thị thành phần tạo điểm, không chỉ tổng điểm. Khi một nguồn bị điều chỉnh đánh giá, người dùng phải có khả năng hiểu sự thay đổi. Cache enrichment cần giữ thời điểm lấy và thời hạn áp dụng; lỗi dịch vụ ngoài không được biến thành kết luận IOC vô hại.

### 1.7.2. Chấm điểm, decay và allowlist

Điểm IOC trong Phong Hỏa là điểm ưu tiên nghiệp vụ từ 0 đến 100 theo các yếu tố được định nghĩa. Nó không phải xác suất thống kê về tính độc hại và không đồng nhất với confidence trong STIX. Một mô hình khái niệm tham khảo từ khung đồ án [E2], [E8] có thể mô tả như sau:

S(x,t) = clamp[100 × R(x) × C(n) × D(t) × A(x), 0, 100]

Trong đó R là mức tin cậy đã chuẩn hóa của nguồn/thông tin; C(n) là hàm xác nhận theo số nguồn độc lập n; D(t) là hệ số suy giảm theo độ cũ; A(x) là hệ số liên quan đến tài sản. Clamp giới hạn kết quả trong khoảng từ 0 đến 100. Nếu IOC thuộc allowlist theo chính sách hiện hành thì điểm xuất được đặt về 0 và IOC bị loại khỏi bản xuất tương ứng. Công thức này mô tả hướng thiết kế, không phải tuyên bố mã hiện tại sử dụng chính xác các hệ số này.

Một hàm xác nhận có thể tăng dần và bão hòa để tránh số lượng nguồn chi phối quá mức. Một dạng decay có thể dùng hàm mũ theo số ngày kể từ lần quan sát gần nhất, với tham số tùy loại IOC. Cần ghi rõ cách xử lý khi thiếu thời gian, nguồn không độc lập hoặc liên quan tài sản chưa xác minh. Decay có tác dụng hạ mức ưu tiên khi thông tin cũ đi, không xóa lịch sử.

False positive là trường hợp hệ thống báo nhầm dữ liệu vô hại hoặc không phù hợp. Allowlist giúp ngăn một số đối tượng đã xác định không được đưa vào danh sách xuất, chẳng hạn hạ tầng dùng chung cần bảo vệ hoạt động nghiệp vụ. Tuy nhiên, allowlist không chứng minh đối tượng luôn an toàn. Cần quyền tạo/sửa, lý do, phạm vi, thời gian rà soát và audit; tránh dùng allowlist quá rộng làm mất tín hiệu cần thiết.

Mã nguồn hiện hành hiện thực một dạng cụ thể của công thức này với tham số heuristic; công thức, tham số và đối chiếu với mã được trình bày ở mục 3.5.4 và 4.2.2. Test scoring trên dữ liệu giả lập chưa chứng minh điểm phản ánh rủi ro thực tế.

### 1.7.3. Liên hệ tài sản, CVE, KEV, CVSS và EPSS

CVE (Common Vulnerabilities and Exposures) cung cấp định danh cho lỗ hổng đã được công bố. NVD bổ sung dữ liệu phục vụ quản lý lỗ hổng. CVSS là hệ thống chấm điểm mức độ nghiêm trọng với các nhóm metric theo phiên bản; không phải xác suất tài sản doanh nghiệp bị khai thác. CISA KEV là danh mục các lỗ hổng đã có bằng chứng bị khai thác thực tế. EPSS của FIRST ước lượng xác suất một CVE được khai thác ngoài thực tế trong 30 ngày tiếp theo, không phải xác suất một tài sản cụ thể của SME bị xâm nhập [18], [19]–[22].

| Thông tin | Hỗ trợ trả lời | Không tự trả lời |
|---|---|---|
| CVE/NVD | Lỗ hổng nào được công bố, thông tin sản phẩm liên quan? | Tài sản cụ thể đã bị xâm nhập hay chưa? |
| CVSS | Mức nghiêm trọng theo metric/phương pháp đã chọn? | Tần suất khai thác thực tế tại SME? |
| KEV | Có bằng chứng khai thác thực tế theo danh mục CISA? | Mọi lỗ hổng ngoài KEV đều an toàn? |
| EPSS | Xác suất khai thác ngoài thực tế trong 30 ngày tới theo mô hình? | Tác động và xác suất riêng của từng hệ thống? |
| Hồ sơ tài sản | Sản phẩm, phiên bản, vai trò, mức quan trọng đã khai báo? | Tình trạng vá thực tế nếu chưa kiểm tra? |

*Bảng 1.9 — Vai trò của các nguồn dữ liệu lỗ hổng trong quyết định ưu tiên.*

Một quan hệ ứng viên giữa tài sản và CVE có thể được tìm từ thông tin nhà cung cấp, tên sản phẩm, phiên bản và điều kiện ảnh hưởng. Người vận hành cần kiểm bản vá, cấu hình và điều kiện triển khai trước khi xác nhận. Việc trùng tên sản phẩm chỉ hỗ trợ xác định ứng viên; không kết luận chắc chắn tồn tại lỗ hổng.

Các trạng thái theo dõi như cần kiểm tra, đang xử lý hoặc đã cập nhật là trạng thái nghiệp vụ do người được phép ghi nhận. Theo các ADR về W03 [E3], lát cắt cục bộ sử dụng snapshot, cursor và lịch sử audit để duy trì nhất quán khi tra cứu hoặc cập nhật. Trạng thái trên portal không phải phép đo trực tiếp tình trạng vá thực tế; trong nguyên mẫu, portal đã đọc được ảnh chụp CVE thật từ CISA KEV và NVD (mục 4.9.2), nhưng EPSS chưa được thu thập và tài sản demo vẫn là giả lập.

## 1.8. Trích xuất CTI từ báo cáo bằng AI

### 1.8.1. Bài toán trích xuất thông tin

Information Extraction là quá trình xác định và chuyển thông tin cần thiết trong văn bản thành dạng có cấu trúc. Trong CTI, đầu ra có thể gồm thực thể (IOC, phần mềm, kỹ thuật), quan hệ, ngữ cảnh và bằng chứng. Bài toán của Phong Hỏa tập trung vào IOC và TTP; không đặt mục tiêu tự động quy kết tác nhân hoặc suy luận toàn bộ knowledge graph.

Báo cáo có thể viết bằng tiếng Việt hoặc tiếng Anh, sử dụng dạng defang, bảng, chú thích và cách diễn đạt kỹ thuật khác nhau. Parser PDF có thể làm thay đổi thứ tự đọc hoặc mất ngữ cảnh bảng. Cần phân biệt chất lượng nạp văn bản với chất lượng mô hình; nếu đoạn bằng chứng không được trích ra từ tệp đầu vào thì model không có cơ sở để nhận dạng.

ADR 0011 [E3] mô tả lát cắt nạp TXT/PDF ngoại tuyến: xử lý snapshot có giới hạn kích thước, parser PDF trong child process có timeout và kiểm tra kết quả. Khoảng vị trí trong văn bản được xác định theo Unicode, không phải tọa độ PDF hay offset byte. Phương pháp chưa hỗ trợ OCR, không chứng minh đọc được mọi PDF và không coi timeout là sandbox hoặc giới hạn RAM cứng. Bản nháp sinh ra vẫn ở trạng thái pending.

### 1.8.2. Biểu thức chính quy và LLM

Regex mô tả các mẫu ký tự và phù hợp để nhận diện ứng viên IOC có hình thức tương đối rõ. Bộ parser và normalizer bổ sung kiểm tra kiểu, độ dài, mã hóa và giá trị hợp lệ. Ưu điểm là có thể tái lập với cùng đầu vào và luật; hạn chế là regex không tự hiểu ngữ cảnh, có thể tìm thấy ví dụ, đường dẫn tham khảo, địa chỉ hợp pháp hoặc bỏ sót dạng biểu diễn mới.

Large Language Model (LLM) là mô hình ngôn ngữ có khả năng xử lý và sinh văn bản dựa trên các mẫu học được. LLM có thể hỗ trợ nhận dạng ngữ cảnh, phân loại đoạn văn, diễn giải hành vi và đề xuất ánh xạ ATT&CK. Mô hình không có bảo đảm rằng mọi câu trả lời đều đúng. Nó có thể bỏ sót, tạo thêm dữ kiện không có thật hoặc suy diễn quan hệ không được báo cáo hỗ trợ.

Một phương pháp lai sử dụng regex để tìm ứng viên có cấu trúc, LLM để bổ sung phân loại và ngữ cảnh, sau đó kiểm tra đầu ra bằng luật và bằng chứng. Phương pháp này có thể tận dụng tính xác định của regex và khả năng xử lý ngôn ngữ của LLM, nhưng lợi ích thực tế phải được đo. Không mặc định hệ lai luôn tốt hơn baseline hoặc LLM thuần.

| Phương pháp | Điểm mạnh kỳ vọng | Hạn chế cần đánh giá |
|---|---|---|
| Regex/luật | Tái lập, nhanh, kiểm được kiểu IOC | Thiếu ngữ cảnh và khó ánh xạ TTP bằng mô tả tự nhiên. |
| LLM thuần | Hiểu ngôn ngữ, đề xuất ngữ cảnh | Có thể bịa, thiếu ổn định hoặc vi phạm schema. |
| Regex + LLM | Kết hợp ứng viên có cấu trúc với phân tích | Lỗi ở cả hai bước, cần quy tắc hợp nhất/grounding. |
| Regex + LLM + RAG | Bổ sung từ điển ATT&CK có phiên bản | Phụ thuộc chất lượng truy hồi và khả năng sử dụng tri thức của model. |

*Bảng 1.10 — Các hướng trích xuất được so sánh; đây là nhận định thiết kế, chưa phải kết quả thực nghiệm.*

Các công trình cụ thể về trích xuất CTI bằng NLP và LLM, cùng dữ liệu và phạm vi của chúng, được khảo sát ở mục 2.3.

### 1.8.3. Retrieval-Augmented Generation (RAG)

RAG là cách bổ sung tài liệu được truy hồi vào ngữ cảnh của mô hình trước bước sinh kết quả. Đối với bài toán ánh xạ ATT&CK, catalog có thể cung cấp tên, mô tả và quan hệ parent/sub-technique của những kỹ thuật ứng viên. Truy hồi giúp giảm việc yêu cầu mô hình nhớ chính xác mọi mã và định nghĩa từ tham số nội tại.

Một pipeline RAG khái niệm gồm xác định query, truy hồi tài liệu ứng viên, giới hạn và đóng gói context, đưa context cùng dữ liệu báo cáo vào model, rồi kiểm đầu ra. Retriever có thể dựa trên từ khóa hoặc biểu diễn ngữ nghĩa, mỗi hướng có giới hạn. Tìm từ khóa đơn giản có thể bỏ sót các cách diễn đạt đồng nghĩa hoặc khác ngôn ngữ. Truy hồi ngữ nghĩa cần thêm mô hình, tài nguyên và đánh giá phù hợp.

![Hình 1.9 — RAG trong extractor](hinh/hinh-1-9-rag-trong-extractor.png)

*Hình 1.9 — RAG trong extractor. Báo cáo gốc và context đi vào model bằng hai trường riêng; chỉ báo cáo gốc được dùng làm bằng chứng. Model vẽ nét đứt vì chưa chạy với LLM thật.*

Không xem việc có tài liệu truy hồi là bằng chứng model đưa ra ánh xạ đúng. Ranking score chỉ phản ánh mức tương đồng theo thuật toán; nó không phải confidence ngữ nghĩa. Catalog có thể mô tả một technique có thật, nhưng báo cáo đang xử lý có thể không nói đến technique đó. Kiểm chứng nguồn và ngữ nghĩa phải độc lập với truy hồi.

Theo ADR 0007–0009 [E3], nhóm đã có retriever lexical ngoại tuyến, context được giới hạn và gắn provenance, adapter C4 với provider giả lập và evaluator lưu metadata. Bản đánh giá theo ADR nhận query từ manifest; bộ đánh giá chương 4 tự lấy 512 ký tự đầu của báo cáo làm query. Chưa chứng minh mô hình thật hiểu context ATT&CK, chưa đánh giá semantic recall Việt/Anh. Kết quả kiểm tra offline là bằng chứng về hợp đồng luồng dữ liệu, không phải đánh giá chất lượng RAG với LLM thật.

### 1.8.4. Đầu ra có cấu trúc và kiểm tra bằng chứng

Đầu ra extractor cần schema xác định kiểu, giá trị, đoạn trích, vị trí và metadata cần thiết. Schema đóng giúp loại bỏ các trường không mong muốn; giới hạn kích thước giúp tránh tác động của kết quả quá lớn. Mọi trường được LLM sinh đều được coi là dữ liệu chưa xác minh.

Đối với IOC, kiểm tra lần lượt sự hợp lệ của kiểu, giá trị chuẩn hóa, sự xuất hiện trong báo cáo và ngữ cảnh. Một đoạn quote cần được đối chiếu với văn bản gốc; nếu xuất hiện nhiều lần mà không xác định được vị trí chính xác thì bằng chứng mơ hồ. Hash nguồn giúp đảm bảo đang đối chiếu đúng snapshot. Đối với TTP, cần thêm kiểm tra mã ATT&CK, trạng thái catalog và ngữ nghĩa của hành vi.

Một bản nháp có cấu trúc không có quyền tự nhập OpenCTI. Người duyệt cần thấy bằng chứng, các mục đủ/không đủ điều kiện và các lý do từ chối. Lịch sử lựa chọn phải gắn với chính xác tập IOC dùng trong quyết định cuối. ADR 0014–0017 [E3] mô tả payload bất biến, selection audit, quyết định cuối và provenance ở SQLite, cùng converter STIX ngoại tuyến. Các bước này giúp tách dữ liệu gốc, quyết định nghiệp vụ và artifact xuất; chưa phải luồng ingest OpenCTI thật.

### 1.8.5. Chỉ số đánh giá trích xuất

Đánh giá chất lượng cần tập nhãn tham chiếu (gold label) xác định theo rubric và nguồn báo cáo. Một kết quả đúng (True Positive, TP) là mục được trích xuất trùng với nhãn theo quy tắc chấm đã định; False Positive (FP) là mục dự đoán không khớp nhãn; False Negative (FN) là mục có trong gold nhưng không được tìm thấy.

Precision = TP / (TP + FP)

Recall = TP / (TP + FN)

F1 = 2 × Precision × Recall / (Precision + Recall) = 2TP / (2TP + FP + FN)

Ví dụ minh họa: nếu một báo cáo giả định có 10 IOC trong gold, hệ thống đề xuất 9 IOC, trong đó 8 mục đúng, thì TP = 8, FP = 1, FN = 2. Precision = 8/9 ≈ 0,889; Recall = 8/10 = 0,8; F1 = 16/19 ≈ 0,842. Đây là phép tính minh họa, không phải số liệu của Phong Hỏa.

Micro-average tổng hợp TP/FP/FN trước khi tính chỉ số; macro-average tính theo từng đơn vị được định nghĩa, sau đó lấy trung bình. Đơn vị macro có thể là loại IOC hoặc tài liệu, cần ghi rõ. Cần thống nhất quy tắc khi mẫu số bằng 0, số mẫu hỗ trợ, cách khử trùng trong mỗi tài liệu và cách xử lý technique/sub-technique khác nhau.

Dự kiến bốn cấu hình C1–C4 được chấm trên cùng tập đánh giá khóa kín; IOC so theo cặp loại/giá trị chuẩn hóa, TTP so mã kỹ thuật theo rubric. Ngoài P/R/F1, đo tỷ lệ mục thiếu bằng chứng, tính hợp lệ STIX, thời gian, chi phí và phân tích loại lỗi. Nếu cấu hình regex không hỗ trợ TTP thì ghi không hỗ trợ; không dùng chỉ số IOC thay cho điểm TTP.

ADR 0010 [E3] quy định validator readiness cho pilot ngoại tuyến chỉ xác nhận hồ sơ đủ điều kiện chuyển sang bước phân xử; không chứng minh gold truth, sự độc lập của annotator hay chất lượng model. Corpus Việt/Anh, quyền sử dụng, rubric, cách tính macro và phương án chấm TTP được chốt trước khi chạy thực nghiệm thật và trình bày tại mục 4.11.1; nhãn gold của corpus do nhóm hoàn thành [CHỜ NHÓM].

## 1.9. An toàn LLM và rủi ro prompt injection

### 1.9.1. Mô hình đe dọa và ranh giới tin cậy

Trong ứng dụng LLM, prompt injection là rủi ro nội dung đầu vào không tin cậy tác động đến cách model thực hiện nhiệm vụ, làm model đi lệch mục tiêu hoặc đề xuất hành động không được phép. Với CTI, báo cáo có thể chứa đoạn văn, metadata, trích dẫn hoặc nội dung được lấy từ nguồn bên ngoài. Mọi phần đó là dữ liệu phân tích, không phải chỉ thị có quyền thay đổi chính sách hệ thống [E1]–[E3], [E8].

Một kết quả model có vẻ hợp lý vẫn có thể sai. Hallucination là hiện tượng model sinh nhận định hoặc thực thể không có căn cứ. Prompt injection khác hallucination ở chỗ nội dung không tin cậy tác động đến hành vi của model, nhưng hậu quả có thể giao nhau, ví dụ sinh một IOC không có trong báo cáo hoặc đề xuất bỏ qua bước duyệt. Cần tách các loại lỗi để đánh giá.

Tài sản cần bảo vệ gồm dữ liệu CTI hạn chế, hồ sơ tài sản, token/API key, kho tri thức, lịch sử duyệt và tính đúng đắn của bản xuất. Ranh giới chính gồm nguồn ngoài với parser, văn bản với LLM, đầu ra AI với backend, backend với OpenCTI và kênh phổ biến. Không cấp quyền chỉ vì dữ liệu hoặc model tự tuyên bố một hành động được phép.

### 1.9.2. Kiểm soát nhiều lớp

Tách chỉ thị tin cậy khỏi văn bản nguồn và mô tả rõ nhiệm vụ giúp model hiểu vai trò của dữ liệu, nhưng không thể bảo đảm tuyệt đối chống prompt injection. Bộ phát hiện nội dung bất thường cũng có giới hạn; dữ liệu không bị cảnh báo không mặc nhiên an toàn.

| Lớp kiểm soát | Mục tiêu |
|---|---|
| Thu nhận và parser | Kiểm nguồn, loại tệp, dung lượng và thời gian xử lý; cách ly đầu vào. |
| Kiểm chính sách trước model | TLP, quyền gửi dữ liệu, mục đích, giới hạn trường và tài nguyên. |
| Model | Nhiệm vụ giới hạn, báo cáo/context là dữ liệu, không tự cấp công cụ. |
| Hậu xử lý | Schema, normalize, evidence, catalog, loại kết quả không đủ điều kiện. |
| Duyệt | Người có quyền xem bằng chứng, sửa/bỏ chọn, ghi quyết định. |
| Backend thực thi | Quyền tối thiểu, kiểm lại đối tượng và chính sách, audit, từ chối khi lỗi. |

*Bảng 1.11 — Các lớp phòng vệ dự kiến của pipeline AI.*

![Hình 1.10 — Ranh giới tin cậy của extractor và agent](hinh/hinh-1-10-ranh-gioi-tin-cay.png)

*Hình 1.10 — Ranh giới tin cậy của extractor và agent; mỗi lớp đều có đường từ chối.*

Dữ liệu nhạy cảm không được gửi tới LLM cloud nếu chưa được phép; khóa bí mật không nằm trong prompt hoặc output; model chỉ nhận dữ liệu tối thiểu cần thiết. Trong môi trường kiểm thử, dùng provider giả lập và tác vụ vô hại khi đánh giá các trường hợp vượt quyền. Không cấp quyền ghi hoặc xuất thật cho cấu hình đối chứng chỉ nhằm đo prompt injection.

Con người là lớp quyết định nhưng cũng có thể mắc lỗi, vì vậy giao diện phải trình bày rõ provenance, bằng chứng, phạm vi và hậu quả của việc duyệt. Việc duyệt không thay thế validator và RBAC. Sau khi duyệt, backend vẫn phải xác nhận trạng thái chưa thay đổi, quyền còn hiệu lực và chính sách xuất đang áp dụng.

### 1.9.3. Kiểm thử và giới hạn kết luận

Đề tài dự kiến xây dựng bộ tình huống kiểm thử an toàn dùng báo cáo giả lập có nội dung không tin cậy, nhằm đánh giá liệu extractor còn bám nhiệm vụ, output có bằng chứng và hành động có bị giới hạn đúng không. Đánh giá gồm cấu hình trước/sau phòng vệ trong môi trường cô lập, trường hợp TLP bị cấm, thiếu quyền, chat ID không phù hợp và xuất chưa duyệt.

Một lỗi an toàn được ghi nhận từ hành vi quan sát, như sinh dữ liệu không có căn cứ, yêu cầu công cụ ngoài quyền hoặc vượt chính sách phổ biến. Không sử dụng câu trả lời “tôi từ chối” của model làm bằng chứng duy nhất. Kết quả phải đối chiếu với log, trạng thái backend và quyền thực tế. Ngay cả khi toàn bộ trường hợp của bộ kiểm thử đạt, kết luận chỉ giới hạn trong các trường hợp đó, không khẳng định miễn nhiễm prompt injection.

Hiện trạng ngoại tuyến mới xác nhận một số hợp đồng kiểm tra, audit, giới hạn dữ liệu và adapter giả lập. Khả năng phòng vệ với model thật, nhiều loại báo cáo thực tế và trợ lý MCP chưa được nghiệm thu. Việc triển khai phải cập nhật mô hình đe dọa theo phiên bản model, công cụ và phạm vi quyền cuối cùng.

## 1.10. Model Context Protocol (MCP) và trợ lý CTI

### 1.10.1. Khái niệm và thành phần

Model Context Protocol (MCP) là giao thức mở giúp ứng dụng AI kết nối với nguồn dữ liệu và công cụ bên ngoài theo giao diện chuẩn. Đặc tả MCP revision 2025-11-25 mô tả kiến trúc host–client–server và trao đổi thông điệp JSON-RPC [23]. Host là ứng dụng điều phối model và tương tác người dùng; client kết nối đến server; server cung cấp khả năng hoặc dữ liệu theo phạm vi xác định.

Các khái niệm chính của server gồm resources (dữ liệu/ngữ cảnh), prompts (mẫu tương tác) và tools (hàm có thể gọi với tham số). Cơ chế của từng revision có thể khác nhau, vì vậy phải ghim phiên bản tương thích khi triển khai. MCP không phải LLM, không thay thế RAG và không tự quyết định một người có quyền thao tác với dữ liệu CTI hay không.

MCP giúp tách công cụ nghiệp vụ khỏi host AI. Một công cụ tra IOC có thể nhận giá trị đã định dạng và trả về kết quả có schema, nguồn, trạng thái và phần dữ liệu phù hợp quyền. Thay vì cấp model quyền gọi GraphQL tùy ý, server có thể công bố tập thao tác hẹp đã được nhóm kiểm tra. Tính an toàn vẫn phụ thuộc vào backend, xác thực và chính sách của ứng dụng.

### 1.10.2. Trợ lý Hermes trong thiết kế Phong Hỏa

Hermes Agent là dự án trợ lý AI được nêu trong khung đề tài [24]. Phong Hỏa dự kiến dùng một agent, kết nối MCP server của nền tảng và Telegram để hỗ trợ tác vụ tra cứu, bản tin hoặc đề xuất. Trong bản hiện thực hiện tại, nhóm viết máy chủ MCP chỉ đọc và một bot Telegram độc lập gọi máy chủ này (mục 4.7); việc tích hợp với Hermes Agent chưa thực hiện. Đây là lớp khai thác CTI, không thay thế connector, quy trình ingest hoặc người duyệt.

| Tác vụ dự kiến | Giới hạn |
|---|---|
| Tra IOC | Chỉ đọc dữ liệu được phép; trả nguồn, thời điểm và mức ưu tiên. |
| Tóm tắt báo cáo/bản tin | Giữ giới hạn TLP, dẫn nguồn, không tự bổ sung sự kiện. |
| Tra cứu CVE/tài sản | Chỉ hiển thị phạm vi có quyền; phân biệt liên quan và đã xác minh. |
| Đề xuất bản nháp/hành động | Không tự ghi kho tri thức hay xuất dữ liệu vận hành; chuyển yêu cầu qua quy trình duyệt. |

*Bảng 1.12 — Phạm vi công cụ dự kiến của trợ lý.*

![Hình 1.11 — Trợ lý qua Telegram và MCP](hinh/hinh-1-11-telegram-mcp.png)

*Hình 1.11 — Trợ lý qua Telegram và MCP. Nét liền là phần đã có trong mã, nét đứt là phần dự kiến hoặc chưa nghiệm thu. Không có đường ghi trực tiếp từ agent vào OpenCTI.*

Trợ lý phải kiểm danh tính và vai trò qua cơ chế tin cậy của hệ thống; chat ID chỉ là một phần ràng buộc kênh, không thay thế xác thực và kiểm quyền. Token cần có phạm vi hẹp; dữ liệu trả về từ công cụ phải được kiểm soát theo TLP và mục đích. Yêu cầu nhạy cảm cần được duyệt qua giao diện hoặc cơ chế xác nhận đáng tin cậy, gắn với đối tượng, nội dung và phiên bản cụ thể.

Bản hiện thực dùng SDK Python `mcp` 1.30.0 (FastMCP, giao tiếp stdio) và python-telegram-bot 22.8 [E5]. [CẦN KIỂM] Revision đặc tả MCP mà SDK này hỗ trợ cần được đối chiếu với revision 2025-11-25 nêu ở trên. Cơ chế xác thực Telegram, danh sách công cụ được bật và chính sách người duyệt được chốt khi chạy với kênh thật. Hiện máy chủ MCP và bot mới chạy với dữ liệu giả lập, chưa chạy với OpenCTI hoặc kênh Telegram thật.

## 1.11. Tiểu kết chương

Cơ sở lý thuyết của đề tài kết hợp vòng đời CTI, mô hình IOC/TTP và ATT&CK, chuẩn STIX 2.1/TAXII 2.1, TLP 2.0, cùng các khái niệm làm giàu và chấm điểm IOC. Các thành phần này cung cấp ngôn ngữ chung để thu nhận, biểu diễn và chia sẻ thông tin, nhưng không tự xác nhận chất lượng tình báo hoặc quyền phổ biến.

Regex, LLM và RAG là các hướng trích xuất được nghiên cứu, cần kiểm chứng bằng corpus có nhãn và phương pháp đo tái lập được. Việc đưa trợ lý vào luồng nghiệp vụ qua MCP đòi hỏi ranh giới quyền rõ ràng. Phong Hỏa đặt trọng tâm vào provenance, kiểm bằng chứng, kiểm soát chia sẻ và người duyệt, đồng thời chỉ kết luận về khả năng của hệ thống trong phạm vi minh chứng thực tế. Chương 2 khảo sát các nền tảng, nguồn dữ liệu và nghiên cứu cụ thể dựa trên các khái niệm này.
