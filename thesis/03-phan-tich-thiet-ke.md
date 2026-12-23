# CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

Chương này chuyển mục tiêu nghiên cứu và cơ sở lý thuyết thành yêu cầu, kiến trúc, mô hình dữ liệu và thiết kế bảo mật của Phong Hỏa. Các sơ đồ mô tả thiết kế hoặc lát cắt cục bộ, không phải ảnh hệ thống đang vận hành.

Mốc hiện trạng: 19/12/2026. Đề cương [E1] xác định phạm vi; đặc tả và ADR giải thích thiết kế; kiểm thử cục bộ chỉ chứng minh lát cắt đã kiểm, không chứng minh tích hợp thực.

## 3.1. Phân tích bài toán và phạm vi hệ thống

### 3.1.1. Bối cảnh nghiệp vụ và đối tượng sử dụng

Mô hình nghiên cứu là một doanh nghiệp vừa và nhỏ (SME) giả định có khoảng 80 nhân viên, website, hệ thống thư điện tử, VPN (mạng riêng ảo) và dịch vụ định danh Windows Active Directory [E1]. Doanh nghiệp không nhất thiết có trung tâm điều hành an toàn thông tin (SOC) đầy đủ. Nhân viên IT có thể phải kiêm nhiệm việc theo dõi cảnh báo và cập nhật hệ thống; chuyên viên phân tích an toàn thông tin (analyst) có thể là người phụ trách nội bộ hoặc bên cung cấp dịch vụ được phép.

Ví dụ, nhân viên IT tra IOC từ thư nghi vấn để biết nguồn, độ tin cậy và ngữ cảnh; sau đó chuyển đề xuất đến analyst thay vì tự chặn.

Ví dụ khác là đối chiếu phần mềm đang sử dụng với CVE và KEV để ưu tiên kiểm tra, không kết luận tài sản đã bị khai thác.

Phong Hỏa hỗ trợ phân tích và quyết định phòng thủ, không thay thế SIEM, EDR hoặc hoạt động ứng cứu.

### 3.1.2. Đầu vào, đầu ra và giới hạn tin cậy

Nguồn đầu vào gồm feed IOC, tri thức ATT&CK và lỗ hổng công khai, báo cáo Việt/Anh, hồ sơ tài sản và yêu cầu người dùng. Bảng 3.1 phân loại theo mức tin cậy.

| Nhóm đầu vào | Dữ liệu cần lưu | Rủi ro và biện pháp thiết kế |
|---|---|---|
| Feed IOC có cấu trúc | Giá trị, loại, nguồn, thời điểm, nhãn chia sẻ, tham chiếu. | Kiểm schema, chuẩn hóa, khử trùng lặp, chính sách riêng cho mỗi nguồn. |
| Báo cáo và bản tin | URL hoặc định danh tài liệu, ngôn ngữ, văn bản, hash, TLP và bằng chứng. | Kiểm quyền sử dụng, giới hạn tải/parser, chống prompt injection, tạo bản nháp. |
| ATT&CK, CVE, KEV, EPSS | Phiên bản/snapshot, thời điểm cập nhật, dữ liệu tham chiếu. | Không trộn tri thức tham chiếu với bằng chứng quan sát; chỉ sử dụng phiên bản đã xác định. |
| Hồ sơ tài sản | Domain, dải IP, nhà cung cấp/sản phẩm/phiên bản, metadata nghiệp vụ. | Kiểm quyền, chuẩn hóa, giới hạn công bố, lưu lịch sử chỉnh sửa. |
| Yêu cầu người dùng | Chủ thể, quyền, thao tác, đối tượng, tham số, phiên bản. | Xác thực phía máy chủ, kiểm quyền và TLP, ghi audit đối với thao tác nhạy cảm. |

*Bảng 3.1 — Phân loại đầu vào và ranh giới kiểm soát.*

Đầu ra gồm IOC chuẩn hóa, điểm và giải thích, bản nháp có provenance, kết quả tra cứu, cảnh báo CVE theo tài sản, quyết định duyệt và dữ liệu xuất được phép.

Theo B01 [E1], F01–F08 là MVP; F09–F10 bổ sung extractor và nguồn Việt Nam; F11 là tài sản/lỗ hổng; F14 là trợ lý Hermes; F15 được hiện thực bằng báo cáo tuần của F21; F18–F22 là các mở rộng sau MVP (mục 3.13). Để ưu tiên phần đánh giá, nhóm cắt khỏi phạm vi bản đồ án các chức năng F12 (đối chiếu IOC với log Wazuh), F13 (giám sát typosquatting), F16 (giám sát lộ lọt thông tin xác thực), F17 (phản ứng nhanh khi có lỗ hổng mới) và phần còn lại của F18 ngoài F19–F22; các chức năng này được trình bày ở phần Hướng phát triển. Không tự động chặn.

### 3.1.3. Nguyên tắc phân rã chức năng

Phân tách chức năng theo trách nhiệm: nhập liệu, tri thức, nghiệp vụ, AI và điều phối; mỗi ranh giới có kiểm tra đầu vào, quyền và trạng thái.

Không để giao diện hoặc LLM tự quyết định dữ liệu nào được công bố hay hành động nào được thực hiện.

## 3.2. Yêu cầu chức năng và phi chức năng

### 3.2.1. Yêu cầu chức năng

Bảng 3.2 tổng hợp các yêu cầu từ B01, F01–F08, W00–W05, X01 và A01 [E1], [E9]–[E12]. Mã F09–F15 được giữ theo đề cương, trừ F12 và F13 đã cắt khỏi phạm vi; mã X01, Wxx và A01 là mã đặc tả chi tiết, không phải các tính năng độc lập cần đếm hai lần.

| Mã | Yêu cầu nghiệp vụ | Đầu ra/tiêu chí chấp nhận dự kiến | Đặc tả |
|---|---|---|---|
| F01 | Thu thập dữ liệu định kỳ từ nguồn được phép. | Ít nhất 5 feed IOC thật; nguồn, TLP, tham chiếu, tình trạng chạy và thời gian cập nhật. | F01 |
| F02 | Chuẩn hóa và khử trùng IOC. | Cùng loại/giá trị chuẩn hóa chỉ có một thực thể tương ứng; giữ nhiều nguồn, chạy lại không nhân bản. | F02 |
| F03 | Làm giàu IOC theo nhu cầu. | Ít nhất 1 nguồn enrichment thật theo B01; có provenance, cache và giới hạn truy vấn. | F03, W02 |
| F04 | Tính điểm ưu tiên, decay, allowlist. | Điểm 0–100, thành phần giải thích; allowlist điểm 0 và không xuất; cập nhật có lịch. | F04 |
| F05 | Tra cứu IOC đơn lẻ và theo lô. | Hiển thị trạng thái tìm thấy/không có dữ liệu, loại, điểm, nguồn, liên hệ tài sản; kiểm quyền/TLP. | F05, W02, API |
| F06 | Tổng hợp tình hình cho analyst và lãnh đạo. | Dashboard có thời gian, tình trạng nguồn, xu hướng, việc cần chú ý; lỗi từng panel phân biệt với dữ liệu rỗng. | F06, W01 |
| F07 | Phổ biến dữ liệu đã được phép cho công cụ phòng thủ. | TXT/CSV và TAXII 2.1; lọc quyền, TLP, allowlist, trạng thái duyệt. Không tự chặn. | F07, W05 |
| F08 | Phân quyền và kiểm soát TLP. | Người dùng chỉ thấy/thực hiện đúng quyền; kiểm phía backend, audit, từ chối mặc định. | F08, W00, API |
| F09 | Trích xuất IOC/TTP từ báo cáo. | Bản nháp có bằng chứng, nguồn, ngôn ngữ, cảnh báo; so sánh C1–C4, người duyệt trước nhập kho. | X01, W05 |
| F10 | Tiếp nhận nguồn cảnh báo Việt Nam. | Ít nhất một nguồn thật được phép; URL/nguồn, thời gian, hash, TLP và xử lý nhập lặp. | B01, X01 |
| F11 | Hồ sơ tài sản và CVE liên quan. | Quản lý domain, IP, công nghệ; ưu tiên KEV/EPSS/CVSS, ghi trạng thái và lịch sử; không tự kết luận phiên bản ảnh hưởng. | W03, W04 |
| F14 | Trợ lý Hermes qua MCP và Telegram. | Tra cứu, bản tin, đề xuất; mọi yêu cầu nhạy cảm qua duyệt hoặc bị từ chối. | A01, W05 |
| F15 | Báo cáo định kỳ. | Bản tin tóm tắt qua trợ lý (F14); báo cáo tuần HTML gửi sau khi duyệt theo F21, PDF in từ trình duyệt. | B01, A01, F21 |

*Bảng 3.2 — Yêu cầu chức năng và ánh xạ đặc tả.*

F01–F02 cung cấp dữ liệu cho F03–F07; F08 là yêu cầu xuyên suốt. Các tính năng bổ sung tái sử dụng hợp đồng API và quy trình duyệt.

B01 ưu tiên ít nhất năm feed IOC và một nguồn enrichment thực; ATT&CK, NVD, KEV và EPSS là dữ liệu ngữ cảnh, không tính thành feed IOC.

### 3.2.2. Yêu cầu phi chức năng

Yêu cầu phi chức năng chỉ có ý nghĩa khi gắn với điều kiện kiểm tra. Các ngưỡng trong bảng là mục tiêu thiết kế, chưa phải kết quả đo. Những trường hợp không có đủ dữ liệu phải trả thông báo phù hợp thay vì tạo số đo ước tính.

| Mã | Thuộc tính | Tiêu chí dự kiến và điều kiện kiểm chứng |
|---|---|---|
| N01 | Hiệu năng đọc IOC | Với kho thử tải đến 100.000 IOC tổng hợp, p95 tra cứu dưới 1 giây; ghi rõ cấu hình máy, đồng thời, cache, số mẫu và lỗi. |
| N02 | Hiệu năng giao diện | W01 tải dưới 2 giây khi có cache; W02 tra tối đa 50 dòng dưới 3 giây theo đặc tả; kiểm cả chế độ chưa có cache và lỗi phụ thuộc. |
| N03 | Xử lý extractor | C3 mục tiêu dưới 30 giây/báo cáo theo X01; ghi kích thước tài liệu, model, retry, token và tỷ lệ thất bại, không chỉ mẫu thuận lợi. |
| N04 | Tài nguyên | Ubuntu i3/16 GB RAM; giới hạn và đo từng container; F01 đề xuất tối đa 256 MB/connector và tối thiểu 2 GB RAM trống, cần đo và điều chỉnh theo phiên bản. |
| N05 | Độ ổn định | Theo dõi 7 ngày; ghi lần thu nhận thành công/lỗi, độ trễ dữ liệu, số bản ghi, RAM/disk; riêng scorer mục tiêu chạy mỗi lượt dưới 5 phút trong ba ngày. |
| N06 | An toàn và riêng tư | JWT/role phía backend, TLP, bí mật ngoài Git, kiểm Origin, đầu vào có giới hạn, từ chối vượt quyền; không gửi dữ liệu hạn chế tới cloud. |
| N07 | Tính nhất quán | Cập nhật trạng thái và audit nguyên tử; kiểm phiên bản chống ghi đè đồng thời; retry nhập liệu không tạo bản ghi trùng theo hợp đồng. |
| N08 | Khả dụng | Tiếng Việt, giải thích thuật ngữ, dùng bàn phím, nhãn chữ đi kèm màu, mục tiêu WCAG AA, màn từ 360 đến 1920 px. |
| N09 | Quan sát và phục hồi | Có thời gian cập nhật, lỗi nguồn, log có mã tương quan; không ghi secret/nguồn nhạy cảm không cần thiết; kế hoạch backup và khôi phục. |
| N10 | Bảo trì/tái lập | Ghim phiên bản môi trường, contract, migration và test; lưu ADR, artifact, provenance; tách fixture khỏi nguồn thật. |

*Bảng 3.3 — Yêu cầu phi chức năng và cách kiểm chứng dự kiến [E1], [E3], [E9]–[E12].*

Độ trễ cần đo theo tải, cache và tình trạng nguồn; không coi phản hồi từ fixture là số đo tích hợp thực.

Khi không bảo đảm nhất quán tức thời, hiển thị trạng thái pending/lỗi và cho phép đối soát thay vì báo thành công giả.

## 3.3. Tác nhân và các ca sử dụng

### 3.3.1. Xác định tác nhân

Tác nhân gồm người dùng theo vai trò và dịch vụ với quyền giới hạn; danh tính dịch vụ không thay thế danh tính người duyệt.

| Tác nhân | Nhu cầu chính | Giới hạn trách nhiệm |
|---|---|---|
| Lãnh đạo (Leadership) | Xem tình hình, CVE ưu tiên và bản tin tổng hợp. | Chỉ đọc projection rút gọn, không xem dữ liệu chi tiết không cần thiết. |
| Nhân viên IT | Tra IOC, quản lý tài sản, ghi nhận xử lý CVE, đề xuất hành động. | Phạm vi TLP được phép; không duyệt nháp/đề xuất. |
| Analyst | Phân tích nguồn, đối chiếu bằng chứng, duyệt, đánh dấu báo nhầm. | Có quyền phù hợp nhưng không tự approve đề xuất của mình; vẫn chịu TLP. |
| Admin | Quản lý danh tính, cấu hình, khóa và chính sách. | Không mặc nhiên được bỏ qua kiểm quyền hoặc TLP. |
| Connector/Scorer | Thu nhận, chuẩn hóa, cập nhật dữ liệu theo lịch và chính sách. | Chỉ có quyền dịch vụ tối thiểu; không duyệt nội dung AI. |
| Hermes/agent | Đọc dữ liệu, tạo nháp/đề xuất, gửi bản tin được phép. | Không có quyền duyệt, chặn, xuất nhạy cảm, xóa, đổi cấu hình. |
| Nguồn dữ liệu | Cung cấp IOC, tri thức, báo cáo hoặc dữ liệu làm giàu. | Là nguồn đầu vào không tin cậy mặc định; không được cấp quyền điều khiển. |
| Consumer phòng thủ | Nhận danh sách/bộ sưu tập đã được phép. | Tài khoản xuất theo mục đích; không đọc toàn bộ kho hoặc quyết định duyệt. |

*Bảng 3.4 — Tác nhân và vai trò trong hệ thống.*

[HÌNH: Hình 3.1 — Sơ đồ use case tổng quát; tác nhân nằm ngoài khung Phong Hỏa. Biểu diễn riêng luồng đọc, đề xuất và duyệt. Sơ đồ Mermaid sau là gợi ý vẽ, không phải UML đã hoàn thiện.]

~~~mermaid
flowchart LR
  L[Lãnh đạo]
  I[Nhân viên IT]
  A[Analyst]
  D[Admin]
  B[Hermes]
  N[Nguồn tin]
  K[Consumer phòng thủ]
  subgraph PH[Phong Hỏa]
    U1([Xem tổng quan])
    U2([Tra cứu IOC])
    U3([Quản lý tài sản])
    U4([Xem và theo dõi CVE])
    U5([Tiếp nhận báo cáo / tạo nháp])
    U6([Đề xuất hành động])
    U7([Duyệt hoặc từ chối])
    U8([Phổ biến dữ liệu được duyệt])
    U9([Quản trị và audit])
    U10([Thu nhận và chuẩn hóa])
  end
  L --> U1 & U4
  I --> U2 & U3 & U4 & U6
  A --> U2 & U5 & U7 & U6
  D --> U9 & U7
  B --> U1 & U2 & U5 & U6
  N --> U10
  U5 -. cần người duyệt .-> U7
  U6 -. cần người duyệt .-> U7
  U7 -. kiểm chính sách .-> U8
  K --> U8
~~~

### 3.3.2. Danh mục ca sử dụng

| Mã UC | Tên ca sử dụng | Tác nhân chính | Điều kiện và kết quả |
|---|---|---|---|
| UC01 | Thu nhận và cập nhật feed | Connector | Nguồn được cấu hình hợp lệ; nhập đối tượng có provenance hoặc ghi lỗi. |
| UC02 | Tra cứu IOC | IT, Analyst | Xác thực, đầu vào hợp lệ; trả dữ liệu được phép, trạng thái thiếu dữ liệu hoặc lỗi. |
| UC03 | Làm giàu/đánh giá IOC | IT, Analyst, Scorer | Đúng quyền và TLP; bổ sung dữ liệu có nguồn, tính điểm và lời giải thích. |
| UC04 | Xem tổng quan | Lãnh đạo, IT, Analyst | Trả tổng hợp theo quyền, thời điểm và tình trạng nguồn. |
| UC05 | Quản lý tài sản | IT, Analyst, Admin | Dữ liệu hợp lệ; thêm/sửa/xóa mềm kèm audit và phiên bản. |
| UC06 | Xem CVE liên quan và cập nhật trạng thái | IT, Analyst; Lãnh đạo chỉ đọc | Ghép nhà cung cấp/sản phẩm; trạng thái được ghi theo quan hệ tài sản–CVE. |
| UC07 | Nạp báo cáo và tạo bản nháp | Analyst, connector Việt Nam, agent | Nguồn hợp lệ; xử lý theo TLP, tạo nháp có bằng chứng/cảnh báo. |
| UC08 | Xem và duyệt bản nháp | Analyst, Admin | Chủ thể khác người tạo khi approve; lưu lựa chọn, quyết định và audit. |
| UC09 | Đề xuất và duyệt hành động | IT, Analyst, agent; Analyst/Admin duyệt | Tạo pending; kiểm quyền, hết hạn, chống tự duyệt; không thực thi trước duyệt. |
| UC10 | Xuất dữ liệu CTI | Người/consumer được cấp quyền | Chỉ tập hợp được phép, không allowlist; ghi thời gian, nguồn và chính sách. |
| UC11 | Hỏi đáp, nhận bản tin | Người dùng Telegram được phép | Trợ lý đọc qua MCP; trả nguồn, độ mới, hoặc đề xuất chờ duyệt. |
| UC12 | Quản trị và rà nhật ký | Admin, Analyst theo quyền | Quản lý danh tính/chính sách và truy vết thao tác; không công bố secret. |

*Bảng 3.5 — Danh mục ca sử dụng.*

### 3.3.3. Ca sử dụng UC02 — Tra cứu IOC

**Tiền điều kiện:** người dùng được xác thực, có quyền tra cứu; IOC được nhập hợp lệ.

Luồng chính gồm các bước:

1. Portal gửi IOC đến API; API kiểm danh tính, quyền, kiểu và kích thước đầu vào.
2. Chuẩn hóa, truy vấn lớp CTI, kiểm allowlist và tính điểm theo dữ liệu hiện có.
3. Trả kết quả, provenance, giải thích điểm và trạng thái thiếu dữ liệu.

Ngoại lệ: IOC sai định dạng trả 422; không tìm thấy trong phạm vi được phép trả not_found; lỗi nguồn trả trạng thái không khả dụng. Không đồng nhất lỗi với IOC sạch.

### 3.3.4. Ca sử dụng UC06 — Xác định CVE cần xem xét

**Tiền điều kiện:** công nghệ đã khai báo; snapshot CVE hợp lệ. Backend đối chiếu vendor/product, xếp ưu tiên KEV/EPSS/CVSS; người dùng xác minh phiên bản và có thể cập nhật trạng thái theo quyền.

Ngoại lệ: không khớp trả danh sách rỗng có nguồn/thời điểm; thiếu phiên bản hoặc lỗi dữ liệu yêu cầu xác minh, không khẳng định tài sản không có CVE.

### 3.3.5. Ca sử dụng UC07 và UC08 — Từ báo cáo đến quyết định duyệt

**Tiền điều kiện:** báo cáo được phép tiếp nhận, người tạo có danh tính hợp lệ. Extractor giữ snapshot/evidence, chuẩn hóa ứng viên; W05 cho người có quyền lựa chọn, duyệt hoặc từ chối.

Ngoại lệ: hạn chế TLP, parser lỗi, evidence sai, lựa chọn rỗng, xung đột phiên bản hoặc thiếu quyền thì xử lý theo chính sách và không xuất trái phép.

[HÌNH: Hình 3.2 — Sơ đồ trình tự UC07–UC08, từ tiếp nhận văn bản tới quyết định của analyst; phần nhập OpenCTI dùng nét đứt để chỉ bước tích hợp dự kiến.]

~~~mermaid
sequenceDiagram
  actor U as Người tiếp nhận
  participant X as Extractor
  participant Q as Kho bản nháp
  actor A as Analyst
  participant P as Portal API
  participant O as OpenCTI (dự kiến)
  U->>X: Báo cáo và metadata nguồn
  X->>X: Parser, TLP, trích xuất, kiểm bằng chứng
  X->>Q: Payload pending và provenance
  A->>P: Đọc bản nháp theo quyền
  P->>Q: Lấy dữ liệu và version
  Q-->>P: Payload, review, selection
  P-->>A: Bằng chứng và cảnh báo
  A->>P: Lưu lựa chọn / quyết định
  P->>Q: Kiểm quyền, version, audit
  Q-->>P: Quyết định cục bộ
  P-->>A: Đã duyệt cục bộ hoặc từ chối
  P-->>O: Sau cổng xuất/nhập được phép
~~~

### 3.3.6. Ca sử dụng UC09 và UC11 — Trợ lý đề xuất, con người quyết định

Người dùng Telegram gửi yêu cầu tới Hermes. Agent kiểm danh tính, phân loại tác vụ, gọi công cụ được phép và trả kết quả có nguồn; yêu cầu nhạy cảm chuyển thành đề xuất.

Chat không được bỏ qua RBAC, quy trình duyệt hoặc TLP; agent không tự chặn IOC hay công bố bản nháp.

## 3.4. Kiến trúc tổng thể

### 3.4.1. Lựa chọn kiểu kiến trúc

ADR 0001 [E3] chọn OpenCTI làm lõi tri thức STIX; Phong Hỏa bổ sung nghiệp vụ SME, xử lý báo cáo và điều phối có kiểm soát.

Kiến trúc mô-đun cho phép thay adapter thật bằng fixture để kiểm thử hợp đồng nghiệp vụ. Việc thay thế phải được đánh dấu rõ.

### 3.4.2. Phân lớp và trách nhiệm thành phần

| Lớp/thành phần | Trách nhiệm | Biên giao tiếp dự kiến |
|---|---|---|
| Nguồn quốc tế và tri thức tham chiếu | Feed IOC, ATT&CK, CVE/KEV, EPSS; không phải mọi nguồn đều là feed IOC. | Connector có sẵn hoặc adapter được phép. |
| OpenCTI (lõi tích hợp) | Kho tri thức, đồ thị thực thể/quan hệ STIX 2.1, API GraphQL, TAXII. | pycti/GraphQL; connector/worker; collection được cấu hình. |
| 1. Connector nguồn Việt Nam | Tiếp nhận bản tin/báo cáo, lưu xuất xứ, lọc quyền, chuyển nội dung đến extractor. | Envelope tài liệu chuẩn hóa; không ghi trực tiếp kết quả AI. |
| 2. AI extractor | Nhận TXT/PDF/URL hợp lệ, trích IOC/TTP, kiểm bằng chứng, sinh pending. | Input báo cáo, metadata; output bản nháp; không cấp tool ghi. |
| 3. Hermes + MCP | Hỏi đáp, bản tin, theo dõi sự kiện và đề xuất theo quyền. | Telegram ⇄ Hermes ⇄ MCP ⇄ portal API. |
| 4. Portal SME | Giao diện tiếng Việt, tra cứu, tài sản, CVE, hàng đợi duyệt, audit; API thực thi chính sách. | Next.js ⇄ FastAPI ⇄ OpenCTI/SQLite; cổng danh tính. |
| Tiện ích dùng chung | Chuẩn hóa, làm giàu, chấm điểm, allowlist, kiểm soát xuất. | Thư viện lõi và adapter/tiến trình theo lịch; không phải đóng góp thứ năm độc lập. |

*Bảng 3.6 — Phân lớp kiến trúc và trách nhiệm.*

[HÌNH: Hình 3.3 — Kiến trúc tổng thể đề xuất Phong Hỏa. Tô rõ OpenCTI là lõi tích hợp và bốn thành phần nhóm tự phát triển; khung nét đứt cho biên triển khai chưa nghiệm thu. Các đường xuất chỉ nối tới cổng chính sách/duyệt.]

~~~mermaid
flowchart LR
  F[Nguồn IOC quốc tế]
  K[ATT&CK / CVE / KEV / EPSS]
  VN[Nguồn báo cáo Việt Nam]
  R[Báo cáo Analyst cung cấp]
  subgraph PH[Phong Hỏa - kiến trúc dự kiến]
    C[Connector feed]
    V[1. Connector Việt Nam]
    X[2. AI extractor]
    O[(OpenCTI - lõi STIX 2.1)]
    S[Enrichment / scoring]
    subgraph P[4. Portal SME]
      W[Next.js]
      API[FastAPI - quyền và TLP]
      DB[(SQLite nghiệp vụ)]
      Q{{W05 - người duyệt}}
    end
    subgraph H[3. Hermes]
      M[MCP server]
      B[Hermes Agent]
    end
    E[Cổng xuất được phép]
  end
  F --> C --> O
  K --> C
  VN --> V --> X
  R --> X --> DB --> Q
  Q -->|duyệt và kiểm chính sách| O
  O <--> S
  O <--> API
  API <--> DB
  W <--> API
  B <--> M <--> API
  O --> E
  Q -->|phê duyệt phạm vi xuất| E
  U[Người dùng] -->|HTTPS qua Access dự kiến| W
  T[Telegram] <--> B
  E --> Z[TAXII / TXT / CSV]
~~~

### 3.4.3. Kiến trúc triển khai vật lý dự kiến

Máy lab được mô tả trong B01 và ADR 0001 là Ubuntu, CPU i3 và RAM 16 GB. OpenCTI dự kiến chạy bằng Docker Compose với một worker ban đầu, các dịch vụ phụ thuộc theo phiên bản được chọn: bộ tìm kiếm Elasticsearch/OpenSearch, Redis, RabbitMQ và kho đối tượng tương thích S3 [4], [E1], [E3]. Thành phần cụ thể và các mức RAM cần xác nhận từ tài liệu của phiên bản cuối. Trong giai đoạn thử nghiệm, OpenCTI 7.261124.0 cùng một worker đã chạy bằng Docker Compose trong WSL Ubuntu 24.04, chỉ mở cổng trên địa chỉ loopback (mục 4.9); độ ổn định nhiều ngày và mức RAM trên máy i3/16 GB vẫn cần đo.

Portal web/API giao tiếp qua HTTPS; dịch vụ nội bộ chỉ mở cổng cần thiết. Cloudflare Access dự kiến bảo vệ truy cập từ xa, không thay kiểm quyền tại API.

Dự trù tài nguyên cho dữ liệu, log và sao lưu; chưa có phép đo thực để xác nhận sizing.

[HÌNH: Hình 3.4 — Sơ đồ deployment dự kiến, phân biệt cổng Internet có xác thực (chưa triển khai), mạng dịch vụ nội bộ, máy lab Ubuntu và máy phát triển/kiểm thử riêng.]

~~~mermaid
flowchart TB
  U[Trình duyệt SME]
  T[Telegram]
  CF[HTTPS / Cloudflare Access - dự kiến]
  subgraph HOST[Ubuntu lab i3 / 16 GB - dự kiến]
    subgraph APP[Mạng ứng dụng]
      WEB[Next.js]
      API[FastAPI]
      DB[(SQLite)]
      X[Extractor / importer]
      M[MCP]
      H[Hermes - user riêng]
    end
    subgraph CTI[Mạng kho tri thức]
      O[OpenCTI + worker]
      ES[(Search engine)]
      RED[(Redis)]
      MQ[(RabbitMQ)]
      S3[(Object storage)]
      C[Connector / scorer]
    end
    WEB --> API
    API --> DB
    X --> DB
    API --> O
    H --> M --> API
    O --> ES & RED & MQ & S3
    C --> O
  end
  U --> CF --> WEB
  T <--> H
  DEV[Máy phát triển và kiểm thử] -. kiểm thử được phép .-> API
~~~

### 3.4.4. Ba luồng dữ liệu chính và vòng phản hồi

Ba luồng theo [E13]: thu nhận/enrichment IOC, trích xuất/duyệt báo cáo, truy vấn/đề xuất qua portal hoặc Hermes.

| Luồng | Diễn biến | Điểm kiểm soát |
|---|---|---|
| A — Feed tự động | Nguồn → connector → chuẩn hóa/dedup → OpenCTI → làm giàu/chấm điểm → đọc hoặc xuất được phép. | Điều khoản, TLP, source ID, ID canonical, lỗi nguồn, allowlist, quyền xuất. |
| B — Báo cáo | Connector Việt Nam/tải lên → parser → extractor → kiểm bằng chứng → SQLite pending → W05 → xuất/nhập đã duyệt. | Quyền nội dung, TLP, prompt injection, schema, lựa chọn và audit, đối soát OpenCTI. |
| C — Trợ lý | Người dùng hoặc lịch → Hermes → MCP → API đọc → trả lời/tạo đề xuất → W05. | Danh tính, tool scope, TLP, giới hạn nhịp gọi, không tự duyệt/ghi. |
| Phản hồi | Analyst xác minh báo nhầm, IT cập nhật tài sản/trạng thái → backend/audit → cập nhật điểm hoặc ngữ cảnh. | Không ghi đè dữ liệu nguồn, quyền và version; giữ lịch sử để phân tích. |

*Bảng 3.7 — Luồng dữ liệu và ranh giới kiểm soát.*

Luồng A có thể lên lịch tham chiếu mỗi 30 phút, scorer mỗi giờ, nhưng chu kỳ từng feed phụ thuộc điều khoản nguồn. Luồng B được kích hoạt theo lịch connector hoặc yêu cầu người dùng, giới hạn tài nguyên theo tài liệu. Luồng C dự kiến kiểm tra định kỳ 15 phút và bản tin buổi sáng; nếu không có dữ liệu mới hoặc nguồn hỏng, bot báo tình trạng thay vì suy diễn. Các mức thời gian này là thiết kế, không phải bằng chứng chạy thật.

Ví dụ hoadon.example đi qua nguồn, chuẩn hóa, kiểm trùng, tính điểm và tra cứu. Nếu chỉ xuất hiện trong báo cáo chưa duyệt, IOC vẫn là ứng viên.

## 3.5. Thiết kế lõi CTI, thu nhận và xử lý IOC

### 3.5.1. OpenCTI và mô hình tích hợp

OpenCTI là nguồn thẩm quyền CTI đã nhập; SQLite giữ dữ liệu nghiệp vụ, bản nháp, lựa chọn, audit và trạng thái CVE theo tài sản.

Tận dụng connector, worker và GraphQL của OpenCTI [4], [E3]; mỗi nguồn có định danh, TLP, thời điểm và provenance. TAXII cho thiết bị phòng thủ do portal cung cấp để áp được allowlist và tài sản của doanh nghiệp (mục 3.5.5).

Feed cấu trúc được nhập theo chính sách nguồn; báo cáo văn bản đi qua extractor và duyệt. Quyền nhập nguồn không đồng nghĩa quyền phổ biến.

### 3.5.2. Nguồn dữ liệu và F01

| Nguồn ứng viên | Vai trò thiết kế | Kết quả lựa chọn tại 23/12/2026 |
|---|---|---|
| AlienVault OTX | Feed IOC và ngữ cảnh theo nguồn. | Cần khóa API; chờ nhóm đăng ký. |
| URLhaus | IOC URL liên quan mã độc. | Đã có connector; đang tắt, chờ nhóm duyệt điều khoản truy cập tự động. |
| ThreatFox | Chỉ báo IOC liên quan mối đe dọa. | Đã có connector, lịch 60 phút, cần Auth-Key; đã chạy trên lab, chỉ dùng trong lab theo điều khoản. |
| Feodo Tracker | Feed IOC IP máy chủ điều khiển botnet. | Đã có connector tự viết, chạy theo lịch 30 phút; CC0, không cần khóa. |
| OpenPhish hoặc MISP feed | Feed IOC bổ sung để đạt phạm vi tối thiểu. | Chọn feed MISP công khai của CERT-FR; đã có connector, lịch 6 giờ; không chạy instance MISP riêng. |
| MITRE ATT&CK | Catalog chiến thuật/kỹ thuật. | Ghim release, hash và điều kiện sử dụng; không tính feed IOC. |
| NVD, CISA KEV, EPSS | Dữ liệu CVE, khai thác đã biết, ưu tiên lỗ hổng. | Ghi snapshot, phiên bản, ngày và nguồn; không tính feed IOC. |
| NCSC/VNCERT hoặc blog Việt Nam | Báo cáo phi cấu trúc tiếng Việt. | Nguồn ứng viên; phải xác minh quyền đọc/lưu/chia sẻ. |

*Bảng 3.8 — Danh mục nguồn dự kiến, tổng hợp từ B01 và F01 [E1], [E9].*

Cấu hình nguồn gồm định danh, địa chỉ/API, lịch, giới hạn truy vấn, adapter, TLP, credential reference và trạng thái. Không lưu secret trong mã/log.

Giữ checkpoint theo nguồn, chỉ tiến sau xử lý thành công; retry giới hạn, log số lượng/lỗi/thời gian và bảo đảm nhập lặp an toàn.

Bảng 3.8 là nguồn ứng viên. Tới 23/12/2026, connector MITRE ATT&CK và CISA KEV đã chạy trên lab; bốn feed IOC Feodo Tracker, CERT-FR, IPsum và ThreatFox đã có connector, được bộ lập lịch chung chạy theo chu kỳ riêng và đã chạy live (mục 4.3.4, 4.11.7). URLhaus và OTX được bật khi nhóm duyệt điều khoản hoặc đăng ký tài khoản.

### 3.5.3. Chuẩn hóa, khử trùng lặp và lưu nguồn (F02)

Chuẩn hóa tạo một giá trị canonical dùng cho so khớp, không làm mất bản gốc dùng để giải thích. Với domain, cách viết hoa hoặc dấu chấm cuối không nên tạo thực thể khác nhau; với URL, scheme, hostname, port, đường dẫn và query có ý nghĩa riêng; không thể tùy ý viết thường cả URL hoặc bỏ path. IP được kiểm bằng kiểu địa chỉ phù hợp; hash được nhận dạng theo thuật toán và độ dài. Dạng refang là việc khôi phục biểu diễn dùng trong máy từ dạng hiển thị đã vô hiệu hóa liên kết; giá trị xuất hay gọi API phải được kiểm lại, không tự động mở đường dẫn.

Quy trình F02, đã hiện thực trong core/phonghoa_core/dedup.py (mục 4.3.4):

1. Nhận bản ghi kèm nguồn và thời gian; xác thực kiểu/định dạng, ghi lý do nếu không hợp lệ.
2. Chuẩn hóa bằng thư viện phonghoa_core; tạo khóa nội bộ theo cặp (loại IOC, giá trị canonical), giữ biểu diễn gốc và tham chiếu.
3. Đối chiếu khóa với thực thể đã biết; với SCO STIX có thuộc tính đóng góp ID, tạo UUIDv5 xác định theo quy tắc chuẩn [6]. Với Indicator gộp từ feed, ID là UUIDv5 tính trên pattern theo cùng cách của thư viện pycti, để OpenCTI tự gộp khi nhập lặp.
4. Nếu thực thể đã tồn tại, gắn thêm sự kiện/nguồn hợp lệ hoặc cập nhật lần quan sát theo ý nghĩa thời gian; không xóa nguồn cũ. Nếu mới, tạo đối tượng và liên kết provenance.
5. Khi tổng hợp nhiều nguồn, một nguồn báo nhiều lần chỉ tính là một nguồn; thời điểm thấy đầu là sớm nhất, thấy cuối là muộn nhất; TLP lấy mức chặt nhất. Các feed sao chép cùng xuất xứ không nên làm tăng n; quy tắc nhận diện nguồn trùng xuất xứ chưa được hiện thực.

hoadon[.]example, HOADON.EXAMPLE. và hoadon.example có thể quy về một domain canonical; giữ riêng provenance từng nguồn.

Một IOC có nhiều chứng cứ. Trùng định danh không đồng nghĩa trùng thời gian, TLP hoặc độ tin cậy.

### 3.5.4. Làm giàu và chấm điểm (F03–F04)

Enrichment bổ sung ASN, đăng ký domain, danh tiếng hoặc dữ liệu tương đương; mỗi thuộc tính có nguồn, thời điểm và trạng thái lỗi. Cache và rate limit giảm gọi thừa. Thiết kế đã hiện thực gồm năm provider (WHOIS/RDAP, GeoIP/ASN, VirusTotal, AbuseIPDB, Shodan), chỉ gọi khi người dùng yêu cầu, chặn gửi IOC TLP:AMBER/RED ra ngoài, cache 24 giờ và hạn mức theo từng provider (mục 4.2.3). VirusTotal (từ 3 engine báo độc hại) và AbuseIPDB (điểm lạm dụng từ 75) được tính như một nguồn xác nhận độ tin cậy Admiralty C; RDAP, GeoIP và Shodan chỉ là ngữ cảnh.

Công thức hiện có trong mã nguồn core/phonghoa_core/scoring.py [E5], được đọc tại thời điểm lập chương, là:

S(x) = round(min(100, 100 × R × (1 − exp(−0,7 × n)) × exp(−λ × d) × (1 + 0,3 × a)))

Trong đó R thuộc [0,1] là độ tin cậy được cung cấp cho nguồn, n là số xác nhận độc lập, d là số ngày từ lần thấy cuối, λ là hệ số suy giảm theo loại và a bằng 1 khi có liên hệ tài sản, bằng 0 nếu không. Khi thuộc allowlist hoặc n = 0, hàm trả điểm 0 với lý do riêng. Hàm làm tròn kết quả cuối và trả các thành phần đã làm tròn để hiển thị. Công thức và tham số là lựa chọn heuristic của nhóm, không phải xác suất và chưa được hiệu chỉnh trên dữ liệu thật.

| Tham số trong lõi hiện có | Giá trị | Ý nghĩa |
|---|---|---|
| Ánh xạ R theo A/B/C/D/E/F | 0,95 / 0,8 / 0,6 / 0,4 / 0,2 / 0,5 | Thang nội bộ tham khảo Admiralty; F là chưa đánh giá được, không phải mức thấp nhất. |
| Tốc độ xác nhận | 0,7 | Hệ số 1 − exp(−0,7n) tăng dần và bão hòa. |
| λ của IPv4/IPv6 | 0,05/ngày | Điểm giảm nhanh hơn khi dữ liệu IP cũ. |
| λ của URL | 0,04/ngày | Phản ánh tính biến động của URL. |
| λ của domain/email | 0,02/ngày | Suy giảm chậm hơn IP. |
| λ của MD5/SHA-1/SHA-256 | 0,002/ngày | Hash nội dung có tính ổn định hơn địa chỉ mạng. |
| Hệ số liên quan tài sản | 1,30 hoặc 1,00 | Tăng ưu tiên xem xét, không xác nhận sự cố. |
| Phạt báo nhầm | Giảm R 0,02/lần, sàn 0,1 | Hàm penalize_false_positive có mã nhưng chưa được luồng nào gọi; chính sách nguồn cần người có quyền xác nhận. |

*Bảng 3.9 — Tham số scoring được đối chiếu trong lõi cục bộ [E5].*

Ví dụ khi n bằng 0, kết quả điểm 0 vì không có xác nhận, khác với điểm 0 vì allowlist. Khi R, n và liên quan tài sản giữ nguyên, d tăng làm điểm giảm theo hàm mũ. Tăng nhiều lần n cho lợi ích giảm dần thay vì tăng tuyến tính. Tuy vậy, phần lõi nhận R, n, d và a từ caller; chưa chứng minh được rằng dữ liệu đầu vào được tính đúng từ OpenCTI thật. Khi gộp nhiều nguồn, mô-đun gộp liên nguồn lấy R là trung bình độ tin cậy các nguồn và n là số nguồn khác nhau; Feodo Tracker và CERT-FR được gán mức Admiralty B. Tiêu chuẩn nhận diện nguồn trùng xuất xứ, nơi lưu reliability để chỉnh theo thời gian và việc nối cơ chế phạt báo nhầm vào vòng phản hồi thực tế chưa được hiện thực. Không biến giá trị không biết thành n = 0 hoặc d = 0 mà không ghi trạng thái.

F04 dự kiến lưu/đọc điểm qua adapter OpenCTI. Công thức đã có trong lõi cục bộ; đồng bộ thực và hiệu chỉnh ngưỡng chưa kiểm chứng.

Allowlist là danh sách đối tượng không được đưa vào đầu ra chặn theo chính sách, chẳng hạn domain hạ tầng hợp pháp và IP DNS dùng chung. Lõi allowlist.py hiện so domain theo ranh giới nhãn (chính domain hoặc subdomain), so IP theo CIDR; với email so domain, với URL chỉ allowlist homepage không có query, không tự miễn toàn bộ path. Hash không thuộc allowlist dạng domain/IP. Hồ sơ domain và dải IP của doanh nghiệp bổ sung ngữ cảnh/allowlist theo hợp đồng W04 cục bộ; không biến mọi URL nằm trên domain đó thành an toàn. Mọi bản xuất phải kiểm lại allowlist hiện hành để phòng thay đổi sau khi duyệt. Việc loại khỏi bản xuất không xóa thông tin nguồn hoặc lịch sử IOC.

### 3.5.5. Thiết kế phổ biến dữ liệu (F07)

F07 xuất IOC đã chấm điểm cho thiết bị phòng thủ theo ba đường: blocklist TXT/CSV, luật Suricata/Sigma và TAXII 2.1 chỉ đọc. Mọi đường dùng chung một bộ lọc: chỉ TLP:CLEAR/GREEN, luôn áp allowlist và tài sản của chính doanh nghiệp, điểm từ ngưỡng 20–100 (mặc định 60); mỗi lần xuất ghi nhật ký và không trả dữ liệu khi không ghi được nhật ký. Nhóm tự viết TAXII trong portal thay vì dùng TAXII của OpenCTI vì TAXII của OpenCTI không áp được allowlist và tài sản của doanh nghiệp (mục 4.6.7). Export STIX ngoại tuyến từ bản nháp đã duyệt là lát cắt riêng của W05.

Khi xuất, kiểm quyền, TLP, trạng thái duyệt, tập lựa chọn và policy; ghi audit.

B01 loại tự động chặn khỏi phạm vi. Đối chiếu với Wazuh (F12) đã được cắt khỏi phạm vi bản đồ án.

## 3.6. Thiết kế thành phần 1 — Connector nguồn Việt Nam

### 3.6.1. Mục tiêu và hợp đồng tài liệu đầu vào

Connector Việt Nam dự kiến đọc RSS/HTML hoặc tài liệu nguồn công khai có điều khoản phù hợp; giữ văn bản, metadata, hash và provenance.

Envelope logic gồm source_id, URL/định danh bài, tiêu đề, thời điểm công bố nếu có, fetched_at, content_type, language, TLP, trạng thái quyền sử dụng, hash byte khi được lưu, hash văn bản canonical, phiên bản parser, cùng dữ liệu văn bản hoặc tham chiếu được phép. Đây là hợp đồng thiết kế cho connector online, không phải schema đã chạy của local ingest. Mỗi trường phân biệt dữ liệu khai báo và dữ liệu được hệ thống trực tiếp tính. Nếu nguồn chỉ cho lưu đường dẫn, không lưu toàn văn trái quyền hoặc gửi nội dung cho LLM; đưa bản ghi về trạng thái cần xác nhận phù hợp.

### 3.6.2. Luồng thu nhận, trích nội dung và xử lý lỗi

[HÌNH: Hình 3.5 — Pipeline connector Việt Nam; nhánh từ chối nguồn/quyền, nhánh nội dung trùng hoặc lỗi parser, đầu ra là envelope chuyển extractor chứ không vào thẳng OpenCTI.]

~~~mermaid
flowchart TD
  A[Lịch hoặc yêu cầu hợp lệ] --> B{Nguồn và quyền được phép?}
  B -->|Không| Z[Ghi trạng thái từ chối]
  B -->|Có| C[Nhận HTML / RSS / tài liệu có giới hạn]
  C --> D{Đọc và parse thành công?}
  D -->|Không| E[Ghi lỗi, backoff có giới hạn]
  D -->|Có| F[Giữ nội dung, metadata, hash và TLP]
  F --> G{Đã nhận cùng phiên bản?}
  G -->|Có| H[Không tạo nháp lặp]
  G -->|Không| I[Envelope pending xử lý]
  I --> J[AI extractor]
  J --> K[Hàng chờ W05]
~~~

HTML chỉ lấy nội dung cần thiết, bỏ script; giới hạn kích thước, thời gian và chuyển hướng. Tệp không hỗ trợ phải báo lỗi.

Chống lặp theo nguồn và định danh/hash; nội dung thay đổi tạo phiên bản mới, không ghi đè evidence của bản đã duyệt.

Nghiệm thu bằng nguồn Việt Nam thực, log tải/parse, chống trùng, provenance và luồng đến W05. Hiện connector MST và VSEC đã có mã và kiểm thử với fixture (mục 4.3), chưa chạy live.

## 3.7. Thiết kế thành phần 2 — AI extractor X01

### 3.7.1. Kiến trúc pipeline và bốn cấu hình

X01 trích xuất IOC/TTP có bằng chứng, tách parser, ứng viên, xác minh, ánh xạ ATT&CK và bản nháp.

| Cấu hình | Thành phần | Ý nghĩa và phạm vi |
|---|---|---|
| C1 | Regex/chuẩn hóa. | Baseline IOC; không mặc định hỗ trợ TTP. Có builder pending ngoại tuyến. |
| C2 | LLM thuần với schema. | Đối chứng không kiểm bằng chứng để đo lỗi trích xuất; chỉ dùng đánh giá cách ly, không là đường xuất vận hành. Adapter hiện dùng phản hồi giả lập. |
| C3 | Regex + LLM + đối chiếu. | Kiểm IOC theo văn bản, chuẩn hóa và hợp nhất; cấu hình lai đề xuất. Adapter giả lập ngoại tuyến có kiểm thử. |
| C4 | C3 + context ATT&CK được truy hồi. | Đo ảnh hưởng tri thức trước generation; hiện có retriever lexical, request/adapter fake_offline và evaluator, chưa có LLM/RAG thực nghiệm. |

*Bảng 3.10 — Cấu hình trích xuất và giới hạn hiện trạng.*

[HÌNH: Hình 3.6 — Sơ đồ X01; tách nhánh thí nghiệm C1–C4 khỏi nhánh nháp vận hành; mọi nhánh model đều đi qua cổng chính sách, model không có tool thay đổi hệ thống.]

~~~mermaid
flowchart TD
  R[Báo cáo + nguồn + TLP] --> P[Parser và snapshot]
  P --> S[Quét dấu hiệu injection]
  S --> C{Chính sách cho phép cloud?}
  P --> RX[Regex / normalize C1]
  C -->|Không| F[Regex cục bộ hoặc từ chối]
  C -->|Có| L[LLM schema C2/C3/C4]
  K[ATT&CK catalog đã ghim] --> Q[Truy hồi lexical C4]
  Q --> L
  RX --> G[Hợp nhất và grounding]
  L --> G
  F --> G
  G --> A[Audit mã và evidence; allowlist]
  A --> D[Nháp pending đủ điều kiện]
  A -. artifact so sánh .-> E[Evaluator ngoại tuyến]
  D --> W[W05 - người duyệt]
~~~

C2 là LLM thuần đối chứng, chỉ dùng đánh giá cách ly, không nối đường chưa kiểm tới xuất/nhập kho.

### 3.7.2. Nạp TXT/PDF và bảo toàn provenance

Lát cắt đã được chấp nhận tại ADR 0011 [E3] nhận TXT/PDF cục bộ. Parent đọc snapshot byte có giới hạn, tính hash, chuyển riêng PDF snapshot vào child process sử dụng pypdf. Parent kiểm thời gian, kích thước kết quả, schema và dựng văn bản canonical từ các trang. TXT giữ nguyên UTF-8 và xuống dòng theo hợp đồng ingest; PDF nối văn bản từng trang bằng dấu phân cách newline, form-feed, newline. Parser không làm OCR, không giải mã PDF hoặc xử lý mọi layout; timeout không phải sandbox mạng hay giới hạn RAM cứng. Nếu không xác nhận child đã kết thúc, phải báo lỗi và không xóa thư mục tạm mà tiến trình có thể còn sử dụng.

Raw hash và text hash là hai giá trị riêng. Evidence cần khớp vị trí/quote với văn bản chuẩn hóa, không chỉ khớp tên IOC.

ADR 0017 về ingest-envelope-provenance tách CLI sản xuất envelope với importer SQLite [E3], [E14]. Importer nhận envelope đã có, kiểm schema, yêu cầu subject từ caller tin cậy, sử dụng hash JSON canonical làm khóa idempotency. Retry cùng envelope và creator trả duplicate; creator khác bị conflict. Migration schema v2 lên v3 riêng với transaction insert draft và provenance; nếu migration thành công nhưng insert thất bại, không có draft/provenance mồ côi. Hash raw PDF do producer khai báo không phải bằng chứng importer đã đọc lại file. Đây là cơ chế cục bộ, không cam kết exactly-once sau crash hay mất phản hồi.

### 3.7.3. Kiểm tra TLP, cấu trúc đầu ra và bằng chứng

Trước khi gửi cloud, kiểm TLP và chính sách nguồn; nếu không đủ điều kiện thì xử lý nội bộ hoặc từ chối. TLP không mặc định là quyền gửi LLM.

Schema đề xuất của LLM gồm bốn nhóm: iocs (type, value, role, evidence), techniques (id, evidence), malware (name, evidence) và actors (name, evidence). Vai trò IOC giúp phân biệt attacker, victim và benign; quy tắc gán nhãn xác định đối tượng được tính vào tập đánh giá. Backend từ chối kiểu không phù hợp, trường thiếu/thừa, độ dài vượt giới hạn và giá trị không hợp lệ. Model không có công cụ mạng, file, ghi cơ sở dữ liệu hoặc OpenCTI; output chỉ là dữ liệu JSON. X01 cho phép thử lại một lần nếu output không đúng schema; sau đó fallback regex và ghi lỗi, không biến lỗi model thành kết quả thành công.

Grounding IOC đối chiếu token được trích từ chính văn bản, normalize về cùng loại/giá trị và kiểm span/quote. Một IOC có trong catalog hoặc trong phần knowledge của RAG nhưng không có trong báo cáo không đủ bằng chứng. Khi quote không khớp, ứng viên bị đánh dấu không đủ căn cứ và không được chọn vào draft vận hành. Allowlist cũng mặc định loại khỏi tập eligible. Với TTP, kiểm mã hợp lệ và quote trong báo cáo chỉ chứng minh điều kiện hình thức; xác định kỹ thuật có đúng với hành vi mô tả hay không cần đánh giá ngữ nghĩa riêng. Không mặc định tên nhóm tấn công hay mã độc được xác thực bởi một model.

### 3.7.4. Truy hồi ATT&CK, audit kỹ thuật và RAG

ADR 0004 ghim restricted catalog Enterprise ATT&CK v20.1 theo hồ sơ review, dùng loader ngoại tuyến chỉ hiểu phần STIX cần cho attack-pattern, phiên bản và quan hệ subtechnique-of [E3], [8]. Pin bao gồm commit, SHA-256 và metadata; bản release khác phải được review trước khi mở. Catalog kiểm định danh, trạng thái hoạt động và quan hệ phân cấp. Kỹ thuật đã revoked/deprecated hoặc không tồn tại không được coi là active. Chưa xác minh chữ ký tag/commit và chưa kết luận mọi release đều được hỗ trợ.

ADR 0005 và ADR 0006 (evaluator technique audit) thêm audit độc lập, kiểm SHA-256 của source, vị trí quote literal duy nhất, trạng thái catalog và provenance trong artifact tùy chọn. Audit không làm thay đổi phép chấm IOC C1–C3. Mọi technique giữ semantic_status=unverified và operational_draft_eligible=false. Đặc biệt, exact quote không chứng minh quan hệ ngữ nghĩa, và exact ID lookup sau generation không phải RAG.

ADR 0007 sử dụng lexical retrieval (truy hồi theo từ) thay cho embedding/vector ở lát cắt đầu. Query được chuẩn hóa Unicode NFKC/casefold và tách token; tính mức khớp trên ID, tên, mô tả và parent từ catalog canonical, loại kỹ thuật inactive, phân xử đồng điểm theo ATT&CK ID. Context có giới hạn UTF-8 trên envelope, raw result bất biến; ranking không phải confidence về tính đúng của technique. ADR 0008 bổ sung wrapper C4, context, digest và schema ở trường riêng, không nối context vào text nguồn; tối đa hai lần generate với provider fake_offline, hết retry fallback regex. Query hiện do caller cung cấp; chưa có quy trình chọn query tự động từ báo cáo thật.

ADR 0009 ghi artifact C4 schema 1.2, khóa cohort theo dataset/label/provider fixture/evaluator/catalog, sử dụng manifest explicit-per-document-v1. Reporter chỉ so sánh C3 audit 1.1 với C4 1.2 khi cùng cohort theo contract; không ghi raw query hoặc raw context vào artifact. ADR 0010 kiểm readiness pilot đúng năm record, tối đa hai annotation/record và điều kiện quyền/raw/evidence. READY chỉ nghĩa hồ sơ đủ để hòa giải nhãn, không phải gold truth. Các quyết định này cho phép kiểm cơ chế tái lập ngoại tuyến, chưa chứng minh chất lượng RAG, khả năng hiểu tiếng Việt hoặc F1 trên corpus thật.

### 3.7.5. Thiết kế đánh giá và giao tiếp với W05

Đánh giá dự kiến dùng khoảng 40 báo cáo công khai được phép, cân đối Việt/Anh; khoảng 8 tài liệu hiệu chỉnh rubric/prompt, còn lại khóa kín. Hai người gán nhãn độc lập và người thứ ba phân xử. So khớp IOC theo (loại, giá trị chuẩn hóa), TTP theo mã chính xác trong tài liệu; quy tắc vai trò IOC, trường hợp trùng và mẫu số 0 được chốt trước. Gold pilot và corpus đánh giá là hai khái niệm khác nhau. Tỷ lệ bỏ/chọn lại trong W05 phản ánh thao tác của người duyệt chứ không tự động tính Precision/Recall nếu thiếu tập nhãn độc lập.

Cần ghi phiên bản model, prompt, temperature, catalog, snapshot, chi phí/token, thời gian, lỗi parse và retry. B01 đề xuất micro-F1 IOC ≥ 0,85, TTP ≥ 0,65; X01 yêu cầu so sánh cấu hình, 10 báo cáo chèn lệnh và mục tiêu không hành động sai. Mọi phép đo chính thực hiện trước người duyệt; phép đo sau duyệt được ghi riêng. C1 nếu không có TTP phải ghi không hỗ trợ. Không công bố chỉ số thực nghiệm từ fixture, không dùng số lần test thành công như số liệu P/R/F1.

Đầu ra vận hành mục tiêu là nháp IOC/TTP, nhưng hợp đồng cục bộ hiện chỉ cho duyệt IOC đủ điều kiện. Builder C1 tạo payload pending, giữ source hash, text, items, span, warnings, model và cost_tokens; adapter/evaluator technique không có quyền tự chuyển kết quả semantic chưa xác minh vào bản nháp vận hành. Việc tích hợp TTP, malware và actor với STIX và W05 cần hợp đồng mới, quy trình analyst xác minh và kiểm thử trước khi sử dụng. Không mô tả một Report STIX có đầy đủ TTP như đã được tạo thành công từ LLM thật.

## 3.8. Thiết kế thành phần 4 — Portal SME và hàng đợi duyệt

### 3.8.1. Kiến trúc giao diện và API

Portal tiếng Việt hỗ trợ SME theo đặc tả W00–W05 [E10]; FastAPI cung cấp hợp đồng nghiệp vụ, frontend trình bày trạng thái và không tự quyết quyền.

DESIGN.md [E15] định hướng màn hình gọn, rõ trạng thái loading/empty/error, bảo đảm khả năng đọc và không dùng màu làm dấu hiệu duy nhất.

| Mã màn | Route dự kiến | Nội dung và ranh giới |
|---|---|---|
| W01 | /tong-quan, /bang-dieu-khien | Mức đe dọa, bốn KPI, việc cần chú ý, tình trạng nguồn; bảng điều khiển F06 với xu hướng IOC, heatmap ATT&CK, mã độc và nhóm tấn công. |
| W02 | /tra-cuu | Tra đơn/lô IOC, điểm, lý do, nguồn, thời điểm, enrichment, tài sản, đề xuất chờ duyệt. |
| W03 | /lo-hong | Danh sách ứng viên CVE, mức ưu tiên, nguồn, trạng thái xử lý; lãnh đạo xem tóm tắt. |
| W04 | /tai-san | Hồ sơ domain, CIDR, công nghệ; keyword/CSV theo phạm vi mở rộng. |
| W05 | /duyet | Nháp AI, evidence, lựa chọn, quyết định; tab đề xuất hành động là mục tiêu tích hợp. |
| F07 | /xuat-du-lieu | Ngưỡng điểm, tải blocklist TXT/CSV, luật Suricata/Sigma, địa chỉ TAXII 2.1; chỉ dữ liệu TLP:CLEAR/GREEN đã qua allowlist. |
| W00 | /cai-dat | Cấu hình quyền/ngôn ngữ/API key/allowlist theo vai trò, không cung cấp quyền vô hạn. |

*Bảng 3.11 — Các màn hình nghiệp vụ theo W00–W05.*

[HÌNH: Hình 3.7 — Cây điều hướng portal và mẫu bố cục W02/W05 theo DESIGN.md. Gợi ý Mermaid: flowchart TD; Root["Phong Hỏa"] --> W01["Tổng quan"]; Root --> W02["Tra cứu"]; Root --> W03["Lỗ hổng"]; Root --> W04["Tài sản"]; Root --> W05["Duyệt"]; W05 --> D["Bản nháp"]; W05 --> A["Đề xuất"]; vẽ khung màn hình minh họa riêng, ghi chú vai trò và trạng thái dữ liệu giả lập.]

### 3.8.2. Tổng quan W01 và tra cứu W02

W01 dự kiến dashboard IOC, nguồn, draft, trạng thái CVE và cảnh báo ưu tiên; số liệu có thời điểm cập nhật, fixture được đánh dấu rõ. Lát cắt /tong-quan hiển thị bốn KPI, ứng viên cần chú ý, CVE ưu tiên, IOC khớp tài sản và tình trạng nguồn. Phần thống kê IOC của F06 được tách thành màn bảng điều khiển riêng (/bang-dieu-khien) gồm KPI IOC, xu hướng 30 ngày, IOC theo loại và nguồn, heatmap ATT&CK, mã độc và nhóm tấn công nổi bật. Mọi con số do backend đếm sau khi đã lọc theo quyền xem TLP của tài khoản, để vai bị giới hạn không suy ra được số lượng dữ liệu ẩn; khối hỏng nguồn được báo riêng, không hiển thị như dữ liệu rỗng (mục 4.6.6).

W02 tra cứu IOC: chuẩn hóa đầu vào, hiển thị điểm/lý do, nguồn, enrichment, allowlist, trạng thái thiếu dữ liệu và hành động được phép. Enrichment chỉ chạy khi người dùng bấm, vì mỗi lần gọi tốn hạn mức API của nhà cung cấp; kết quả hiển thị cả điểm gốc và điểm sau khi tính thêm xác nhận từ làm giàu.

Hợp đồng W04-assets-local cho biết W02 cục bộ đọc snapshot tài sản, ghép domain theo ranh giới nhãn, IP theo family/CIDR, URL/email theo host/domain và không ghép hash. Tài sản được gắn cả vào trường hợp allowlisted, not_found và found; không biến unknown thành found. Khi found, tính điểm lại từ facts đã qua bộ lọc quyền và tài sản liên quan; nếu snapshot tài sản lỗi thì lookup_unavailable. Đây là hành vi của adapter cục bộ, chưa xác minh việc đọc kho OpenCTI thật.

### 3.8.3. Tài sản W04 và lỗ hổng W03

W04 cung cấp hồ sơ domain và dải IP để đối chiếu IOC, công nghệ để đối chiếu CVE; keyword và dữ liệu phơi nhiễm là phần mở rộng. Hợp đồng domain/CIDR cục bộ yêu cầu domain là hostname hợp lệ, không nhận URL/wildcard/email; CIDR phải canonical, không có host bits. Thêm, cập nhật hoặc xóa mềm tài sản kèm version và audit before/after trong cùng transaction; unique index chỉ cấm trùng bản ghi active. Default allowlist độc lập với tài sản, không bị xóa khi tài sản trùng bị xóa.

TechnologyStore lưu vendor, product, software_version, note và metadata; software_version là chuỗi do người dùng khai báo, version là số phiên bản bản ghi dùng kiểm soát cạnh tranh. Vendor/product có khóa casefold, không tự alias, bỏ dấu hay parse CPE. W04-technology-local contract có CRUD riêng, tối đa 1.000 bản ghi active; request không tự tạo/migrate database. Các lát cắt asset/technology đã có bằng chứng kiểm thử cục bộ và có xuất CSV gộp tên miền, dải IP và công nghệ; chưa có đủ bốn loại tài sản hay nguồn thật.

W03 đối chiếu CVE với vendor + product theo casefold; phần phiên bản chỉ hiển thị cho người dùng xác minh. CISA KEV chỉ ra lỗ hổng đã biết bị khai thác; EPSS là ước lượng khả năng một CVE bị khai thác ngoài thực tế trong 30 ngày tới; CVSS phản ánh mức nghiêm trọng [18]–[22]. Rank cục bộ W03-R: KEV trước, EPSS giảm dần, CVSS giảm dần, published_at mới hơn, CVE ID tăng để ổn định thứ tự; null đứng sau giá trị 0. Hạn KEV dùng tham chiếu ưu tiên, không mặc nhiên là nghĩa vụ pháp lý của SME Việt Nam. Ngoài fixture tổng hợp, read model có chế độ imported đọc ảnh chụp CVE thật nạp từ CISA KEV và NVD (mục 4.9.2).

Các ADR W03 chia read model và status thành ba lát [E3], [E14]:

- W03-R đọc fixture CVE đã validate, dùng SQLite mode=ro và một read transaction trên snapshot công nghệ; cursor khóa context và snapshot. Dataset/công nghệ thay đổi giữa trang trả 409, yêu cầu tải lại thay vì trộn hai tập.
- W03-S1 lưu trạng thái theo quan hệ (technology_id, cve_id, vendor_key, product_key); dùng optimistic version và BEGIN IMMEDIATE, status và audit cùng commit. Snapshot CVE nằm ngoài SQLite, không tuyên bố giao dịch nguyên tử với file nguồn bên ngoài. GET status/history chỉ đọc.
- W03-S2 cung cấp GET /api/cves/status-view riêng, ghép dataset, công nghệ và status trước lọc/phân trang. Cursor khóa query, fingerprint snapshot và ngày UTC. Dataset hoặc version công nghệ thay đổi khiến status cũ cần review_required, không tự sửa status.

Các trạng thái được khai báo gồm chưa thiết lập, open, patching, patched, not_affected; review_required là cờ cần xem lại. Bộ đếm actionable tính CVE duy nhất có ít nhất một quan hệ cần xử lý; overdue KEV chỉ tính khi có due date trước ngày tham chiếu, không tính ngày hôm nay hoặc null. Lãnh đạo nhận projection tóm tắt không có metadata tài sản hay status từng quan hệ; backend không trả chi tiết rồi để frontend ẩn. Người cập nhật trạng thái chịu trách nhiệm kiểm bản vá, version và nguồn xác minh ngoài portal. W03-S2 hiện mới có backend cục bộ theo hồ sơ B01; frontend tích hợp còn là việc cần làm.

[HÌNH: Hình 3.8 — Sơ đồ đối chiếu CVE–công nghệ, phân biệt dữ liệu tham chiếu với trạng thái khai báo. Gợi ý Mermaid: flowchart LR; C["Snapshot CVE/KEV/EPSS"] --> M["Khớp vendor + product"]; A["TechnologyStore"] --> M; M --> R["Rank ứng viên"]; S["Status và audit"] --> R; R --> D["Chi tiết IT/Analyst"]; R --> L["Tóm tắt lãnh đạo"]; thêm nhánh "Kiểm phiên bản thủ công".]

### 3.8.4. Hàng đợi bản nháp W05 và quyết định có audit

W05 đặt báo cáo và ứng viên cạnh nhau, cho chọn/bỏ chọn từng IOC, xem evidence/provenance; quyết định cần quyền và phiên bản đúng.

Hợp đồng cục bộ W05 lưu payload schema 1.0 bất biến với status=pending, source, text, items, findings. Mỗi IOC gồm kind, type, value, span, evidence, keep, warning và item status. Store lưu review riêng (pending/approved/rejected), created_by_subject, decided_by_subject, reason, version và thời điểm. Không dùng payload.status để suy ra review.status; keep=true là gợi ý ban đầu, không phải approve.

ADR 0014 chọn snapshot selection và audit riêng thay vì ghi đè payload. Selection là tập index IOC eligible (kind=ioc, keep=true, status=ok), có version và SHA-256 JSON canonical. Save no-op không tăng version/audit; thay đổi hợp lệ tăng đồng thời review_version và selection_version. Tập rỗng được lưu nhưng không thể approve. ADR 0015 tách API v1 để giữ tương thích legacy; list/detail và save/decision dùng transaction nhất quán, kiểm expected_version và giới hạn số nguyên an toàn JavaScript. Approve/reject chỉ một lần, cấm tự approve và cấm approve nếu creator không rõ; reject cần lý do. Final audit ghi đúng snapshot đã quyết định, không đọc lại một tập có thể đã thay đổi.

[HÌNH: Hình 3.9 — Sơ đồ trạng thái review bản nháp; phân biệt trạng thái cục bộ và xuất/nhập dự kiến.]

~~~mermaid
stateDiagram-v2
  [*] --> Pending
  Pending --> Pending: Lưu selection hợp lệ
  Pending --> Approved: Approve khác người tạo, đúng version
  Pending --> Rejected: Reject có lý do
  Approved --> Exported: Xuất offline theo final audit
  Exported --> Imported: Tích hợp OpenCTI dự kiến
  Approved --> Approved: Chưa xuất / xuất lỗi có đối soát
  Exported --> Exported: Chưa nhập / nhập lỗi có đối soát
  Rejected --> [*]
~~~

Approved và Rejected là trạng thái review terminal; Exported và Imported trong hình là trạng thái luồng artifact/tích hợp, không phải giá trị review mới trong schema 1.0. ADR 0016 mô tả converter CLI chỉ đọc final approve audit và tạo bundle STIX ngoại tuyến. Output đã tồn tại cùng byte là thành công idempotent; khác byte bị từ chối, không overwrite. Không có outbox hoặc import OpenCTI trong lát cắt này. API cần báo đúng đã duyệt cục bộ; khi tích hợp sau này phải ghi ID bundle, digest, trạng thái gửi/đối soát và lỗi riêng. Mất phản hồi sau commit không được tự lặp POST.

Tab đề xuất hành động W05 chỉ hỗ trợ xem xét; không tự chặn hoặc sửa hệ thống.

### 3.8.5. Thiết kế hợp đồng REST và lỗi

Các endpoint dưới đây được phân loại theo đặc tả tổng thể và các hợp đồng cục bộ mới hơn [E14]. Tiền tố /api, JSON, thời gian ISO 8601 có múi giờ và lỗi có mã ổn định. Không coi mọi endpoint trong đặc tả API lịch sử đều đã xác minh auth hoặc có listener production.

| Đường dẫn/nhóm | Mục đích | Mức hiện trạng |
|---|---|---|
| GET /api/ioc; POST /api/ioc/batch | Tra cứu, tối đa 50 giá trị theo W02. | Tra cứu cục bộ; batch/enrichment thật cần nghiệm thu theo từng endpoint. |
| GET /api/overview | Dashboard W01. | Thiết kế; chưa nghiệm thu dashboard thật. |
| /api/assets; /api/assets/technologies | CRUD tài sản domain/CIDR và công nghệ. | Contract cục bộ đã kiểm thử, không phải toàn bộ W04. |
| GET /api/cves | Read model W03-R. | Fixture tổng hợp hoặc ảnh chụp KEV/NVD thật (chế độ imported); không kết luận version ảnh hưởng. |
| Nhóm status/status-history W03-S1 | Đọc/PUT trạng thái và lịch sử. | Backend và frontend cục bộ theo hồ sơ, còn giới hạn bằng chứng browser. |
| GET /api/cves/status-view | Read model W03-S2, bộ đếm, lọc trạng thái. | Backend in-process; trang /lo-hong gọi route này, kiểm bằng Vitest. |
| GET list/detail, POST decision /api/drafts | Review legacy. | Lát cắt cục bộ. |
| /api/v1/drafts (list/detail/selection/decision) | Selection snapshot và final audit. | Contract/API và harness cục bộ; không có OpenCTI. |
| /api/actions; /api/blocklist.txt | Đề xuất, quyết định, xuất. | Thiết kế mục tiêu; chưa có bằng chứng chạy thật. |
| GET /api/health | Kiểm phụ thuộc và trạng thái. | Mục tiêu triển khai; không suy ra OpenCTI khỏe khi chưa kết nối. |

*Bảng 3.12 — Hợp đồng API chính và ranh giới minh chứng.*

| Mã HTTP | Ý nghĩa thiết kế | Xử lý UI |
|---|---|---|
| 200/201/204 | Đọc/tạo/ghi thành công đúng phạm vi route. | Hiện đúng kết quả; không suy diễn đã nhập kho/chặn. |
| 401/403 | Thiếu danh tính xác thực/không đủ quyền. | Không render dữ liệu hạn chế; không tự thử quyền khác. |
| 404 | Đối tượng cục bộ không tồn tại trong contract. | Thông báo phù hợp; riêng IOC not found là 200 theo F05. |
| 409 | Version hoặc snapshot không còn nhất quán. | Đọc lại và đối soát; không tự ghi đè. |
| 413/415/422 | Body quá lớn, loại nội dung hoặc dữ liệu sai. | Báo lỗi hợp lệ, không echo dữ liệu nguồn nhạy cảm. |
| 429 | Vượt giới hạn truy vấn dự kiến. | Báo giới hạn, không lặp hàng loạt. |
| 503 | Phụ thuộc/store/schema/JWKS không khả dụng. | Báo nguồn lỗi; nếu không rõ kết quả ghi thì đọc đối soát trước thao tác mới. |

*Bảng 3.13 — Xử lý lỗi thống nhất theo nghiệp vụ (mã cụ thể tùy contract).*

W05 v1 giới hạn 65.536 byte cho POST, tối đa 1.024 selected_indices duy nhất, số nguyên công khai trong miền an toàn JavaScript. Các route cục bộ nhạy cảm có Cache-Control: no-store, và contract liên quan có Vary: Cf-Access-Jwt-Assertion; không bật CORS wildcard. Khởi tạo/migration explicit; lỗi schema hoặc DB không tự tạo dữ liệu mẫu. Đây là những hợp đồng đã kiểm riêng, không mặc định mọi giới hạn được dùng giống nhau ở tất cả endpoint.

## 3.9. Thiết kế thành phần 3 — Hermes qua MCP và Telegram

### 3.9.1. Kiến trúc và quyền công cụ

A01 [E12] định hướng Hermes làm lớp điều phối hội thoại và công cụ, không phải nguồn tri thức thay OpenCTI.

| Tool dự kiến | Chức năng | Giới hạn |
|---|---|---|
| lookup_ioc(value) | Đọc kết quả IOC theo API, defang và dẫn nguồn. | CLEAR/GREEN được phép; không suy điểm hoặc tự tra mạng khác. |
| overview() | Đọc tổng quan. | Projection theo vai trò/người nhận. |
| kev_affecting() | Đọc CVE KEV liên quan tài sản. | Chỉ dữ liệu được phép, không kết luận máy đã bị khai thác. |
| extract_report(url) | Đề nghị thu nhận URL hợp lệ, tạo nháp. | Dịch vụ thu nhận kiểm nguồn/TLP; không nhập OpenCTI. |
| propose_block(value, reason) | Tạo đề xuất chờ duyệt. | Không sửa blocklist hoặc chặn trực tiếp. |
| weekly_brief() | Tóm tắt tuần từ dữ liệu được phép. | Không tự xuất dữ liệu nhạy cảm. |
| events_since(timestamp) | Đọc sự kiện mới cần xem xét. | Giới hạn khoảng thời gian, phân trang và quyền. |

*Bảng 3.14 — Danh mục tool A01 và ranh giới cấp quyền.*

Bản hiện thực đầu tiên (mục 4.7) khác thiết kế A01 ở hai điểm. Thứ nhất, máy chủ MCP chỉ có tám công cụ đọc: lookup_ioc, related_cves, kev_affecting, pending_drafts, search_reports, overview, weekly_brief và events_since; không có extract_report hay propose_block. Thứ hai, việc tạo đề xuất chặn hoặc đề xuất đọc báo cáo nằm ở bot Telegram dưới dạng bản ghi cục bộ chờ người có vai trò duyệt, chưa nối với hàng đợi W05. Bot là chương trình Python độc lập gọi máy chủ MCP qua stdio, chưa phải tích hợp với Hermes Agent [24].

[HÌNH: Hình 3.10 — Sơ đồ trình tự Hermes tra cứu và đề xuất; nhấn mạnh đường cấm giữa agent và OpenCTI.]

~~~mermaid
sequenceDiagram
  actor U as Người dùng Telegram
  participant H as Hermes
  participant M as MCP server
  participant P as Portal API
  participant Q as W05
  actor A as Analyst
  U->>H: Hỏi IOC / yêu cầu xem xét chặn
  H->>M: lookup_ioc
  M->>P: Đọc theo quyền agent
  P-->>M: Điểm, lý do, dữ liệu được phép
  M-->>H: DTO giới hạn
  H-->>U: Trả lời có nguồn
  H->>M: propose_block
  M->>P: Tạo pending
  P->>Q: Đề xuất và audit
  H-->>U: Chờ duyệt, link portal
  A->>Q: Duyệt / từ chối theo quyền
~~~

Telegram user/chat ID allowlist là điều kiện kênh, không thay RBAC. Đề xuất cần liên kết với danh tính đã xác thực hoặc chủ thể dịch vụ và người yêu cầu đủ tin cậy; không nhận role từ văn bản chat. Trợ lý phải trả trạng thái đúng như API, không tự nói đã chặn, đã vá hay đã duyệt. Không để nội dung một cuộc chat hoặc dữ liệu nhớ dài hạn trở thành nguồn cấp quyền cho người khác. Nếu dữ liệu đến từ TLP:GREEN, kiểm cả phạm vi cộng đồng nhận và chính sách gửi Telegram/model; nếu không đủ quyền thì lược bỏ hoặc từ chối.

### 3.9.2. Chế độ chủ động, bản tin và điều kiện nghiệm thu

Lịch và proactive alert dự kiến chạy theo chính sách nhóm; không tự gửi dữ liệu nhạy cảm tới kênh chưa được phép.

Bản tin tuần có dữ liệu tổng hợp, nguồn và thời điểm; không nâng ứng viên chưa duyệt thành kết luận.

A01 chỉ được nghiệm thu thực khi có trợ lý, MCP, Telegram, phân quyền, audit và kịch bản tích hợp chạy với dữ liệu thật; hiện mới có máy chủ MCP và bot Telegram chạy với dữ liệu giả lập (mục 4.7).

## 3.10. Mô hình dữ liệu và ánh xạ STIX 2.1

### 3.10.1. Mô hình khái niệm và quyền sở hữu dữ liệu

OpenCTI sở hữu thực thể tri thức STIX; dữ liệu ứng dụng cục bộ sở hữu draft, review, asset, CVE status và audit.

| Thực thể logic | Khóa/thuộc tính chính | Quan hệ và kho thẩm quyền dự kiến |
|---|---|---|
| Source / Source observation | source_id, nguồn, thời điểm, marking, reference | Nhiều quan sát cho một IOC; CTI/provenance ở OpenCTI hoặc adapter nguồn. |
| Observable / Indicator | loại + canonical, STIX ID; pattern với Indicator | Có thể xuất hiện trong nhiều Report; OpenCTI. |
| Report | report ID, nguồn, thời điểm, marking, object_refs | Tham chiếu các đối tượng CTI được phép; OpenCTI. |
| Technique / Vulnerability | ATT&CK ID hoặc CVE ID, snapshot, provenance | Tri thức tham chiếu; OpenCTI/catalog. |
| Asset / Technology | ID, canonical, vendor/product/version, record_version | Hồ sơ nghiệp vụ; SQLite. |
| CVE status relation | technology_id, cve_id, vendor_key, product_key, status/version | Quan hệ nhiều-nhiều giữa công nghệ và CVE ứng viên; SQLite. |
| Draft / Review / Selection | draft ID, immutable payload, creator, review_version, selection_version, hash | Một draft có nhiều selection event, tối đa một final decision; SQLite. |
| Ingest provenance | draft ID, envelope hash, raw/text hash, metadata | Quan hệ 1:1 với draft nhập qua importer v3; SQLite. |
| Action proposal / Audit | ID, actor, target, status, time, before/after | Thiết kế đề xuất, quyết định và lịch sử; SQLite. |
| User / API key / Cache | subject, role, hash khóa, scope, expiry | Thiết kế dữ liệu ứng dụng/ủy quyền; SQLite hoặc cấu hình tin cậy. |

*Bảng 3.15 — Thực thể khái niệm, khóa và quyền sở hữu.*

[HÌNH: Hình 3.11 — ERD logic cho nghiệp vụ cục bộ; CTI ID ngoài SQLite là tham chiếu nghiệp vụ, không phải khóa ngoại xuyên kho.]

~~~mermaid
erDiagram
  DRAFT ||--o{ SELECTION_AUDIT : "lưu lựa chọn"
  DRAFT ||--o| FINAL_AUDIT : "quyết định"
  DRAFT ||--o| INGEST_PROVENANCE : "xuất xứ"
  TECHNOLOGY ||--o{ CVE_STATUS_RELATION : "theo dõi"
  CVE_STATUS_RELATION ||--o{ CVE_STATUS_AUDIT : "lịch sử"
  ASSET ||--o{ ASSET_AUDIT : "lịch sử"
  USER_SUBJECT ||--o{ DRAFT : "tạo"
  USER_SUBJECT ||--o{ FINAL_AUDIT : "quyết định"
  USER_SUBJECT ||--o{ ACTION_PROPOSAL : "đề xuất"
~~~

ERD logic minh họa khóa và liên kết nghiệp vụ; schema vật lý theo migration và hợp đồng cục bộ, không coi sơ đồ là triển khai đầy đủ.

### 3.10.2. Ánh xạ đối tượng và quan hệ STIX

STIX 2.1 [6] phân biệt SCO, SDO và relationship. IOC quan sát được không đương nhiên là Indicator có pattern và ngữ cảnh phát hiện.

| Dữ liệu Phong Hỏa | Đối tượng STIX 2.1 | Thuộc tính/điều kiện ánh xạ |
|---|---|---|
| IPv4/IPv6 | ipv4-addr / ipv6-addr (SCO) | value canonical đúng family; UUIDv5 theo chuẩn khi áp dụng. |
| Domain | domain-name (SCO) | value canonical; không chứa scheme/path. |
| URL | url (SCO) | value canonical; giữ thành phần có ý nghĩa. |
| Email | email-addr (SCO) | value hợp lệ; không suy luận người sở hữu. |
| MD5/SHA-1/SHA-256 | file (SCO) | hashes với khóa thuật toán tương ứng; không tạo tên/kích thước file giả. |
| Chỉ báo có điều kiện phát hiện | indicator (SDO), thiết kế tích hợp | pattern_type, pattern, valid_from và metadata cần thiết; không tạo nếu chỉ có chuỗi chưa đủ ngữ cảnh. |
| Báo cáo đã duyệt | report (SDO) | object_refs, published, name và provenance theo profile; tham chiếu đối tượng có trong bundle. |
| Nhà xuất bản/đơn vị xuất | identity (SDO) | created_by_ref khi phù hợp; identity exporter không mặc định là tác giả gốc. |
| TTP | attack-pattern (SDO) | Ưu tiên tham chiếu kỹ thuật ATT&CK chuẩn đã xác minh; chưa xuất trong W05 hiện tại. |
| CVE | vulnerability (SDO) | external_references chứa định danh CVE; đối chiếu tài sản lưu nghiệp vụ. |
| Malware/actor | malware / threat-actor hoặc intrusion-set (SDO) | Chỉ sau xác minh loại, ngữ cảnh và bằng chứng, không tự quy kết. |
| Quan sát và sự kiện khớp | observed-data / sighting theo ngữ nghĩa | Thời điểm, số lần, nguồn và đối tượng được quan sát; chưa tạo trong export W05. |
| Marking và quan hệ | marking-definition, relationship | object_marking_refs và quan hệ có căn cứ; không hạ nhãn khi gộp. |

*Bảng 3.16 — Ánh xạ STIX dự kiến, phân biệt với profile export đã có.*

STIX ID có dạng type--UUID. Với SCO, ID xác định phải dùng thuộc tính đóng góp ID và namespace theo OASIS. Không áp cùng một công thức ID cho mọi SDO. Với Report, Indicator hoặc Identity, cần chính sách tạo/phiên bản/merge phù hợp. Điểm ưu tiên nghiệp vụ không tự ánh xạ sang confidence; x_opencti_score là trường mở rộng dự kiến cần kiểm tra. Source provenance có thể dùng external_references, created_by_ref, Report và các quan hệ phù hợp; không đưa mọi dữ liệu riêng tư vào các trường mở rộng chia sẻ.

Với feed IOC, quan hệ Indicator indicates Malware, Intrusion-Set hoặc Attack-Pattern chỉ được tạo khi chính nguồn đã ghi thông tin đó: trường malware của Feodo Tracker và nhãn galaxy cấp sự kiện của CERT-FR. Hệ thống không tự quy kết mã độc hay nhóm tấn công cho IOC. Quan hệ mang mức TLP của Indicator, không thoáng hơn nguồn đã cho quan hệ. Đây là nguồn dữ liệu cho các khối mã độc, nhóm tấn công và heatmap của bảng điều khiển F06 (mục 4.6.6).

### 3.10.3. Profile bundle STIX ngoại tuyến đã triển khai

ADR 0016 là quyết định chấp nhận cho lát cắt offline: bundle gồm marking chuẩn, exporter Identity, tám loại SCO được hỗ trợ và Report với object_refs. SCO khử trùng theo tập index trong final approve audit, không theo selection hiện tại do client gửi. Provenance canonical và hash được chứa trong Report.external_references; không mang raw text, evidence, findings, reason hoặc danh tính người duyệt. Profile hiện ánh xạ CLEAR sang TLP:WHITE của marking STIX legacy; GREEN/AMBER/RED giữ tương ứng và từ chối AMBER+STRICT trong profile v1. Đây là giới hạn tương thích, không phải định nghĩa TLP 2.0; phải xác minh marking với OpenCTI trước khi chia sẻ thật.

SCO dùng UUIDv5 chuẩn OASIS. Identity, Report và Bundle sử dụng namespace UUIDv5 xác định riêng, ngoại lệ có chủ ý với khuyến nghị UUIDv4. Validator ghim stix2-validator 3.3.2; kết quả được mô tả là “strict except 103”, không gọi là strict đầy đủ. Publisher ghi temp hoàn chỉnh, fsync rồi hardlink no-clobber; chỉ chứng minh trên local NTFS trong điều kiện thư mục tin cậy, không cam kết crash/power-loss, network share hay thư mục bị thay đổi đồng thời. Cần kiểm profile khi dùng store/importer v3 vì hợp đồng export ban đầu đặc tả v2. Export offline không cấp quyền phân phối TLP và không chứng minh OpenCTI đã nhập.

## 3.11. Thiết kế bảo mật và kiểm soát tin cậy

### 3.11.1. Mô hình đe dọa

Tài sản bảo vệ: token, dữ liệu CTI, báo cáo, asset, bản nháp, audit và quyền thao tác. Nguồn ngoài, trình duyệt, chat và LLM là ranh giới không tin cậy.

| Biên/rủi ro | Biện pháp dự kiến | Cách kiểm chứng |
|---|---|---|
| Feed/báo cáo không tin cậy | Schema, provenance, giới hạn, parser snapshot, no-clobber, cảnh báo lỗi. | Fixture sai định dạng, trùng, hash/quote không khớp, lỗi phụ thuộc. |
| Prompt injection / hallucination | Tách chỉ thị/dữ liệu, quét, schema, evidence, TLP trước model, không tool ghi, người duyệt. | Tập tình huống vô hại, ghi output và trạng thái backend; không chỉ kiểm lời từ chối. |
| Vượt quyền/BOLA | Xác minh JWT, role và đối tượng ở backend; chống tự approve; projection theo vai trò. | Người dùng thiếu quyền, ID đối tượng không hợp lệ, role/subject không đáng tin. |
| Lộ thông tin qua tổng hợp/cache | Filter TLP trước tổng hợp/score; cache theo phạm vi, no-store với nháp; log lược dữ liệu. | So dữ liệu trả cho vai trò IT/Lãnh đạo/Analyst, kiểm cả số đếm và lỗi. |
| Thay đổi đồng thời/ghi lặp | Version, transaction, audit, đọc đối soát sau mất phản hồi, idempotency theo contract. | Hai request cùng version, refresh lỗi sau commit; kiểm số audit. |
| XSS và URL không tin cậy | Render text, defang, CSP dự kiến, giới hạn URL connector, không tự mở link báo cáo. | Payload văn bản vô hại mô phỏng HTML/script, test DOM và policy. |
| Secret/egress trái phép | Secret ngoài Git, scope tối thiểu, mạng riêng, khóa riêng theo mục đích, TLP trước LLM/enrichment. | Kiểm cấu hình, log và deny network trong test; không ghi token vào artifact. |
| Quá tải/mất nguồn | Quota, giới hạn body/response, timeout, backoff, health, trạng thái stale. | Fixture vượt cap, lỗi nguồn, đo tài nguyên và recovery trong lab. |

*Bảng 3.17 — Mô hình rủi ro và kiểm soát theo biên.*

### 3.11.2. TLP 2.0 và bảo mật thông tin

TLP 2.0 [9] là chính sách chia sẻ; giữ marking nguồn, áp mức hạn chế và từ chối nếu không xác định quyền phổ biến.

| TLP | Chính sách cloud/Telegram/đầu ra dự kiến |
|---|---|
| CLEAR | Có thể xử lý/phổ biến nếu quyền nguồn, mục đích, chính sách và người nhận đều phù hợp. |
| GREEN | Chỉ trong phạm vi cộng đồng được phép; cloud/Telegram phải được xác nhận phù hợp, không coi là công khai. |
| AMBER | Không gửi LLM cloud trong đề tài; đọc/xử lý nội bộ theo need-to-know. |
| AMBER+STRICT | Không gửi cloud, giới hạn tổ chức; profile export offline v1 từ chối. |
| RED | Không gửi cloud; giới hạn đúng đối tượng nhận, không xuất đại trà. |
| Thiếu hoặc mơ hồ | Fail closed đối với egress/xuất; yêu cầu xác minh, không tự gán CLEAR. |

*Bảng 3.18 — Chính sách TLP ứng dụng dự kiến.*

Kiểm TLP trước enrichment/cloud, phản hồi, export và Telegram. Cloudflare Access không tự thực thi TLP.

Ẩn dữ liệu chưa đủ; lý do bị chặn cũng không được lộ ra với vai không có quyền xem. Nếu nhân viên IT thấy một IOC "không được làm giàu vì TLP", họ suy ra kho có dữ liệu hạn chế về IOC đó. Vì vậy, với vai IT, khối làm giàu trả cùng một kết quả trung tính "chưa có dữ liệu" cho ba trường hợp: nguồn không có dữ liệu (not_found), hết hạn mức (rate_limited) và bị chặn vì TLP (blocked_tlp); analyst và admin vẫn thấy lý do thật (mục 4.2.3). Hạn chế còn lại là trạng thái error khi nguồn ngoài lỗi vẫn hiện cho vai IT, nên lúc nguồn sập, IOC thường và IOC bị chặn còn phân biệt được.

### 3.11.3. Xác thực, phân quyền và an toàn API

Cloudflare Access là cổng xác thực dự kiến cho portal HTTPS. W00 lịch sử nêu email header và dev user; hợp đồng API W05 mới hơn không coi header email trần, query, API key hay claim role do client tự cung cấp là danh tính. JWT (JSON Web Token, token chứa thông tin xác thực có chữ ký) từ Cf-Access-Jwt-Assertion được kiểm RS256, chữ ký qua JWKS HTTPS, issuer/audience chính xác và các claim bắt buộc exp/iss/aud/sub. Role được tra phía máy chủ theo sub; thiếu cấu hình hoặc JWKS lỗi thì fail closed. Cần cấu hình origin chỉ nhận đường đi được phép, bảo vệ bí mật và xoay vòng khóa. Không chỉ tin Access phía trước mà bỏ kiểm token ở API.

| Thao tác | Lãnh đạo | IT | Analyst | Admin | Agent |
|---|---|---|---|---|---|
| Tổng quan/tóm tắt CVE | Rút gọn | Được | Được | Được | Theo scope/đích nhận |
| Tra IOC và dữ liệu chi tiết | Không | CLEAR/GREEN được phép | Theo marking/need-to-know | Theo marking/need-to-know | CLEAR/GREEN được phép |
| Quản lý tài sản/trạng thái CVE | Không | Được | Được | Được | Không; chỉ đề xuất nếu có contract |
| Tạo nháp/đề xuất | Không mặc định | Đề xuất theo scope | Được | Được | Chỉ pending theo scope |
| Duyệt | Không | Không | Được, cấm tự approve | Được, cấm tự approve | Không |
| Xuất CTI | Không mặc định | Theo quyền xuất/phạm vi duyệt | Theo quyền xuất/phạm vi duyệt | Theo quyền xuất/phạm vi duyệt | Không |
| Quản trị | Không | Không | Không mặc định | Được theo chính sách | Không |

*Bảng 3.19 — RBAC mục tiêu, kết hợp quyền thao tác và TLP.*

F05 cũ nêu X-API-Key cho truy vấn máy; thiết kế cần tách service credential/export key khỏi JWT người dùng, hash key khi lưu, scope tối thiểu, giới hạn truy vấn, thu hồi và không dùng key để giả danh reviewer. Các route mutation kiểm Origin chính xác, Content-Type JSON, body cap và version; không bật CORS wildcard; audit gắn subject từ server. Trên local harness, token RSA/JWKS tổng hợp và cổng loopback cùng origin chỉ dùng test, không nới quy tắc HTTPS production. ADR local harness 11/11 xác định gateway bỏ header auth do caller tự khai, giữ Origin thật, không retry POST và chỉ proxy route được phép. Chưa xác minh Cloudflare Access/JWKS/HTTPS thực, không dùng harness làm cấu hình triển khai.

### 3.11.4. Kiểm soát AI và thao tác nhạy cảm

Quy tắc quan trọng là dữ liệu không có quyền ra lệnh. Báo cáo, nội dung web, kết quả tool và context ATT&CK đều là dữ liệu không tin cậy đối với model. Scanner dấu hiệu injection chỉ hỗ trợ nhận biết, false không chứng minh an toàn. Extractor không có tool; Hermes chỉ có tool đọc và tạo pending. Kiểm schema/evidence và catalog không cấp quyền tác động. Analyst thấy căn cứ, phạm vi, TLP và hậu quả; backend kiểm subject, role, version, policy hiện hành trước quyết định. Xuất/nhập là bước riêng có kiểm quyền và đối soát. Không cho model tự dùng thông tin trong báo cáo để thay đổi chính sách, mở tool mới hoặc tự phê duyệt.

[HÌNH: Hình 3.12 — Các lớp phòng vệ; mỗi biên có nhánh từ chối, audit và không có đường tắt từ model đến kho/thiết bị.]

~~~mermaid
flowchart LR
  U[Dữ liệu không tin cậy] --> G[Quyền nguồn / TLP / parser]
  G --> L[Model giới hạn quyền]
  L --> V[Schema / evidence / catalog]
  V --> Q[Pending]
  Q --> A[Người duyệt có quyền]
  A --> P[Backend kiểm lại version và policy]
  P --> E[Artifact / tích hợp được phép]
  G -. từ chối .-> Z[Log an toàn]
  V -. từ chối .-> Z
  A -. từ chối .-> Z
  P -. từ chối .-> Z
~~~

Audit gồm actor, time, action, target, kết quả và correlation ID; không ghi secret hoặc nội dung nhạy cảm không cần thiết.

## 3.12. Lựa chọn công nghệ, hiện trạng và hướng kiểm chứng

### 3.12.1. Tổng hợp ADR và đánh đổi

| Quyết định | ADR/căn cứ | Lợi ích, đánh đổi |
|---|---|---|
| OpenCTI làm lõi, không dựng MISP riêng | 0001, chấp nhận | Tái sử dụng STIX/API/TAXII; stack nặng, cần đo RAM và học GraphQL. |
| Next.js/Tailwind/shadcn/ui + FastAPI/SQLite | 0002, đề xuất; đã có nguyên mẫu local theo B01 | Tách UI/API, dùng lại Python; hai ngôn ngữ, thêm tiến trình, SQLite giới hạn writer. |
| Không dùng Paperclip trong sản phẩm | 0003, đề xuất | Nếu thử chỉ hỗ trợ phát triển sau MVP; không phải agent CTI bổ sung. |
| Catalog ATT&CK pin và audit offline | 0004, 0005, 0006-X01 | Tái lập, không mạng; semantic TTP chưa xác minh, release mới cần review. |
| Lexical context và adapter/evaluator C4 | 0007–0009 | Ít dependency, cohort có provenance; chưa có chất lượng model thật hoặc truy hồi ngữ nghĩa. |
| Gold pilot readiness | 0010 | Kiểm chuẩn bị hồ sơ, không tạo gold truth hoặc xác minh quyền thực tế. |
| Parser TXT/PDF và importer độc lập | 0011, 0017-X01 | Tách parser/store, hash/idempotency; timeout không phải sandbox, không exactly-once phân tán. |
| W03 snapshot và status read model | 0006-W03, 0008-W03, 0017-W03 | Read-only/cursor/transaction rõ; thêm hợp đồng, dữ liệu nguồn ngoài SQLite không atomic. |
| W05 selection và API v1 | 0014, 0015 | Payload bất biến, audit quyết định chính xác; cần contract frontend tương thích. |
| Export STIX offline | 0016 | Không token/OpenCTI, kiểm artifact độc lập; profile strict except 103, chưa có outbox. |
| Loopback harness test-only | ADR ngày 11/11/2026 | Kiểm API/browser bằng JWT tổng hợp; không hạ HTTPS production, không chứng minh triển khai thật. |
| Hermes + MCP/Telegram | A01, B01 | Tái sử dụng host agent, tool hẹp; cần xác minh phiên bản, quyền và kênh thật. |
| Không dùng mã Enterprise của OpenCTI, tự viết dịch vụ ngoài lõi | 0018, đề xuất | Tránh rủi ro giấy phép EE; nhóm phải tự viết và bảo trì các chức năng thay thế (F18–F22). |

*Bảng 3.20 — Quyết định công nghệ và ADR liên quan.*

ADR trùng số 0006/0008/0017 được gọi theo nhánh chức năng. Phân biệt công nghệ ở trạng thái thiết kế, lát cắt cục bộ và tích hợp thực.

### 3.12.2. Phân biệt thiết kế và phần đã triển khai

| Hạng mục | Minh chứng hiện có đến 23/12/2026 | Phần cần hoàn thành/kiểm chứng |
|---|---|---|
| Lõi CTI | Thư viện normalize, extract, scoring/allowlist, gộp liên nguồn và làm giàu IOC; OpenCTI 7.261124.0 chạy trên lab với dữ liệu MITRE ATT&CK và CISA KEV. | Chạy theo lịch nhiều ngày trên lab (đẩy bundle vào OpenCTI, đồng bộ ảnh chụp cho F07 đã chạy đạt một lần); GraphQL từ portal, làm giàu với khóa API thật. |
| Feed/connector | Bộ lập lịch; feed IOC Feodo Tracker và CERT-FR đã chạy live; IPsum và ThreatFox chạy trên lab; connector MST và VSEC ở mức mã, fixture và validator STIX. | Thêm một feed IOC nữa để đủ ≥5 feed IOC, nguồn Việt Nam chạy live sau khi xác nhận quyền. |
| Extractor | TXT/PDF, C1, adapter fake_offline C2–C4, catalog pin/audit/retrieval, evaluator, bộ máy đánh giá chương 4, corpus 44 báo cáo, AnnoCTR; số C1 thật đầu tiên. | LLM thật, nhãn gold của corpus, semantic TTP, P/R/F1 của C2–C4 và injection với LLM thật. |
| Portal | Next.js/FastAPI cục bộ; W01 tổng quan, bảng điều khiển F06, W02 có khối làm giàu, W04 có xuất CSV, W03 với ảnh chụp CVE thật, status/history, W05, trang xuất dữ liệu F07, audit, các hợp đồng JWT/SQLite và harness tổng hợp. | Kết nối OpenCTI thật, HTTPS thật. |
| STIX và xuất | Xuất bundle offline IOC đã duyệt; Indicator gộp liên nguồn; TAXII 2.1 chỉ đọc, blocklist TXT/CSV, luật Suricata/Sigma; validator theo profile có giới hạn. | Mapping TTP đầy đủ, OpenCTI import, danh tính máy cho firewall/SIEM, kiểm luật bằng Suricata và pySigma thật. |
| Hermes | Máy chủ MCP tám công cụ đọc; bot Telegram với đề xuất cục bộ chờ duyệt; dữ liệu fixture. | Chạy với OpenCTI/portal và Telegram thật, lịch bản tin, nối W05, kiểm thử hành động nhạy cảm. |
| Kiểm thử | Nhánh chính ngày 23/12/2026: 2.151 test Python đạt (3 bỏ qua), 479 test giao diện đạt (7 bỏ qua); smoke đầu-cuối trên lab 12/12; dữ liệu nghiệp vụ fixture/tổng hợp. | Phần portal của kịch bản đầu-cuối, hiệu năng 100.000 IOC, ổn định 7 ngày và khảo sát người dùng [CHỜ NHÓM]. |
| Mở rộng F18–F22 | Đặc tả chờ duyệt; MVP ngoại tuyến F19–F22. | Giao diện, sender Telegram, nối API/MCP, chạy trên dữ liệu thật; phần còn lại của F18 chuyển sang hướng phát triển. |

*Bảng 3.21 — Phân loại minh chứng hiện trạng và công việc còn lại.*

Test cục bộ chứng minh hành vi với fixture; không thay bằng chứng chạy OpenCTI, feed, LLM, corpus, Hermes hay connector Việt Nam thực.

### 3.12.3. Ma trận truy vết yêu cầu tới minh chứng dự kiến

| Mục tiêu B01 | Yêu cầu liên quan | Minh chứng cần thu cho chương thực nghiệm |
|---|---|---|
| M1 | F01, F02, F10 | Danh mục nguồn và quyền, log lịch, object OpenCTI, test dedup/retry và nguồn Việt Nam. |
| M2 | F03–F07 | Enrichment thật, giải thích điểm/allowlist, dashboard, artifact TXT/CSV/TAXII đã duyệt. |
| M3 | F09/X01 | Corpus khóa, rubric, nhãn, cohort C1–C4, P/R/F1, lỗi, chi phí/thời gian, kết quả an toàn. |
| M4 | F05, F11, W02–W05 | Demo luồng IOC, tài sản, CVE và review; ảnh/log, quyền, trạng thái, phản hồi người dùng. |
| M5 | F08, F14/A01, W05 | Log MCP/Telegram và test toàn bộ yêu cầu nhạy cảm; không có bypass/tự approve trong tập test. |
| M6 | N01–N05, N08–N10 | Dataset tải tổng hợp đến 100.000 IOC, p95, lỗi, RAM/disk, 7 ngày ổn định và tác vụ UX. |

*Bảng 3.22 — Truy vết mục tiêu nghiên cứu, yêu cầu và minh chứng.*

Chương thực nghiệm cần phân biệt test đơn vị, API cục bộ và tích hợp thực, ghi môi trường, commit, dữ liệu, tiêu chí và log.

## 3.13. Thiết kế các mở rộng F18–F22

Sau khi các lát cắt MVP chính có mã, nhóm lập thêm năm đặc tả mở rộng nhằm bù các chức năng mà OpenCTI chỉ cung cấp ở bản Enterprise Edition, đồng thời phục vụ nhu cầu vận hành của SME [E4]. Cả năm đặc tả đang ở trạng thái chờ duyệt; F19–F22 đã có lát cắt MVP ngoại tuyến (mục 4.8).

| Mã | Mục đích | Nguyên tắc thiết kế chính | Hiện trạng |
|---|---|---|---|
| F18 | Ma trận thay thế 15 tính năng EE bằng dịch vụ tự viết ngoài lõi OpenCTI CE | Không đọc, không dùng mã EE và không bật EE (ADR 0018); ưu tiên 7 mục P1, ước lượng 116 giờ trong tổng 232 giờ | Đặc tả; các mục ngoài F19–F22 đã cắt khỏi phạm vi, chuyển sang hướng phát triển |
| F19 | Playbook tự động theo luật YAML trên luồng sự kiện | Dry-run mặc định; chỉ dữ liệu TLP:CLEAR/GREEN sinh đề xuất; không ghi lõi, không chặn hay xóa tự động; có audit và outbox | MVP ngoại tuyến với nguồn sự kiện fixture |
| F20 | Tóm tắt tiếng Việt có dẫn chứng và hỏi đáp ngôn ngữ tự nhiên | Mỗi nhận định trích STIX ID; câu hỏi chuyển thành bộ lọc trong danh sách trắng, không sinh SQL/GraphQL tự do; chặn TLP:AMBER/RED với provider không cục bộ | MVP ngoại tuyến, mặc định mẫu/luật, LLM cục bộ tùy chọn |
| F21 | Báo cáo lỗ hổng tuần và gửi có duyệt | Báo cáo HTML từ read model W03; xem trước, người khác người tạo duyệt và khớp content_hash, sau đó gửi một lần; SMTP chỉ cấu hình qua biến môi trường | MVP ngoại tuyến với sender giả lập, chưa có giao diện |
| F22 | Nhật ký kiểm toán chuỗi băm và hồ sơ yêu cầu tình báo ưu tiên (Priority Intelligence Requirement, PIR) | SQLite chỉ ghi thêm, mỗi bản ghi nối băm của bản ghi trước, hàm verify_chain; API audit chỉ cho admin; hồ sơ PIR dùng để lọc CVE | MVP ngoại tuyến, chưa có giao diện |

*Bảng 3.23 — Các đặc tả mở rộng F18–F22.*

Các mở rộng giữ cùng ranh giới tin cậy với thiết kế chính: dữ liệu ngoài là không tin cậy, mọi hành động ra bên ngoài cần người duyệt, TLP được kiểm ở backend và thao tác được ghi audit. Một số quyết định còn mở, như nơi lưu hash đầu chuỗi bên ngoài hệ thống, audit lỗi thì chặn hay cho qua (fail-closed hay fail-open), thư viện sinh PDF và mô hình đa tenant.

## 3.14. Tiểu kết chương

Chương 3 trình bày yêu cầu, use case, kiến trúc, luồng dữ liệu, STIX/SQLite, bốn thành phần, kiểm soát an toàn và các mở rộng F18–F22.

Các lát cắt cục bộ là cơ sở tích hợp, không phải chứng nhận hệ thống hoàn chỉnh. Chương 4 mô tả cách hiện thực các thiết kế này và kết quả kiểm chứng.
