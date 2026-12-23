# CHƯƠNG 4. TRIỂN KHAI VÀ THỰC NGHIỆM

Chương 3 trình bày thiết kế hệ thống; chương này mô tả cách nhóm chuyển thiết kế thành mã nguồn và kiểm chứng từng lát cắt, sau đó trình bày thiết lập và kết quả thực nghiệm. Đối với một doanh nghiệp vừa và nhỏ (SME), lợi ích hướng tới là giúp nhân viên IT tra cứu dấu hiệu nghi vấn, nhận biết lỗ hổng cần xem xét, tập hợp bằng chứng và chuyển người có thẩm quyền quyết định, thay vì phải tự đọc nhiều báo cáo rời rạc. Hệ thống không tự động chặn địa chỉ mạng, không tự vá lỗ hổng và không thay thế chuyên viên phân tích.

**Mốc đối chiếu: 23/12/2026.** Chương mô tả mã nguồn trên nhánh chính của kho mã [E5] tại mốc này. Số liệu kiểm thử lấy từ lần chạy lại toàn bộ bộ test trên nhánh chính ngày 23/12/2026 và từ các biên bản vận hành, nghiệm thu [E6]; các mốc lịch sử lấy từ nhật ký tiến độ [E7]. Số liệu luồng đầu-cuối trên lab (mục 4.11.7) lấy từ các biên bản chạy lab ngày 19–23/12/2026 [E6].

Phần đã hiện thực gồm thư viện xử lý IOC (Indicator of Compromise — dấu hiệu có thể liên quan đến xâm nhập) kèm làm giàu và gộp IOC liên nguồn, extractor (bộ trích thông tin từ báo cáo), bộ lập lịch thu thập với bốn feed IOC quốc tế (Feodo Tracker, CERT-FR, IPsum, ThreatFox) và hai connector tin tiếng Việt, portal nghiệp vụ có bảng điều khiển và trang xuất dữ liệu cho thiết bị phòng thủ, máy chủ MCP và bot Telegram chạy với dữ liệu giả lập, các lát cắt mở rộng F19–F22, bộ dữ liệu đánh giá và bộ máy đánh giá chương 4. OpenCTI đã chạy trên lab với dữ liệu MITRE ATT&CK và CISA KEV; portal đã hiển thị ảnh chụp CVE thật nạp từ CISA KEV và NVD; bốn feed IOC đã được tải thật; luồng đầu-cuối trên lab, từ feed IOC qua OpenCTI tới blocklist và TAXII, đã chạy đạt ngày 19/12/2026 với ba feed đầu, và ThreatFox được thêm trên lab ngày 23/12/2026 (mục 4.11.7). Phần AI vẫn dùng phản hồi mô phỏng; dữ liệu nghiệp vụ (tài sản, vai trò, bản nháp) là giả lập. Việc đối chiếu catalog MITRE ATT&CK chính thức trong extractor là kiểm dữ liệu tham chiếu ngoại tuyến, không phải kiểm mô hình AI bằng báo cáo thật. Chưa có LLM thật [CHỜ LLM] và chưa có nhãn gold do nhóm gán cho phần IOC của corpus [CHỜ NHÓM].

## 4.1. Môi trường, tổ chức mã nguồn và phạm vi triển khai

### 4.1.1. Môi trường phát triển và các công nghệ đã sử dụng

Nhóm triển khai theo kiến trúc mô-đun. Python xử lý dữ liệu và nghiệp vụ; FastAPI cung cấp API HTTP; SQLite lưu trạng thái và nhật ký cục bộ; Next.js/React hiển thị giao diện. JSON và STIX 2.1 (Structured Threat Information Expression — định dạng trao đổi thông tin về mối đe dọa) là các hợp đồng dữ liệu giữa các mô-đun.

| Thành phần | Công nghệ/phiên bản ghi trong mã và hồ sơ | Phạm vi |
|---|---|---|
| Thư viện IOC, làm giàu, extractor, connector, bộ lập lịch | Python 3.12 theo hướng dẫn connector/extractor; thư viện chuẩn (urllib, sqlite3), pypdf ghim trong requirements-local-ingest.lock | Chạy ngoại tuyến với văn bản, fixture và bộ kiểm thử; gọi mạng thật chỉ khi bật cờ live. |
| API nghiệp vụ | FastAPI 0.119.1, Pydantic 2.14.3, PyJWT 2.15.1 theo requirements và README API | API cục bộ; xác thực bằng JWT tổng hợp trong kiểm thử. |
| Kho nghiệp vụ | SQLite, migration tường minh, transaction, version và audit | Bản nháp, lựa chọn, tài sản, trạng thái CVE. Không phải kho CTI trung tâm. |
| Portal | Next.js 16.4.6, React 19.3.1, TypeScript 6.0.3, Tailwind CSS 4.3.5 theo package.json | Các màn duyệt, tra cứu, tài sản và lỗ hổng. |
| Kiểm thử | pytest, Vitest 5.1.0, Testing Library; HTTP/browser harness; stix2_validator | Kiểm hợp đồng, tình huống lỗi và tích hợp cục bộ. |
| OpenCTI | Bản phát hành thường 7.261124.0, không dùng dòng LTS vì cần khóa bản quyền LTS riêng; tám image ghim digest | Đã chạy trên lab với connector MITRE ATT&CK và CISA KEV (mục 4.9); portal chưa kết nối trực tiếp. |
| MCP và bot | SDK Python mcp 1.30.0 (FastMCP, stdio), python-telegram-bot 22.8; pycti 7.261124.0 cho chế độ live | Chạy với fixture; chế độ live chưa nghiệm thu. |

*Bảng 4.1 — Công nghệ và mức hiện thực tại mốc đối chiếu.*

Hồ sơ portal yêu cầu Node.js từ 22.12 trở lên. Lần chạy lại bộ kiểm thử và các phép đo ở mục 4.11 dùng một máy phát triển chạy Windows 11 Pro, CPU Intel Core i5-12450H (8 nhân, 12 luồng), RAM 48 GB, Python 3.15.0 [E6]; CI kiểm thêm trên Linux với Python 3.12. Lab OpenCTI chạy trong WSL Ubuntu 24.04 trên cùng máy. Máy Ubuntu i3/16 GB dự kiến cho triển khai chưa được đo; số liệu hiệu năng trong chương này chỉ đại diện cho máy phát triển nêu trên.

### 4.1.2. Cấu trúc mã nguồn

| Thư mục tương đối từ gốc repo | Chức năng hiện có |
|---|---|
| core/phonghoa_core/ | Nhận diện, chuẩn hóa, trích xuất, allowlist và tính điểm IOC; gộp IOC liên nguồn (dedup.py); làm giàu IOC (enrich/). |
| connectors/common/, connectors/mst/, connectors/vsec/ | Mô hình Article, fetcher, parser riêng theo nguồn, xuất bundle STIX. |
| connectors/feodo/, connectors/certfr/, connectors/scheduler/ | Hai feed IOC quốc tế và bộ lập lịch chạy các nguồn theo chu kỳ, lưu trạng thái, gộp IOC và xuất bundle STIX. |
| connectors/playbook/ | Playbook F19: nguồn sự kiện, luật YAML, dry-run, SQLite lưu cursor, audit và outbox. |
| mcp-server/phonghoa_mcp/, mcp-server/hermes_bot/ | Máy chủ MCP chỉ đọc và bot Telegram. |
| extractor/phonghoa_extractor/ | Bằng chứng IOC, kiểm dấu hiệu chèn lệnh, ingest, adapter LLM giả lập, ATT&CK, evaluator, kho nháp, xuất STIX, tóm tắt AI và hỏi đáp (F20). |
| extractor/ingest/, ingest_queue/, draft/, eval/, llm/ (trong extractor/) | CLI nhập liệu, tạo/lưu bản nháp, đánh giá (gồm bộ máy đánh giá chương 4) và xuất kết quả. |
| extractor/dataset/ | Danh mục corpus 44 báo cáo, công cụ tải và trích văn bản, bảng gán nhãn, hệ số kappa, xuất nhãn gold, bộ chuyển đổi AnnoCTR. |
| portal_api/ | API xác thực, tra cứu, làm giàu theo yêu cầu, tài sản, CVE, bảng điều khiển, xuất blocklist/luật/TAXII, hàng đợi và quyết định duyệt; nạp CVE từ KEV/NVD; báo cáo và gửi có duyệt (F21); nhật ký chuỗi băm và PIR (F22). |
| portal/web/ | App Router, component, adapter nguồn dữ liệu, parser HTTP, tài nguyên ngôn ngữ và kiểm thử frontend. |
| tools/local_integration/ | Runner, gateway same-origin, fixture và các ma trận kiểm thử HTTP/browser. |
| deploy/demo/ | Cấu hình OpenCTI 7.261124.0 ghim digest, connector MITRE và ImportFileStix; đã chạy trên lab. |

*Bảng 4.2 — Phân bố trách nhiệm trong mã nguồn.*

![Hình 4.1 — Kiến trúc hiện thực cục bộ](hinh/hinh-4-1-kien-truc-cuc-bo.png)

*Hình 4.1 — Kiến trúc hiện thực cục bộ. Dữ liệu vào là fixture và báo cáo giả lập, trừ khi bật chế độ live. OpenCTI trên lab vẽ nét đứt vì portal chưa truy vấn trực tiếp, chỉ đọc tệp ảnh chụp do job đồng bộ ghi.*

Sự tách biệt giữa giao diện và adapter có ý nghĩa: khi chưa có nguồn CTI thật, nhóm vẫn có thể kiểm giao diện và lỗi API bằng cùng hợp đồng dữ liệu. Không chuyển ngầm sang mẫu khi nguồn API không khả dụng, vì như vậy người dùng dễ nhầm dữ liệu minh họa với tình hình thực tế.

## 4.2. Thư viện xử lý và chấm điểm IOC (core)

### 4.2.1. Nhận diện và chuẩn hóa

Thư viện core/phonghoa_core/ioc.py định nghĩa IocType gồm IPv4, IPv6, domain, URL, email và ba loại hash MD5, SHA-1, SHA-256. Hash là chuỗi dấu vân tay của dữ liệu, có thể dùng để đối chiếu tệp nghi vấn mà không cần mở tệp. Đối tượng Ioc bất biến, gồm loại và giá trị, thuận tiện cho khử trùng lặp.

Báo cáo thường vô hiệu hóa đường dẫn (defang) để tránh bấm nhầm, chẳng hạn example[.]org. Hàm refang khôi phục chuỗi để xử lý; normalize chuyển tên miền về dạng chuẩn, bỏ dấu chấm cuối, chuyển IDN sang ASCII/Punycode, đưa hash về chữ thường, chuẩn hóa IP và loại IP không định tuyến công khai ở nhánh xử lý IP. Với URL, mã giữ hoa thường trong path/query khi chuẩn hóa scheme/host. Khi hiển thị, hàm display gọi defang để giảm khả năng bấm nhầm. Không truy cập IOC chỉ vì trích được chuỗi.

Ví dụ mã sử dụng đúng giao diện thư viện, dữ liệu minh họa:

~~~python
from phonghoa_core.ioc import normalize

a = normalize("EXAMPLE.ORG.")
b = normalize("example[.]org")
assert a == b
assert a.display() == "example[.]org"
~~~

*Đoạn mã 4.1 — Khử trùng lặp theo loại và giá trị chuẩn hóa.*

Trong extract.py, baseline regex lấy URL, email, hash, IPv4 rồi tên miền; sau mỗi nhóm, vùng đã khớp được thay bằng khoảng trắng để tránh tính lại host trong URL. Danh sách đuôi tệp phổ biến giảm nhầm tên tệp thành tên miền; dict.fromkeys loại IOC trùng. Hàm extract_cves nhận dạng mã CVE theo cú pháp, viết hoa, khử trùng; không xác minh mã đó tồn tại trong cơ sở dữ liệu CVE. Bộ nhận diện đơn lẻ hỗ trợ IPv6, nhưng chuỗi regex trích từ văn bản hiện không có mẫu IPv6 riêng. C1 chưa hiểu ngữ cảnh, có thể nhầm hạ tầng nạn nhân với IOC của đối tượng gây hại, và không tự suy ra TTP (Tactics, Techniques and Procedures — chiến thuật, kỹ thuật và quy trình).

### 4.2.2. Allowlist và điểm ưu tiên

Allowlist là danh sách ngoại lệ để tránh xử lý nhầm hạ tầng hợp pháp. allowlist.py kiểm IP theo CIDR (cách biểu diễn dải địa chỉ mạng) và kiểm domain theo ranh giới nhãn, không khớp đơn thuần theo hậu tố ký tự. Với URL, chỉ trang gốc không có query của domain được liệt kê mới thuộc ngoại lệ mặc định; không suy rằng mọi đường dẫn trên dịch vụ hợp pháp đều an toàn.

scoring.py hiện thực công thức đã nêu tại mục 3.5.4: S = min(100, 100 × R × (1 − exp(−0,7n)) × exp(−λd) × A), trong đó R là độ tin cậy nguồn, n là số xác nhận, d là số ngày kể từ lần cuối ghi nhận và A bằng 1,3 nếu liên quan tài sản, ngược lại bằng 1. Điểm được làm tròn về số nguyên; allowlist hoặc không có xác nhận trả 0. λ theo loại: IP 0,05; URL 0,04; domain/email 0,02; hash 0,002 mỗi ngày. Thang Admiralty A–F được ánh xạ thành các giá trị 0,95; 0,8; 0,6; 0,4; 0,2; 0,5. Đây là các tham số thiết kế, chưa được hiệu chỉnh bằng dữ liệu vận hành.

Trích đoạn rút gọn từ hàm score (đã lược kiểm tra đầu vào và phần giải thích):

~~~python
confirm = 1 - math.exp(-CONFIRMATION_RATE * inp.confirmations)
fresh = math.exp(-DECAY_PER_DAY[inp.ioc_type] * inp.days_since_last_seen)
asset = 1 + ASSET_BONUS if inp.asset_match else 1.0
value = min(100.0, 100 * inp.reliability * confirm * fresh * asset)
~~~

*Đoạn mã 4.2 — Cách tính điểm có thể giải thích.*

Kết quả trả score, parts và reason để nhân viên IT biết vì sao cần ưu tiên một dấu hiệu. Hàm penalize_false_positive giảm độ tin cậy mỗi lần được báo nhầm 0,02, với sàn 0,1; hàm mới có test đơn vị, chưa luồng nào trong hệ thống gọi tới, và chưa có vòng phản hồi thực tế hoặc tác vụ scorer định kỳ (mục 4.12). Điểm cao không phải xác suất doanh nghiệp bị tấn công và không kích hoạt chặn tự động.

Kiểm thử core/tests bao gồm chuẩn hóa, trích xuất, allowlist, điểm, gộp liên nguồn, làm giàu và preflight cấu hình demo; trên nhánh chính có 193 ca, cùng đạt trong lần chạy ngày 23/12/2026 (Hình 4.2).

![Hình 4.2 — Kết quả kiểm thử core và hai lượt tra cứu qua API cục bộ, một IOC có điểm kèm lý do và một IOC thuộc allowlist](hinh/hinh-4-2-core-va-tra-cuu.png)

*Hình 4.2 — Kết quả kiểm thử core và hai lượt tra cứu qua API cục bộ, một IOC có điểm kèm lý do và một IOC thuộc allowlist. Đầu ra thật của lệnh chạy ngày 23/12/2026 trên dữ liệu giả lập.*

### 4.2.3. Làm giàu IOC (F03)

Làm giàu (enrichment) là bổ sung ngữ cảnh cho một IOC từ dịch vụ bên ngoài: ai sở hữu tên miền, địa chỉ IP thuộc mạng nào, bao nhiêu công cụ quét đánh giá là độc hại. Gói core/phonghoa_core/enrich/ hiện thực năm provider (Bảng 4.3). Nhóm chọn tự viết thư viện nhỏ thay cho connector làm giàu của OpenCTI để kiểm TLP, cache và hạn mức ở một chỗ, chạy được ngoại tuyến bằng fixture và dùng chung cho portal, CLI và máy chủ MCP [E9]. Thư viện chỉ dùng urllib và sqlite3 của Python.

| Provider | Loại IOC | Khóa API | Hạn mức đặt trong mã | Tác động lên điểm F04 |
|---|---|---|---|---|
| WHOIS/RDAP (qua rdap.org) | IPv4, IPv6, domain | Không cần | 30 lượt/phút | Chỉ ngữ cảnh |
| GeoIP/ASN (IPinfo Lite) | IPv4, IPv6 | Có | 60 lượt/phút | Chỉ ngữ cảnh |
| VirusTotal | IP, domain, URL, hash | Có | 4 lượt/phút, 500 lượt/ngày | +1 xác nhận khi ≥ 3 engine báo độc hại |
| AbuseIPDB | IPv4, IPv6 | Có | 1.000 lượt/ngày | +1 xác nhận khi điểm lạm dụng ≥ 75 |
| Shodan | IPv4, IPv6 | Có | 1 lượt/giây, 1.000 lượt/ngày | Chỉ ngữ cảnh |

*Bảng 4.3 — Năm provider làm giàu và quy tắc tính điểm, theo đặc tả F03 [E9].*

Với mỗi provider, quy trình kiểm theo thứ tự cố định. Trước hết là chặn TLP: chỉ TLP:CLEAR và TLP:GREEN được gửi ra ngoài; TLP:AMBER, TLP:AMBER+STRICT, TLP:RED và mọi nhãn lạ nhận trạng thái blocked_tlp trước khi đọc cache hay gọi mạng. Tiếp theo, provider thiếu khóa API hoặc chưa bật cờ gọi mạng thật (mặc định tắt) nhận trạng thái disabled thay vì báo lỗi. Sau đó mới đọc cache SQLite 24 giờ (chỉ lưu kết quả ok và not_found), kiểm hạn mức theo cửa sổ trượt lưu trong cùng tệp SQLite nên đúng cả giữa nhiều lần chạy, rồi gọi HTTPS với timeout 10 giây. Lỗi HTTP 429, 5xx hoặc lỗi mạng được thử lại tối đa hai lần, cách nhau 1 và 2 giây. Thông báo lỗi chỉ ghi mã HTTP hoặc tên lỗi, không ghi URL hay khóa. Sáu trạng thái ok, not_found, disabled, blocked_tlp, rate_limited và error giúp giao diện phân biệt "không có dữ liệu" với "không được phép gọi" hay "nguồn lỗi".

Khi làm giàu trong luồng tra cứu, mức TLP dùng để chặn được lấy từ bản ghi đầy đủ và các nguồn của IOC, không theo vai trò người hỏi; không đọc được mức TLP thì coi như TLP:RED. Nhờ vậy, một nhân viên IT không thể vô tình gửi một IOC TLP:AMBER ra dịch vụ bên ngoài chỉ vì góc nhìn của vai IT đã lọc mất nhãn đó. IOC thuộc allowlist không được làm giàu.

Chính trạng thái blocked_tlp lại có thể tiết lộ thông tin: nếu nhân viên IT thấy "không gửi ra ngoài vì TLP", họ biết kho đang giữ dữ liệu AMBER hoặc RED về IOC đó dù không được xem. Vì vậy route GET /api/ioc/enrichment trong portal_api/enrichment_api.py chỉ trả lý do thật cho analyst và admin [E5]. Với vai IT, ba trạng thái not_found, rate_limited và blocked_tlp được thay bằng cùng một kết quả trung tính: not_found với câu "chưa có dữ liệu để hiển thị cho IOC này", không có nhãn "từ cache". Riêng IOC bị chặn mà provider chưa bật (thiếu khóa hoặc tắt gọi mạng) thì hiện disabled như mọi IOC khác. Test tra hai lần liên tiếp một IOC bị chặn và một IOC thường mà nguồn báo không có dữ liệu (lần hai đọc từ cache) hoặc báo hết hạn mức, rồi đòi phản hồi của vai IT giống nhau từng byte; analyst vẫn thấy lý do thật. Hạn chế còn lại: trạng thái error (nguồn ngoài lỗi hoặc không phản hồi) vẫn hiện cho vai IT, nên khi một provider đang lỗi, IOC thường hiện error còn IOC bị chặn hiện kết quả trung tính.

Kết quả làm giàu tác động lên điểm F04 qua một hàm riêng (score_with_enrichment); công thức gốc ở mục 4.2.2 giữ nguyên. Mỗi xác nhận từ VirusTotal hoặc AbuseIPDB được tính như thêm một nguồn độc lập có độ tin cậy Admiralty C (0,6), độ tin cậy chung là trung bình theo số nguồn. Ví dụ, một IOC chưa có trong feed nhưng được VirusTotal xác nhận có điểm 100 × 0,6 × (1 − e^−0,7) ≈ 30. Ngưỡng 3 engine và 75 điểm là lựa chọn của nhóm, chưa được hiệu chỉnh trên dữ liệu thật.

Kiểm thử của F03 chạy hoàn toàn trên phản hồi giả lập lưu trong core/tests/fixtures/enrich. Chưa có lần chạy với khóa API thật, nên hai tiêu chí của đặc tả là "ít nhất ba nguồn chạy thật" và "không vượt hạn mức miễn phí trong 7 ngày" chưa được kiểm [CHỜ NHÓM]. Điều khoản dùng VirusTotal Public API cho doanh nghiệp và hạn mức thật của rdap.org, IPinfo Lite, Shodan chưa được đối chiếu với tài liệu của nhà cung cấp [CẦN KIỂM].

## 4.3. Thành phần 1 — Connector nguồn tiếng Việt và thu thập theo lịch

### 4.3.1. Kiến trúc dùng chung

Connector là mô-đun chuyển tin từ nguồn bên ngoài về một hợp đồng dữ liệu mà hệ thống hiểu được. Nhánh chính có hai connector tin tiếng Việt: MST (Cổng Thông tin điện tử Bộ Khoa học và Công nghệ) và VSEC (Công ty Cổ phần An ninh mạng Việt Nam). Cả hai chưa chạy live và chưa đưa dữ liệu vào OpenCTI. Hai connector feed IOC quốc tế và bộ lập lịch chung được trình bày ở mục 4.3.4.

connectors/common/articles.py định nghĩa Article với title, url, published, iocs và cves; ParseResult gồm danh sách bài, số bài đọc và số bài bỏ qua. Fetcher và BundleBuilder dùng chung; từng nguồn giữ parser, cấu hình truy xuất và profile STIX riêng. Quá trình xử lý gồm nhận RSS/HTML, kiểm kích thước và nội dung, lọc chủ đề, xác thực liên kết/ngày, lấy tiêu đề và mô tả, trích IOC/CVE qua core, loại dữ liệu không phù hợp rồi xuất tệp STIX để kiểm tra.

| Tiêu chí | MST | VSEC |
|---|---|---|
| Nguồn công bố | mst.gov.vn, danh mục RSS index.rss | vsec.com.vn/tin-tong-hop-vi/ |
| Định dạng | RSS 2.0, title/description/link/pubDate | HTML trang danh mục, title/excerpt/link/date |
| Kiểm đầu vào | XML UTF-8, cấm DTD/entity, giới hạn 2 MiB/100 bài, link HTTPS đúng host và đuôi .htm | HTMLParser không chạy JavaScript; bỏ script/style/template/noscript; giới hạn 2 MiB/100 thẻ, link đúng chuyên mục |
| Thời gian | Ngày RSS phải có múi giờ, đổi UTC | Chỉ có ngày; quy ước đầu ngày UTC+7 đổi UTC, không giả định giờ công bố |
| TLP mặc định | CLEAR, marking WHITE tương thích STIX 2.1 | GREEN, marking GREEN |
| Fixture | synthetic.rss; mst_excerpt.rss (tái dựng rút gọn) | synthetic.html; vsec_excerpt.html (tái dựng rút gọn) |
| Đường xuất | Tệp JSON STIX; có nhánh pycti opt-in cho live, chưa nghiệm thu | Chỉ tệp JSON STIX, không có publish trực tiếp |

*Bảng 4.4 — So sánh hai connector đã có mã [E5].*

TLP (Traffic Light Protocol) là nhãn quy định phạm vi chia sẻ, không phải giấy phép tái sử dụng nội dung. Hai nguồn đều ở mức Admiralty F (chưa đánh giá độ tin cậy IOC). Mẫu tái dựng chỉ mô phỏng cấu trúc tin, không phải dữ liệu tải trực tiếp. Hồ sơ SOURCE.md của VSEC ghi nhận đã kiểm cấu trúc nguồn ngày 26/11: robots.txt HTTP 200 rỗng, hai RSS ứng viên HTTP 520, trang danh mục HTTP 200. Đó là quan sát kỹ thuật phục vụ thiết kế parser, không phải lần thu nhận live của connector. Với MST, endpoint RSS được xác định từ danh mục, chưa kiểm phản hồi RSS thật trên lab. Không thực hiện thu thập web mới trong lần biên soạn này.

### 4.3.2. Parser, giới hạn truy xuất và provenance

Parser MST dùng ElementTree, từ chối XML chứa DTD/entity và lọc bài theo chủ đề. Parser VSEC nhận các thẻ content-item, date__content, h3.title và excerpt-wrapper; chỉ nhận một liên kết bài hợp lệ. Hai bên chỉ đọc metadata/đoạn mô tả, không mở toàn văn hoặc truy cập IOC. Bộ lọc observable loại email và kiểm URL; VSEC còn từ chối fragment, userinfo và host nguồn kể cả subdomain. Không dùng kết quả regex để kết luận độc hại.

Fetcher dùng chung kiểm robots trước khi tải, timeout 15 giây, tối thiểu 5 giây giữa request, tối đa 5 lượt thử với backoff và Retry-After, cache bộ nhớ một giờ, giới hạn 2 MiB và không tự theo redirect. VSEC chấp nhận robots rỗng theo quan sát đã ghi; MST yêu cầu nội dung robots phù hợp. Các giới hạn là cấu hình mã, không phải số đo tải thực. Bộ lập lịch chung (mục 4.3.4) đã khai báo chu kỳ 60 phút cho hai nguồn này nhưng để tắt chế độ live. Quyền thu thập, lưu và chia sẻ phải được xác minh riêng trước khi bật live.

Trong chế độ fixture, CLI đánh dấu synthetic; không nhập OpenCTI. Ví dụ quy trình kiểm ngoại tuyến (lệnh tham khảo từ README; chỉ chạy ở môi trường kiểm thử được phép):

~~~powershell
$env:PYTHONPATH = "core"
python -m connectors.mst.src.main --fixture connectors/mst/tests/fixtures/synthetic.rss --output bundle-mst-demo.json
python -m connectors.vsec.src.main --fixture connectors/vsec/tests/fixtures/synthetic.html --output bundle-vsec-demo.json
python -m pytest connectors/mst/tests connectors/vsec/tests
stix2_validator --version 2.1 --enforce-refs bundle-vsec-demo.json
~~~

*Đoạn mã 4.3 — Tái lập lát cắt connector ngoại tuyến; các tệp output phải chưa tồn tại.*

### 4.3.3. Bundle STIX và cách kiểm chứng

BundleBuilder trong connectors/common/to_stix.py chuyển IOC thành STIX Cyber-observable Object (SCO — đối tượng quan sát), CVE thành Vulnerability và bài tin thành Report có external_references trỏ nguồn. Identity biểu diễn tổ chức nguồn, marking-definition biểu diễn phạm vi chia sẻ. Report có nhãn unverified và có synthetic nếu từ fixture. Không tạo Indicator khẳng định dấu hiệu độc hại. UUIDv5 theo khóa xác định và canonical JSON làm ID ổn định; SCO dùng namespace chung, Report/Identity/Vulnerability dùng profile riêng. Vì vậy, CVE cùng mã từ hai nguồn có thể có ID khác; nhập/hợp nhất trên OpenCTI chưa kiểm.

Trích mã rút gọn từ BundleBuilder:

~~~python
related = [self._sco(ioc) for ioc in article.iocs]
related += [self._vulnerability(cve, identity["id"]) for cve in article.cves]
objects.update((o["id"], o) for o in related)
~~~

*Đoạn mã 4.4 — Tạo và khử trùng các đối tượng theo ID trong bundle.*

Các test connector kiểm parser, dữ liệu biên, URL/ngày sai, mock fetch, cấu trúc/ID bundle và trường hợp CLI. Nhánh chính có 14 ca test cho MST và 12 ca cho VSEC, cùng đạt trong lần chạy toàn bộ ngày 23/12/2026 (mục 4.10.3).

![Hình 4.3 — Hai lượt chạy connector MST và VSEC trên fixture tổng hợp](hinh/hinh-4-3-connector-cli.png)

*Hình 4.3 — Hai lượt chạy connector MST và VSEC trên fixture tổng hợp (SYNTHETIC), kèm số bài hợp lệ và bị loại; chạy ngày 23/12/2026.*

![Hình 4.4 — Trích bundle STIX của connector MST tạo từ fixture tổng hợp và kết quả stix2_validator](hinh/hinh-4-4-bundle-stix.png)

*Hình 4.4 — Trích bundle STIX của connector MST tạo từ fixture tổng hợp và kết quả stix2_validator. Các trường không liên quan đã lược; chạy ngày 23/12/2026.*

### 4.3.4. Bộ lập lịch, feed IOC quốc tế và gộp liên nguồn (F01/F02)

Bộ lập lịch connectors/scheduler chỉ dùng thư viện chuẩn của Python, không cần hàng đợi hay cơ sở dữ liệu ngoài. Mỗi nguồn được khai báo trong sources.toml với chu kỳ riêng (tối thiểu 5 phút), cờ xác nhận điều khoản và tệp fixture dùng ở chế độ mặc định. Mỗi lượt chạy giữ một khóa tệp tạo nguyên tử để hai tiến trình không chạy chồng; khóa cũ hơn 2 giờ được coi là của tiến trình đã chết. Tệp state.json lưu lần chạy cuối, lần thành công, số bản ghi, số lỗi, lần chạy kế tiếp cùng ETag và Last-Modified của nguồn. Lượt sau gửi GET có điều kiện; nguồn chưa đổi trả HTTP 304 nên không phải tải lại. Khi lỗi, thời gian chờ tăng gấp đôi từ 5 phút, tối đa 24 giờ; dữ liệu cũ được giữ và lỗi của một nguồn không chặn nguồn khác. Chế độ live bỏ qua nguồn chưa xác nhận điều khoản và không trộn dữ liệu fixture với dữ liệu thật [E9].

| Nguồn | Định dạng | Chu kỳ | Điều khoản | Live mặc định |
|---|---|---|---|---|
| abuse.ch Feodo Tracker [26] | JSON, IP máy chủ điều khiển botnet | 30 phút | CC0 theo điều khoản của abuse.ch | Bật |
| CERT-FR (ANSSI), feed MISP công khai [27] | JSON MISP: IP, domain, URL, hash | 6 giờ, tối đa 10 sự kiện mới mỗi lượt | IOC gắn TLP:CLEAR, được phân phối tự do | Bật |
| CISA KEV và NVD | JSON CVE | 24 giờ | CC0 (KEV); công khai kèm thông báo NVD | Bật |
| IPsum (stamparm) | TXT, IP có mặt trên ít nhất 5 blacklist công khai | 6 giờ | The Unlicense | Bật |
| abuse.ch ThreatFox | JSON qua API, cần khóa: IP, domain, URL, hash kèm tên mã độc | 60 phút | Miễn phí cho mục đích phi lợi nhuận; mục 7.3 hạn chế sao chép và sản phẩm phái sinh nên chỉ dùng trong lab | Bật khi có khóa |
| MST, VSEC | RSS, HTML tin tức | 60 phút | Chưa xác nhận quyền lưu và chia sẻ | Tắt |
| MITRE ATT&CK | Connector chính thức của OpenCTI | Theo cấu hình lab | Điều khoản ATT&CK | Theo lab |

*Bảng 4.5 — Các nguồn trong bộ lập lịch tại ngày 23/12/2026, theo đặc tả F01 [E9] và biên bản chạy lab [E6].*

Theo cách đếm của đặc tả F01, các nguồn chạy live mặc định gồm Feodo Tracker, CERT-FR, CISA KEV, NVD và MITRE ATT&CK, tức năm nguồn. Tuy nhiên đề cương quy định ATT&CK, NVD và KEV là dữ liệu ngữ cảnh, không tính là feed IOC (mục 3.2.1), nên số feed IOC đã chạy thật là bốn: Feodo Tracker, CERT-FR, IPsum và ThreatFox. IPsum được chọn vì miễn phí, không cần tài khoản, cập nhật hằng ngày và dùng giấy phép The Unlicense; các nguồn khác được khảo sát cùng đợt bị loại vì cần khóa, robots.txt cấm, không tìm thấy giấy phép, chỉ cho dùng phi thương mại hoặc đã ngừng cập nhật [E6]. ThreatFox dùng khóa Auth-Key do nhóm đăng ký, đã chạy trên lab ngày 23/12/2026 (mục 4.11.7). URLhaus đã có connector nhưng đang tắt vì robots.txt của máy chủ API cấm truy cập tự động; AlienVault OTX cần khóa API [CHỜ NHÓM]. Dữ liệu abuse.ch lấy qua API chỉ được dùng trong lab, chưa phát lại cho bên ngoài; muốn đưa vào blocklist hay TAXII cho doanh nghiệp thật thì phải hỏi abuse.ch trước. Feed SSL Blacklist của abuse.ch đã được thử và bị loại vì tệp nguồn ghi đã ngừng cập nhật từ 03/01/2025.

Mô-đun core/phonghoa_core/dedup.py hiện thực F02. Mỗi lần một nguồn báo một IOC là một lần ghi nhận gồm IOC đã chuẩn hóa, tên nguồn, độ tin cậy, thời điểm thấy đầu và cuối, URL tham chiếu và TLP. Hàm merge gom các lần ghi nhận theo cặp (loại, giá trị chuẩn hóa); một nguồn báo nhiều lần vẫn chỉ tính là một nguồn. Mỗi IOC sau khi gộp thành đúng một Indicator STIX 2.1:

- ID tất định UUIDv5 tính trên pattern, theo cùng cách sinh ID của thư viện pycti, để OpenCTI tự gộp khi nhập lặp; trên lab, 26/26 Indicator mẫu có standard_id trong OpenCTI trùng đúng ID tất định này [E6];
- external_references có một mục cho mỗi nguồn, kèm thời điểm thấy riêng của nguồn đó; URL tham chiếu có thêm ID của Indicator ở phần sau dấu #, vì OpenCTI gộp các tham chiếu trùng URL và sẽ làm mốc của IOC này đè mốc của IOC khác (mục 4.11.7);
- valid_from là lần thấy sớm nhất, modified là lần thấy muộn nhất; không dùng giờ chạy, nên chạy lại cho bundle giống hệt;
- confidence = 100 × R̄ × (1 − e^(−0,7k)), với R̄ là độ tin cậy trung bình và k là số nguồn, tức công thức F04 khi chưa tính suy giảm; suy giảm theo thời gian được tính lúc tra cứu và lúc xuất;
- TLP là mức chặt nhất trong các nguồn; nhãn lạ bị từ chối để không hạ mức chia sẻ.

Feodo Tracker và CERT-FR được gán mức Admiralty B (R = 0,8) theo quyết định của nhóm, nên một nguồn cho confidence 40 và hai nguồn cho 60. Tin tức MST và VSEC không góp vào Indicator gộp, vì hồ sơ nguồn của hai connector chỉ cho phép xuất observable ở trạng thái chưa xác minh. IOC thuộc allowlist mặc định bị bỏ trước khi xuất.

~~~powershell
$env:PYTHONPATH = "core"
python -m connectors.scheduler.run --state-dir data/scheduler-demo
python -m connectors.scheduler.run --live --only feodo --only certfr --state-dir data/scheduler
~~~

*Đoạn mã 4.5 — Chạy bộ lập lịch trên fixture (dòng 2) và chạy live hai feed IOC (dòng 3).*

Trên nhánh chính, phần này có 22 ca kiểm gộp liên nguồn, 96 ca kiểm bộ lập lịch, đẩy vào OpenCTI và sinh quan hệ, 8 ca cho Feodo Tracker, 6 ca cho CERT-FR, 7 ca cho IPsum và 18 ca cho ThreatFox, đều chạy ngoại tuyến trên fixture giả lập. Một ca kiểm ba nguồn giả báo cùng một tên miền viết theo ba cách (chữ hoa có dấu chấm cuối, dạng defang và dạng chuẩn) và khẳng định kết quả là một Indicator với ba tham chiếu nguồn.

Ngày 19/12/2026, hai feed IOC được chạy live một lần qua bộ lập lịch [E6]. Feodo Tracker trả 5 IP hợp lệ, không bản ghi nào bị loại. CERT-FR trả 10 sự kiện với 1.005 thuộc tính, trong đó 791 IOC hợp lệ và 214 thuộc tính bị loại (loại thuộc tính không hỗ trợ, email, URL chứa thông tin đăng nhập, IP nội bộ hoặc giá trị hỏng); theo loại có 292 domain, 149 MD5, 135 IPv4, 91 SHA-256, 87 SHA-1 và 37 URL. Bước gộp nhận 796 bản ghi và tạo 790 Indicator, tỉ lệ 1,008; hai nguồn chưa trùng IOC nào, 6 bản ghi trùng nằm giữa các sự kiện của CERT-FR. Bundle kết quả hợp lệ STIX 2.1 theo stix2-validator ở chế độ kiểm tham chiếu, 0 lỗi. Dữ liệu live chỉ lưu ngoài kho mã.

Dữ liệu của hai feed này đã cũ: các sự kiện CERT-FR có ngày từ 2020 đến 2024, và lần sửa đổi gần nhất của tệp Feodo là 30/06/2026. Với hệ số suy giảm của F04, lần mô phỏng đồng bộ và xuất trên dữ liệu này cho mọi IOC điểm dưới ngưỡng xuất 20 [E6], nên blocklist và TAXII sẽ trống nếu chỉ dùng hai nguồn này. Đây là hành vi đúng của cơ chế suy giảm, vì IOC cũ không nên bị chặn, nhưng cho thấy hệ thống cần thêm nguồn cập nhật hằng ngày. Lần chạy đầu-cuối trên lab xác nhận điều này với số thật (mục 4.11.7).

## 4.4. Thành phần 2 — Extractor từ báo cáo an toàn thông tin (X01)

### 4.4.1. Nhập TXT/PDF và bảo toàn bằng chứng

Một chuyên viên phân tích có thể nhận báo cáo tiếng Việt hoặc tiếng Anh về một sự cố. Thay vì sao chép thủ công từng dấu hiệu, extractor tạo danh sách ứng viên có vị trí trong văn bản để người duyệt đối chiếu.

local_ingest.py chỉ đọc tệp thường cục bộ định dạng TXT UTF-8 hoặc PDF có lớp text. IngestLimits mặc định giới hạn 8 MiB raw, 50 trang, 100.000 code point/trang, tổng 1.000.000 code point, timeout PDF 15 giây và kết quả child 16 MiB. Mã từ chối symlink/reparse và UNC, chụp snapshot bytes và tính SHA-256 của tệp gốc; PDF được phân tích bằng tiến trình con pypdf, kết quả được kiểm chặt rồi ghép text với phạm vi từng trang. TXT được chuẩn hóa xuống dòng theo hợp đồng; lưu hash raw và hash canonical text riêng. Không có OCR cho PDF ảnh, không khẳng định sandbox RAM/network cứng hay chống được mọi PDF đối kháng.

build_regex_draft trong drafts.py gọi extract_iocs, tìm quote nguyên văn, ground_iocs và scan; tạo JSON schema 1.0, status=pending, source.name/source.sha256, language vi/en, TLP (mặc định AMBER), text, items, injection_warning, findings, model=regex-C1 và cost_tokens=0. Metadata provenance gắn thêm khi ingest qua envelope; không đánh đồng hash byte gốc của PDF với hash text.

Ví dụ gọi hàm thật, bằng văn bản tự tạo:

~~~python
from phonghoa_extractor.drafts import build_regex_draft

draft = build_regex_draft(
    "Báo cáo mẫu: phát hiện example[.]org.",
    source="bao-cao-gia-lap.txt",
    language="vi",
    tlp="TLP:AMBER",
)
assert draft["status"] == "pending"
assert draft["model"] == "regex-C1"
~~~

*Đoạn mã 4.6 — Sinh bản nháp C1 ngoại tuyến, không gọi mô hình.*

### 4.4.2. Đối chiếu bằng chứng và chống chèn lệnh

Prompt injection là việc nội dung báo cáo chứa câu nhằm điều khiển mô hình thay vì cung cấp dữ liệu. injection.py quét theo đoạn các mẫu tiếng Việt/Anh, chú thích HTML và ký tự zero-width; wrap_as_data đóng khung báo cáo như dữ liệu không tin cậy. Không phát hiện mẫu không đồng nghĩa an toàn. Đây là lớp cảnh báo theo quy tắc, không phải chứng minh chống mọi cách chèn lệnh. Phép đo ở mục 4.11.4 cho thấy bộ quét trên nhánh chính bỏ sót chữ ẩn bằng CSS (chữ trắng, cỡ chữ 0). Bản vá bổ sung luật nhận dạng kiểu chữ ẩn này và cách ly IOC chỉ xuất hiện trong đoạn bị gắn cờ, chờ người duyệt bật lại. Ký tự vô hình đứng một mình vẫn bị gắn cờ nhưng không làm cách ly đoạn, vì trên corpus thật luật này chỉ gây báo động nhầm (mục 4.11.4).

grounding.py và evidence.py kiểm ứng viên phải chuẩn hóa được, loại khai báo phải khớp, quote phải có trong chính văn bản và chứa đúng IOC. Span là cặp chỉ số Unicode code point bắt đầu/kết thúc (kết thúc không bao gồm), không phải chỉ số byte. IOC không hợp lệ hoặc thiếu bằng chứng có keep=false, trạng thái giải thích; IOC thuộc allowlist cũng bị loại khỏi tập đủ điều kiện. Khử trùng lặp ưu tiên ứng viên có span. Bằng chứng trùng chuỗi chỉ xác nhận sự xuất hiện, không chứng minh vai trò của IOC hoặc hành vi tấn công thật.

Trích đoạn từ ground_iocs (lược phần xử lý lỗi):

~~~python
elif not item.evidence:
    item.keep, item.status, item.note = False, "bia", "thiếu evidence nguyên văn"
elif (span := find_evidence_span(source_text, item.evidence, ioc)) is None:
    item.keep, item.status, item.note = False, "bia", "evidence không khớp IOC trong văn bản gốc"
else:
    item.extra["span"] = span
~~~

*Đoạn mã 4.7 — Đối chiếu IOC với nguồn thay vì tin trực tiếp đầu ra mô hình.*

### 4.4.3. Adapter mô hình và bốn cấu hình thực nghiệm

LLM (Large Language Model — mô hình ngôn ngữ lớn) dự kiến giúp đọc ngữ cảnh và đề xuất kỹ thuật. Hiện llm_adapter.py/llm_fixture.py chỉ có ScriptedProvider phát lại phản hồi JSON đã định trước, destination=fake_offline, egress=false. Adapter kiểm TLP và metadata, schema phản hồi, giới hạn 1 MiB, 500 mục mỗi danh sách, 8 KiB mỗi field, metadata giới hạn; lỗi schema/provider phù hợp được thử lại một lần rồi fallback C1 nếu vẫn lỗi; refusal/incomplete không retry. Không có SDK/model thật trong lát cắt này.

| Cấu hình | Hiện thực ngoại tuyến | Phạm vi đánh giá |
|---|---|---|
| C1 | Regex từ core; nhận thêm mã ATT&CK viết sẵn trong văn bản | Baseline IOC; TTP chỉ khi bài ghi sẵn mã kỹ thuật, không tra catalog. |
| C2 | LLM giả lập, giữ raw prediction | Chấm ứng viên thô; không đủ điều kiện draft vận hành. |
| C3 | Hợp nhất ứng viên LLM giả lập và regex rồi grounding/allowlist | Chấm IOC keep=true; giữ audit ứng viên bị loại; không phải điểm model-only. |
| C4 | C3 + truy hồi ATT&CK trước generate; query lấy từ manifest (run.py) hoặc 512 ký tự đầu báo cáo (bộ đánh giá chương 4) | Kiểm hợp đồng context, provenance và audit TTP; chưa đo RAG ngữ nghĩa. |

*Bảng 4.6 — Các cấu hình X01 đã có mã đánh giá ngoại tuyến.*

Catalog ATT&CK (cơ sở tri thức các kỹ thuật tấn công) có loader kiểm STIX snapshot, pin phiên bản/hash, phân biệt revoked/deprecated. Hồ sơ ghi đã kiểm Enterprise v20.1 chính thức ngoại tuyến; không suy ra OpenCTI đã nạp catalog. attack_retrieval.py dùng lexical retrieval: chuẩn hóa và tách token, tính tỷ lệ token query giao với token ID/tên/mô tả/parent của kỹ thuật đang hoạt động. Mặc định top_k=5, ngân sách context 4.096 byte, đồng điểm xếp theo mã ATT&CK. Đây là mức khớp từ khóa, không phải độ tin cậy ngữ nghĩa.

~~~python
overlap = query_tokens.intersection(_tokens(search_view))
score = len(overlap) / len(query_tokens)
~~~

*Đoạn mã 4.8 — Điểm truy hồi từ khóa, trích attack_retrieval.py.*

RAG (Retrieval-Augmented Generation — bổ sung tri thức truy hồi trước sinh câu trả lời) ở C4 mới chứng minh đường truyền context riêng với provider giả lập. ttp_audit.py đối chiếu source hash, quote/span và mã trong catalog; kỹ thuật vẫn semantic_status=unverified, không đủ điều kiện draft vận hành. Không coi mã ATT&CK hợp lệ là bằng chứng kỹ thuật đã thực sự xảy ra. Không đưa TTP/malware/actor chưa kiểm vào pipeline approve IOC.

![Hình 4.5 — Pipeline X01 C1–C4](hinh/hinh-4-5-pipeline-c1-c4.png)

*Hình 4.5 — Pipeline X01 C1–C4. Nhánh LLM cục bộ vẽ nét đứt vì chưa chạy; kiểm thử dùng provider phát lại JSON giả lập.*

![Hình 4.6 — Bản nháp JSON tạo từ báo cáo giả lập](hinh/hinh-4-6-ban-nhap-json.png)

*Hình 4.6 — Bản nháp JSON tạo từ báo cáo giả lập: SHA-256 nguồn, bằng chứng và vị trí, mục được giữ, mục bị allowlist loại và cảnh báo chèn lệnh. Mục thiếu bằng chứng ở phần dưới do gọi riêng hàm kiểm; chạy ngày 23/12/2026.*

### 4.4.4. Evaluator và chuẩn bị bộ dữ liệu

Evaluator tại extractor/eval/run.py chạy trên synthetic-smoke gồm sáu văn bản tự tạo (Việt/Anh), label tương ứng và response fixture C2/C3; C4 thêm query manifest explicit-per-document và snapshot/pin. Hàm score_iocs mặc định chỉ chấm nhãn có vai trò attacker, canonicalize và khử trùng prediction. C2 giữ ứng viên sai làm FP; C3/C4 chỉ chấm ứng viên giữ lại và tách trường hợp fallback khỏi nhóm hoàn thành bằng provider.

Các chỉ số được hiện thực trong evaluate.py:

- Precision = TP/(TP + FP): tỷ lệ đúng trong kết quả máy trích.
- Recall = TP/(TP + FN): tỷ lệ tìm được trong các nhãn đúng.
- F1 = 2 × Precision × Recall/(Precision + Recall), trung bình điều hòa.
- Micro-average cộng TP, FP, FN của tất cả báo cáo rồi mới tính; mẫu số bằng 0 được xử lý theo contract, nhóm không có mẫu được báo not_available khi phù hợp.

TP là số dự đoán đúng; FP là dự đoán không có trong nhãn mục tiêu; FN là nhãn mục tiêu bị bỏ sót. Reporter đọc artifact JSON, kiểm cohort (tập thí nghiệm có cùng dữ liệu/cấu hình), tạo Markdown deterministic; hash dataset, fixture, source, cấu hình và phiên bản Git giúp tái lập. C2/C3 schema 1.0, tùy audit 1.1; C4 schema 1.2 ghi provenance context, không lưu raw query/context. Validator gold_pilot.py kiểm điều kiện sẵn sàng của pilot năm record, quyền raw, annotation, evidence và kỹ thuật active; hồ sơ hiện chỉ là mẫu tổng hợp, chưa có hai người gán nhãn thật hay hòa giải bất đồng.

Trên nền evaluator này, bộ máy đánh giá chương 4 (extractor/eval/chapter4.py) tạo bằng một lệnh đủ các bảng Markdown/CSV, biểu đồ cột F1 dạng SVG và nhật ký tái lập run_log.json [E11]. Nhật ký ghi commit và trạng thái cây mã, lệnh đã chạy, phiên bản Python, sha256 của bộ dữ liệu, toàn văn và sha256 của prompt, tên model và địa chỉ máy chủ (không ghi khóa), nhiệt độ 0 và seed cố định. Bộ máy bổ sung P/R/F1 theo từng loại IOC, trung bình micro và macro, tỉ lệ IOC bịa, thời gian và số token mỗi báo cáo; số token lấy từ trường usage do máy chủ trả về, không ước lượng. Khi chưa cấu hình LLM, C2–C4 được ghi "không khả dụng" thay vì sinh số. Bảng kết quả tự gắn nhãn GIẢ LẬP khi bộ dữ liệu là tổng hợp hoặc khi chạy bằng model giả lập.

Lần chạy kiểm bộ máy trên synthetic-smoke (6 văn bản tổng hợp) cho C1 IOC Precision 0,700, Recall 0,875, F1 micro 0,778 (TP 7, FP 3, FN 1), khớp với evaluator cũ; đây là số GIẢ LẬP, chỉ chứng minh bộ máy tính đúng, không phải kết quả đánh giá (artifact extractor/eval/results/2026-12-19-synthetic-smoke/summary.md). Các số chạy trên dữ liệu thật được trình bày tại mục 4.11.

![Hình 4.7 — Báo cáo evaluator của C1 trên synthetic-smoke, dữ liệu giả lập, không phải chất lượng trên báo cáo thật](hinh/hinh-4-7-evaluator.png)

*Hình 4.7 — Báo cáo evaluator của C1 trên synthetic-smoke, dữ liệu giả lập, không phải chất lượng trên báo cáo thật; chạy ngày 23/12/2026.*

## 4.5. Kho bản nháp và xuất STIX có kiểm soát (W05/X01)

### 4.5.1. Lưu trữ và tính toàn vẹn

store.py sử dụng SQLite để lưu payload bản nháp và metadata duyệt tách biệt. Payload schema 1.0 vẫn là pending, còn review_status biểu diễn quyết định nghiệp vụ. Kho đã tiến qua migration v1 (review/audit), v2 (selection/audit), v3 (ingest provenance). Migration được gọi tường minh; khi đọc lại kiểm schema/hash/kiểu/trạng thái/span, không tự hợp thức hóa bản ghi hỏng. Hàng pending phân trang theo ID giảm dần, summary không đưa toàn văn.

ingest_queue.py kiểm envelope TXT/PDF, ghi draft và provenance nguyên tử. Retry cùng envelope/creator không tạo thêm bản ghi, creator khác phát sinh conflict; giữ hash input, canonical text và metadata trang để truy vết. Đây là idempotency của importer cục bộ, chưa phải chứng minh khử trùng toàn kho OpenCTI.

### 4.5.2. Lựa chọn, duyệt, từ chối

Analyst (chuyên viên phân tích) xem nguồn, quote và các mục bị loại, sửa tập IOC đủ điều kiện rồi bấm Lưu lựa chọn. savedSelection là tập server đã lưu; editingSelection là tập đang sửa. Hai tập khác nhau thì không được vô tình approve theo nội dung chưa lưu. API v1 cung cấp bốn route list/detail/selection/decision; backend kiểm vai trò, expected_version, trạng thái pending và policy, không tin danh tính hoặc lựa chọn do frontend tự tuyên bố.

Khi approve, người tạo không được tự duyệt, draft phải biết creator và tập chọn không rỗng; loại mục chưa hỗ trợ không được approve. Reject cần lý do. store.py dùng BEGIN IMMEDIATE, cập nhật có điều kiện theo version rồi ghi draft_audit trong cùng transaction; lỗi thì rollback. Trích đoạn SQL từ quyết định:

~~~sql
UPDATE drafts
SET review_status = ?, review_version = review_version + 1,
    decided_by_subject = ?, decided_at = ?, decision_reason = ?
WHERE id = ? AND review_status = 'pending' AND review_version = ?
~~~

*Đoạn mã 4.9 — Kiểm soát đồng thời bằng optimistic version, không ghi đè quyết định cũ.*

Audit giữ actor, trạng thái/version trước và sau, thời điểm, lý do và final selection/hash. Với xung đột hoặc kết quả ghi chưa rõ, frontend tải lại bằng GET; không tự gửi lại mutation. approved chỉ có nghĩa duyệt cục bộ.

### 4.5.3. Xuất STIX từ final approve audit

Exporter tại extractor/phonghoa_extractor/stix_export.py đọc ApprovedExportSnapshot; không đọc tùy ý tập lựa chọn mới hoặc xuất draft pending/rejected. Config exporter có TLP phải bằng snapshot; profile v1 từ chối AMBER+STRICT. Chỉ chọn IOC hợp lệ trong final selection, tạo SCO, Identity của tổ chức xuất (không phải danh tính reviewer), marking và Report. Report chứa digest provenance gồm source/payload hash, draft ID, audit ID, version, selected indices/hash, thời điểm duyệt và config hash. Không tạo Indicator, Observed Data hoặc relationship khẳng định quan sát chưa được chứng minh.

Bundle deterministic, xuất tệp mới bằng cơ chế no-clobber từ temp/hardlink; chạy lại cùng byte không ghi đè, khác byte bị từ chối. Database chỉ đọc, không gọi mạng. README STIX-EXPORT ghi validator 3.3.2 đạt MUST/schema/ref và strict except 103; đây là mức kiểm format/profile cục bộ, không phải bằng chứng quyền chia sẻ hoặc import OpenCTI.

![Hình 4.8 — Màn /duyet với hàng đợi bản nháp, văn bản nguồn, mục trích xuất khớp nguồn và các thao tác Lưu lựa chọn, Duyệt, Từ chối](hinh/duyet-ban-nhap.png)

*Hình 4.8 — Màn duyệt bản nháp với analyst giả lập và bốn bản nháp tổng hợp (kịch bản analyst-self của harness cục bộ); bản nháp này không có mục bị loại.*
![Hình 4.9 — Đối chiếu bản ghi draft, audit và bundle STIX sau khi duyệt cục bộ](hinh/hinh-4-9-audit-va-bundle.png)

*Hình 4.9 — Đối chiếu bản ghi draft, audit và bundle STIX sau khi duyệt cục bộ: lựa chọn cuối, SHA-256 và số object. Dữ liệu giả lập, chưa nhập OpenCTI; chạy ngày 23/12/2026.*

[CHỜ NHÓM: kiểm quyền tài khoản thật, nhập bundle đã duyệt qua ImportFileStix ở chế độ draft mặc định của OpenCTI 7.261124.0, kiểm work ID, object refs, TLP và nhập lặp.]

## 4.6. Thành phần 4 — Portal SME và API

### 4.6.1. Giao diện và hợp đồng HTTP

Portal Next.js sử dụng App Router, React component và TypeScript. DataSource/HTTP adapter trong portal/web/data tách view khỏi nguồn dữ liệu. Route mẫu /mau không gọi API ghi; route nghiệp vụ dùng same-origin (cùng nguồn web) với parser hợp đồng chặt và không âm thầm fallback sang fixture khi lỗi. Có tài nguyên ngôn ngữ vi/en. Trang gốc chuyển hướng về /duyet. Màn tổng quan W01 (/tong-quan) tập trung vào CVE và việc cần chú ý; xu hướng IOC theo thời gian, mã độc, nhóm tấn công và heatmap ATT&CK như thiết kế ở Chương 3 nằm ở màn bảng điều khiển F06 (/bang-dieu-khien, mục 4.6.6).

| Trang | Chức năng đã có | Trạng thái |
|---|---|---|
| /tong-quan, /tong-quan/mau | Bốn KPI, ứng viên cần chú ý, CVE ưu tiên, IOC khớp tài sản, tình trạng nguồn | Chỉ đọc GET /api/cves. |
| /bang-dieu-khien, /bang-dieu-khien/mau | KPI IOC, dòng thời gian 30 ngày, IOC theo loại và nguồn, heatmap ATT&CK, mã độc, nhóm tấn công, CVE ưu tiên | Đọc GET /api/dashboard; mẫu dùng dữ liệu giả lập. |
| /tra-cuu, /tra-cuu/mau | Tra một IOC, nguồn, điểm, TLP, tài sản liên quan; khối Làm giàu theo yêu cầu; mẫu tách riêng | API và browser cục bộ với fixture. |
| /tai-san, /tai-san/mau | CRUD domain/CIDR và công nghệ vendor/product/version | Cục bộ; phiên bản, audit và xung đột; có xuất CSV gộp ba nhóm (UTF-8 BOM, chống chèn công thức); keyword còn thiếu. |
| /lo-hong, /lo-hong/mau | CVE liên quan công nghệ, xếp ưu tiên, filter KEV, phân trang, chi tiết/tóm tắt, panel trạng thái | Fixture tổng hợp hoặc ảnh chụp KEV/NVD thật; bộ lọc trạng thái và bộ đếm qua GET /api/cves/status-view. |
| /duyet, /duyet/mau | Hàng pending, evidence, chỉnh tập lựa chọn, lưu và quyết định | Tích hợp API v1 cục bộ; mẫu không xác thực/không ghi dữ liệu vận hành. |
| /xuat-du-lieu | Ngưỡng điểm, tải blocklist TXT/CSV, luật Suricata/Sigma; hướng dẫn kết nối TAXII 2.1 | Gọi API xuất của F07 (mục 4.6.7). |

*Bảng 4.7 — Bảy màn nghiệp vụ đã có mã; dữ liệu nghiệp vụ giả lập, trừ ảnh chụp CVE thật ở /lo-hong.*

### 4.6.2. Xác thực và phân quyền phía backend

portal_api/auth.py dùng AccessJwtVerifier xác minh JWT RS256 với nguồn JWKS cấu hình phía server, issuer/audience chính xác, exp/iss/aud/sub bắt buộc và kiểm kiểu thời gian. Principal nhận role từ roles_by_subject, không từ client tự khai. API kiểm quyền theo route; duyệt yêu cầu analyst/admin; các route nghiệp vụ IT/analyst/admin theo contract; leader có góc nhìn CVE rút gọn. Khi ghi, kiểm Origin và Content-Type, schema, bounds và version; trả lỗi làm sạch và no-store cho dữ liệu nghiệp vụ theo middleware.

~~~python
roles = self._settings.roles_by_subject.get(subject, frozenset())
return Principal(subject=subject, roles=roles)
~~~

*Đoạn mã 4.10 — Ánh xạ quyền sau xác thực từ cấu hình server, trích auth.py.*

Settings production yêu cầu issuer HTTPS, JWKS cùng origin, audience, portal origin, map role và đường dẫn DB phù hợp. Harness dùng JWT RSA và vai trò tổng hợp, không có dev user mặc định. Kết quả thử không chứng minh Cloudflare Access, JWKS, HTTPS hay danh tính production đã được cấu hình thật.

### 4.6.3. W02 — Điều tra IOC (tra cứu)

Frontend gọi GET /api/ioc?value=... cùng origin. LookupService chuẩn hóa, đối chiếu snapshot tài sản và allowlist; khi chưa thuộc ngoại lệ mới gọi IocLookupPort. API giới hạn chuỗi đầu vào, loại IP không công khai, lọc TLP cả record và facts con, loại nguồn trùng, tính điểm chỉ từ facts nhìn thấy; lỗi adapter thành unavailable. Không tìm thấy (not_found) nghĩa là không có thông tin trong phạm vi hiện có, không phải chứng nhận an toàn. Fixture port là dữ liệu tổng hợp, không phải adapter OpenCTI. Ngoài fixture, W02 có adapter đọc cùng ảnh chụp F07 với bảng điều khiển và trang xuất (SnapshotLookupPort): ảnh chụp thiếu, hỏng, quá cũ hoặc dòng của IOC được hỏi bị hỏng thì tra cứu trả lỗi nguồn không khả dụng (HTTP 503) chứ không trả "không tìm thấy" (fail-closed). Lệnh make demo-portal dựng API và gateway chỉ nghe 127.0.0.1 trên ảnh chụp này, ký một JWT tạm cho vai demo; từ chối khởi động nếu ảnh chụp thiếu hoặc quá cũ. Cùng lệnh đó nạp ảnh chụp CVE của mục 4.9.2 và tạo kho bản nháp, tài sản, công nghệ và trạng thái CVE trong một SQLite tạm, xóa khi dừng, nên mọi trang của portal đều mở được. Đây vẫn là ảnh chụp do job đồng bộ ghi, chưa phải truy vấn trực tiếp vào kho OpenCTI.

Dưới kết quả tra cứu có khối Làm giàu, gọi GET /api/ioc/enrichment, tức hàm lookup_enriched của F03 (mục 4.2.3). Khối chỉ gọi khi người dùng bấm "Làm giàu ngay", vì mỗi lần gọi tốn hạn mức API của nhà cung cấp. Vai IT, analyst và admin dùng được; vai lãnh đạo bị từ chối (HTTP 403). Máy chủ chưa cấu hình tệp cache làm giàu, thiếu khóa API hoặc chưa bật cờ gọi mạng thật thì khối hiện "chưa bật" thay vì báo lỗi. Khi provider bị chặn vì TLP, thông báo không nêu mức TLP cụ thể để không lộ thêm thông tin cho vai bị giới hạn. Khối hiển thị điểm gốc và điểm sau khi tính thêm xác nhận từ làm giàu, kèm tên provider đã xác nhận (Hình 4.10).

![Hình 4.10 — Trang /tra-cuu/mau tra một URL dạng defang, kết quả có điểm và nguồn, khối Làm giàu sau khi bấm "Làm giàu ngay"; dữ liệu giả lập](hinh/tra-cuu-lam-giau-mau.png)

*Hình 4.10 — Tra cứu IOC và khối Làm giàu trên trang mẫu /tra-cuu/mau; dữ liệu giả lập, không gọi mạng.*

![Hình 4.10a — /tra-cuu trên ảnh chụp F07 thật của lab: IP của IPsum, 30/100 điểm, nhãn nguồn "Ảnh chụp F07 đồng bộ từ OpenCTI"](hinh/tra-cuu-that-tim-thay.png)

*Hình 4.10a — Tra cứu một IP có trong ảnh chụp F07 thật (lab, 23/12/2026); một nguồn Admiralty C mới thấy trong ngày nên chỉ đạt 30 điểm.*

![Hình 4.10b — /tra-cuu trả not_found cho một IP cũ của CERT-FR đã bị OpenCTI thu hồi](hinh/tra-cuu-that-khong-thay.png)

*Hình 4.10b — not_found trên ảnh chụp thật: IP này có trong OpenCTI nhưng đã bị thu hồi nên không vào ảnh chụp (mục 4.11.7); "không tìm thấy" không có nghĩa là an toàn.*

![Hình 4.10c — /tra-cuu với 8.8.8.8: trạng thái allowlisted, điểm 0](hinh/tra-cuu-that-allowlist.png)

*Hình 4.10c — IOC thuộc allowlist (hạ tầng hợp pháp) có điểm 0, trên cùng ảnh chụp thật.*

![Hình 4.10d — /tra-cuu khi nguồn dữ liệu lỗi: thông báo tạm thời không thể tra cứu](hinh/tra-cuu-loi-nguon.png)

*Hình 4.10d — Lỗi nguồn (HTTP 503) hiện "Tạm thời không thể tra cứu" chứ không hiện "không tìm thấy"; chụp từ kịch bản w02-lookup-503 của harness cục bộ, dữ liệu tổng hợp.*

### 4.6.4. W04 — Quản lý tài sản

Tài sản là những domain, dải IP và sản phẩm phần mềm doanh nghiệp khai báo để đối chiếu cảnh báo. assets.py chuẩn hóa domain/CIDR, kiểm trùng; AssetSnapshot.match và allows phục vụ W02. technologies.py có TechnologyStore cho vendor/product/software_version. CRUD tạo/sửa/xóa mềm dùng expected_version, audit trong transaction; đối chiếu canonical và kiểm dữ liệu lưu khi đọc. Tài sản công nghệ có thể đối chiếu CVE mà không cần cài agent quét máy.

API /api/assets và /api/assets/technologies hỗ trợ GET/POST collection, PUT/DELETE item theo ID. UI xác nhận trước xóa, khóa gửi lặp; nếu mutation đã thành công mà GET làm mới thất bại hoặc kết quả ghi chưa rõ thì chỉ đọc lại để đối soát. Dữ liệu mẫu lưu trong memory; route nghiệp vụ sử dụng cùng SQLite trong harness.

![Hình 4.11a — /tai-san tab Dải IP sau khi thêm một dải giả lập qua giao diện, cột Phiên bản v1](hinh/tai-san-dai-ip.png)

*Hình 4.11a — Thêm dải IP giả lập 198.51.100.0/24 (TEST-NET-2) trên demo portal; bản ghi mang phiên bản v1.*

![Hình 4.11b — /tai-san tab Công nghệ sau khi thêm Fortinet FortiOS 7.4.2 giả lập](hinh/tai-san-cong-nghe.png)

*Hình 4.11b — Tab Công nghệ với một bản ghi giả lập; chụp từ kịch bản w04-technology-it của harness cục bộ.*

### 4.6.5. W03 — Đối chiếu lỗ hổng và trạng thái

CVE là mã định danh lỗ hổng công khai. KEV là danh mục lỗ hổng đã được biết là bị khai thác; EPSS là ước tính xác suất bị khai thác trong thời hạn của mô hình; CVSS biểu diễn mức độ nghiêm trọng kỹ thuật. Portal dùng các chỉ số làm căn cứ ưu tiên kiểm tra, không suy rằng máy của doanh nghiệp bị khai thác.

cves.py dùng FixtureCveReadPort, snapshot Technology và đối chiếu chính xác vendor/product sau casefold. Trường version_assessment=not_performed nói rõ chưa đánh giá phiên bản bị ảnh hưởng. Xếp hạng KEV trước, EPSS giảm dần, CVSS giảm dần, ngày công bố mới trước, cuối cùng mã CVE; giá trị thiếu xếp sau giá trị có dữ liệu. Hệ thống chưa thu thập EPSS: chỉ fixture có giá trị này, còn ảnh chụp KEV/NVD thật để trống nên thứ tự thực tế dựa vào KEV, CVSS và ngày công bố. Cursor gắn snapshot/context, nếu nguồn thay đổi trả xung đột thay vì phân trang sai. Ngoài cổng fixture, provider imported đọc ảnh chụp JSON do CLI portal_api.feeds.import_cves tạo từ CISA KEV và NVD API 2.0 (mục 4.9.2); mặc định vẫn là dữ liệu tổng hợp, chế độ imported bật bằng biến môi trường.

cves_status.py lưu trạng thái/note/history theo quan hệ CVE–technology, có version, context dataset và audit; GET chỉ đọc, PUT dùng BEGIN IMMEDIATE. W03-S1 có panel cục bộ với phục hồi GET-only. W03-S2 cves_status_view.py bổ sung GET /api/cves/status-view opt-in, lọc trạng thái trước phân trang, tổng hợp actionable/quá hạn theo ngày UTC, đọc technology/status trong cùng transaction SQLite và projection riêng cho leader. Trang /lo-hong gọi route này qua cùng origin (portal/web/components/cve-http-client.tsx và data/cves-http.ts) với bộ lọc trạng thái, bộ đếm và cursor; lãnh đạo chỉ thấy số tổng hợp [E5]. Phần giao diện S2 được kiểm bằng Vitest trên dữ liệu giả lập; chưa có lần chạy browser harness riêng cho S2.

![Hình 4.12 — /lo-hong với KEV, EPSS, CVSS, chi tiết CVE và cảnh báo chưa đánh giá phiên bản](hinh/lo-hong-chi-tiet.png)

*Hình 4.12 — Danh sách CVE xếp theo ưu tiên và chi tiết một CVE; fixture tổng hợp (kịch bản w03-status-it).*

![Hình 4.13 — Panel trạng thái CVE–công nghệ sau hai lần ghi, kèm lịch sử thay đổi](hinh/lo-hong-trang-thai.png)

*Hình 4.13 — Trạng thái do người dùng ghi nhận (v1 Đang mở, v2 Đang xử lý) và lịch sử cục bộ; trạng thái không phải bằng chứng đã vá. Dữ liệu tổng hợp.*

### 4.6.6. F06 — Bảng điều khiển

Bảng điều khiển (/bang-dieu-khien) là trang tóm tắt cho analyst, nhân viên IT và lãnh đạo. API GET /api/dashboard trong portal_api/dashboard.py đọc ảnh chụp IOC dùng chung với F07 (mục 4.6.7) và read model CVE của W03. Mỗi IOC được đưa qua đúng LookupService của W02 với vai trò của người đang đăng nhập, nên dashboard áp cùng quy tắc TLP, allowlist và tài sản như trang tra cứu: vai IT và lãnh đạo không thấy, và cũng không đếm được, IOC TLP:AMBER hay TLP:RED. Kết quả gồm tổng số IOC được xem, số IOC mức cao (điểm F04 từ 70), số IOC mới trong 24 giờ, số IOC theo loại và theo nguồn, dòng thời gian 30 ngày theo giờ Việt Nam, năm mã độc và năm nhóm tấn công nổi bật, số IOC theo kỹ thuật ATT&CK xếp theo chiến thuật, và năm CVE ưu tiên. Khối nào hỏng nguồn thì chỉ khối đó trả null. Kết quả được nhớ tạm theo mức TLP và tự tính lại khi ảnh chụp thay đổi. Bốn vai IT, analyst, admin và lãnh đạo được xem; vai máy dùng để kéo dữ liệu xuất không được vào.

Giao diện phân biệt các trạng thái đang tải, lỗi kèm nút làm mới, khối thiếu nguồn và ảnh chụp rỗng; khối thiếu nguồn ghi rõ "trống không có nghĩa là an toàn". Biểu đồ vẽ bằng SVG và CSS, không thêm thư viện; mỗi biểu đồ có aria-label và bảng ẩn cho trình đọc màn hình. Trang có bản tiếng Việt và tiếng Anh (Hình 4.14).

![Hình 4.14 — Trang /bang-dieu-khien/mau với bốn KPI, IOC mới theo ngày, IOC theo loại, heatmap ATT&CK, mã độc, nhóm tấn công, IOC theo nguồn, lỗ hổng ưu tiên và tình trạng nguồn; dữ liệu giả lập](hinh/bang-dieu-khien-mau.png)

*Hình 4.14 — Bảng điều khiển F06 trên trang mẫu; dữ liệu giả lập, không phải tình hình thật.*

Dữ liệu cho ba khối mã độc, nhóm tấn công và heatmap đến từ quan hệ trong OpenCTI, đi qua hai bước [E5], [E9]. Ở bước thu thập, bộ lập lịch sinh quan hệ từ chính dữ liệu nguồn, không tự suy đoán. Với Feodo Tracker, trường malware của mỗi IP sinh một đối tượng Malware và quan hệ indicates; các tên khác nhau của cùng một họ mã độc được gộp theo một bảng nhỏ trong mã (chẳng hạn Heodo và Geodo thành Emotet), tên không có trong bảng giữ như feed ghi. Với CERT-FR, các nhãn galaxy MISP ở cấp sự kiện sinh Malware, Intrusion-Set (nhóm tấn công) hoặc Attack-Pattern (kỹ thuật ATT&CK, bắt buộc có mã T), và mọi IOC của sự kiện đó trỏ tới chúng bằng quan hệ indicates. ID của các đối tượng này tính tất định theo cách của pycti như Indicator (mục 4.3.4), nên chạy lại cho bundle giống hệt. Quan hệ mang mức TLP của Indicator, tức mức chặt nhất trong các nguồn của IOC. Ở bước đồng bộ, job đọc từ OpenCTI các quan hệ indicates của mỗi Indicator, cùng các Attack-Pattern mà Malware hoặc Intrusion-Set đó uses, rồi ghi vào ảnh chụp trường related; TLP của mỗi dòng là mức chặt nhất trên cả chuỗi quan hệ, thiếu nhãn thì coi là TLP:RED. Một ca kiểm đầu-cuối chạy từ fixture giả lập của Feodo Tracker và CERT-FR, qua bundle, một OpenCTI giả lập trả lời GraphQL và job đồng bộ, tới API dashboard, và xác nhận vai IT thấy đủ ba khối.

Giới hạn hiện tại: mỗi kỹ thuật ATT&CK chỉ được xếp vào một chiến thuật chính theo bảng cố định trong mã, chưa đọc từ dữ liệu MITRE; heatmap hiển thị mã kỹ thuật kèm tên tiếng Anh của MITRE ATT&CK (bảng tĩnh chỉ gồm mã và tên trong portal/web/lib/attack-techniques.json, xuất từ OpenCTI lab, giữ thông báo bản quyền của MITRE; mã không có trong bảng chỉ hiện mã), chưa có tên tiếng Việt. Dashboard chỉ đếm quan hệ của IOC có lần thấy cuối trong 30 ngày gần nhất (WINDOW_DAYS trong portal_api/dashboard.py), trong khi dữ liệu Feodo Tracker và CERT-FR đã nhập trên lab đều cũ hơn khoảng này (mục 4.3.4), nên ba khối có thể vẫn trống trên lab. CERT-FR chỉ sinh quan hệ khi sự kiện có nhãn galaxy ở cấp sự kiện; galaxy gắn ở cấp thuộc tính chưa được đọc. IPsum không có thông tin mã độc nên không sinh quan hệ, còn Feodo Tracker không ghi kỹ thuật nên không góp vào heatmap. Ngày 20/12/2026 chuỗi này đã chạy trên lab: OpenCTI có 1.106 quan hệ indicates (91 tới Malware, 967 tới Intrusion-Set, 48 tới Attack-Pattern), tăng từ 0; bundle gửi 1.348 quan hệ, phần chênh 242 là do OpenCTI gộp hai Intrusion-Set IRIDIUM và ELECTRUM vào TeleBots theo alias của MITRE. Tuy vậy ảnh chụp F07 có 0 dòng mang related, vì mọi Indicator có quan hệ (của CERT-FR và Feodo Tracker) đều đã bị thu hồi (mục 4.11.7). Ba khối mã độc, nhóm tấn công và heatmap trong lần chạy đó vì vậy trống.

Ngày 23/12/2026, sau khi có thêm ThreatFox, hai khối mã độc và heatmap đã có dữ liệu thật (Hình 4.14a, 4.14b). Ảnh chụp có 7.701 IOC, trong đó 877 IOC có quan hệ còn hiệu lực. Dashboard đếm 7.183 IOC sau khi bỏ IOC thuộc allowlist, trong đó 3.136 IOC thấy lần đầu trong 24 giờ; biểu đồ theo ngày tách được ba ngày có dữ liệu (19/12: 3.772 IOC, 22/12: 1.642, 23/12: 1.769) thay vì dồn vào một ngày. IPsum không công bố ngày thấy của từng IP, nên với nguồn này “thấy lần đầu” là ngày hệ thống nhận IP lần đầu. Năm mã độc nhiều IOC nhất là IClickFix 211, ZStealer 210, ClearFake 66, ValleyRAT 56 và Vidar 52; heatmap có 139 kỹ thuật, suy ra từ quan hệ uses của MITRE ATT&CK với các mã độc trùng tên. Đây là kỹ thuật mã độc đó từng dùng, không phải kỹ thuật quan sát được trên từng IOC. 348 trong 877 IOC có quan hệ mang cờ trang hợp pháp bị chiếm quyền, nên thứ hạng mã độc phản ánh một phần số trang bị chiếm chứ không chỉ số máy chủ của kẻ tấn công. Khối nhóm tấn công vẫn trống vì ThreatFox không ghi nhóm, còn quan hệ tới nhóm của CERT-FR thuộc IOC đã bị thu hồi. Khối CVE bằng 0 vì phiên demo chưa khai báo công nghệ.

![Hình 4.14a — Bảng điều khiển trên ảnh chụp lab ngày 23/12/2026: 7.183 IOC, IOC mới theo ngày, IOC theo loại và heatmap ATT&CK thu gọn với mã và tên kỹ thuật](hinh/bang-dieu-khien-that.png)

*Hình 4.14a — Bảng điều khiển trên dữ liệu thật của lab, sau khi mỗi IOC có mốc thời gian riêng (mục 4.11.7). Heatmap mặc định hiện năm kỹ thuật nhiều IOC nhất mỗi chiến thuật, đang ẩn 87 trên 139; nút "Hiện tất cả" mở phần còn lại.*

![Hình 4.14b — Phần dưới của bảng điều khiển: mã độc nổi bật, nhóm tấn công trống, IOC theo nguồn](hinh/bang-dieu-khien-that-ma-doc.png)

*Hình 4.14b — Mã độc nổi bật và IOC theo nguồn, cùng lần chạy với Hình 4.14a.*

Dashboard phân tích bên trong OpenCTI theo đặc tả F06 chưa được cấu hình.

### 4.6.7. F07 — Xuất dữ liệu cho thiết bị phòng thủ

F07 cho phép firewall, IDS và SIEM lấy IOC đã chấm điểm theo ba đường: blocklist TXT/CSV, luật Suricata/Sigma và TAXII 2.1 chỉ đọc. Mã nằm ở portal_api/export.py (bộ lọc và dựng định dạng) và portal_api/export_api.py (route). Mọi định dạng dùng chung một bộ lọc (select_iocs) với ba điều kiện [E9], sau khi đã bỏ các dòng mang cờ no_export:

1. TLP: chỉ TLP:CLEAR và TLP:GREEN. Mỗi IOC đi qua LookupService của W02 với vai IT, nên bản ghi AMBER/RED bị loại và nguồn AMBER/RED không được cộng vào điểm. Không có tham số nào nới được phạm vi TLP.
2. Allowlist: luôn áp allowlist mặc định và tài sản W04 của chính doanh nghiệp; IOC trùng tài sản không bao giờ được xuất. Kho tài sản lỗi thì trả HTTP 503 thay vì xuất danh sách thiếu kiểm.
3. Điểm: tính bằng cùng công thức F04 của trang tra cứu; ngưỡng mặc định 60, người gọi có thể đổi trong khoảng 20–100; cấu hình máy chủ ngoài khoảng này làm ứng dụng từ chối khởi động. Suy giảm được tính theo thời điểm tạo ảnh chụp.

Cờ no_export dành cho trang hợp pháp bị chiếm quyền. ThreatFox đánh dấu các trang này; chặn cả tên miền sẽ chặn luôn doanh nghiệp là nạn nhân. Connector vẫn thu thập và gắn nhãn compromised trong OpenCTI; job đồng bộ ghi cờ cho IOC đó, cùng URL, tên miền con và tên miền cha của nó. Mọi định dạng xuất đều bỏ các dòng này, còn trang tra cứu và bảng điều khiển vẫn thấy. Cách này giữ được khả năng kiểm tra máy trong công ty có từng truy cập trang bị chiếm hay không, điều sẽ mất nếu bỏ IOC ngay khi đọc feed.

| Đường xuất | Route | Nội dung |
|---|---|---|
| Blocklist TXT | /api/export/blocklist.txt?type=ipv4\|domain\|url\|hash | Mỗi dòng một giá trị, sắp theo giá trị; header X-Generated-At cho biết thời điểm ảnh chụp |
| Blocklist CSV | /api/export/blocklist.csv | Cột type, value, score, tlp, first_seen, last_seen, sources; ô bắt đầu bằng = + − @ được thêm dấu nháy để chống chèn công thức |
| Luật Suricata | /api/export/suricata.rules | IPv4, domain (khớp cả tên miền con) và URL HTTP; sid trong dải riêng 1.600.000–1.699.999; msg ghi loại, giá trị, điểm và nguồn |
| Luật Sigma | /api/export/sigma.yml | Tối đa ba luật cho truy vấn DNS, proxy và hash tiến trình; id UUIDv5 cố định |
| TAXII 2.1 | /taxii2/ → api root → collections → objects | Một collection chỉ đọc; Indicator STIX 2.1 có ID UUIDv5 ổn định; hỗ trợ added_after, limit (tối đa 1.000), next, match[type] |

*Bảng 4.8 — Các đường xuất của F07 [E9].*

Mọi route bắt buộc JWT Cloudflare Access với vai IT, analyst hoặc admin, và mỗi lần xuất ghi một bản ghi vào nhật ký chuỗi băm F22 kèm loại, ngưỡng và số IOC. Nếu không ghi được nhật ký thì không trả dữ liệu (fail-closed), theo quyết định của nhóm. Nhóm chọn tự viết TAXII trong portal thay vì dùng TAXII sẵn có của OpenCTI, vì TAXII của OpenCTI không áp được allowlist và tài sản của doanh nghiệp. Trang /xuat-du-lieu cho người dùng chọn ngưỡng điểm, tải bốn loại tệp và xem thông số kết nối TAXII cùng hướng dẫn cấu hình SIEM, firewall (Hình 4.15).

~~~text
alert dns $HOME_NET any -> any any (msg:"PHONGHOA F07 domain evil.example score=73 src=Synthetic Alpha,Synthetic Beta,Synthetic Gamma"; dns.query; dotprefix; content:".evil.example"; nocase; endswith; sid:1600000; rev:1;)
alert ip $HOME_NET any <> 45.137.21.9 any (msg:"PHONGHOA F07 ipv4 45.137.21.9 score=64 src=Synthetic Alpha,Synthetic Beta"; sid:1600003; rev:1;)
~~~

*Đoạn mã 4.11 — Hai luật Suricata do F07 sinh từ fixture giả lập (portal_api/tests/fixtures/f07-export-snapshot.json).*

![Hình 4.15 — Trang /xuat-du-lieu với ô ngưỡng điểm, các nút tải TXT/CSV/Suricata/Sigma, bảng thông số TAXII 2.1 và hướng dẫn cho firewall; chạy cục bộ](hinh/xuat-du-lieu.png)

*Hình 4.15 — Trang xuất dữ liệu F07, chạy trên máy phát triển với dữ liệu giả lập.*

Đo trên máy phát triển với 100.000 IOC giả lập, lần lọc đầu mất khoảng 10 giây; các lần sau dùng bộ nhớ đệm nên blocklist TXT trả trong khoảng 0,03 giây và mỗi trang TAXII 1.000 object khoảng 1 giây [E9]. Đây là phép đo một lần, chưa phải phép đo hiệu năng có lặp lại. Các giới hạn còn lại: TAXII chưa có manifest, versions và lấy object theo ID; IOC bị hạ điểm dưới ngưỡng không có bản thu hồi trên TAXII nên client cần kéo lại toàn bộ định kỳ; luật Suricata và Sigma mới được kiểm bằng bộ phân tích cú pháp tối thiểu trong test, chưa chạy suricata -T hay sigma check trên máy Ubuntu [CHỜ NHÓM]. TAXII lọc added_after theo thời điểm hệ thống nhận IOC hoặc nhận lần thấy mới (added_at trong ảnh chụp), không theo lần thấy cuối; nhờ vậy IOC được nạp muộn vẫn tới máy khách. Trên lab ngày 23/12/2026, ảnh chụp có 7.701 IOC, blocklist và TAXII ở ngưỡng 20 cùng trả 6.750 IOC (mục 4.11.7) [E6]. Firewall và SIEM gọi blocklist, TAXII bằng service token mang vai export riêng, không gọi được các route của người dùng; điều này mới được kiểm bằng test, chưa thử với service token Cloudflare thật [CHỜ NHÓM].

Tra cứu IOC theo lô chưa có mã; các phần còn thiếu khác được tổng hợp tại mục 4.12.

## 4.7. Thành phần 3 — Trợ lý qua MCP và Telegram

### 4.7.1. Máy chủ MCP chỉ đọc

mcp-server/phonghoa_mcp hiện thực máy chủ MCP (Model Context Protocol — giao thức kết nối trợ lý AI với công cụ) bằng SDK Python chính thức mcp (FastMCP), giao tiếp qua stdio. Máy chủ công bố tám công cụ chỉ đọc (Bảng 4.9). Mặc định nguồn dữ liệu là fixture giả lập đóng gói cùng mã; chế độ opencti đọc OpenCTI bằng pycti với token dịch vụ chỉ đọc và có thể đọc thêm portal API, nhưng chưa được nghiệm thu trên máy chủ thật. Máy chủ không tải URL, không gửi IOC ra Internet, không dùng LLM và không có công cụ ghi, xóa, chặn, duyệt hay tạo đề xuất.

| Công cụ | Chức năng |
|---|---|
| lookup_ioc | Điểm, lý do và nguồn của một IOC; giá trị hiển thị ở dạng defang. |
| related_cves | CVE liên quan theo tên công nghệ hoặc tài sản; không khẳng định phiên bản bị ảnh hưởng. |
| kev_affecting | CVE thuộc KEV liên quan công nghệ đã khai báo. |
| pending_drafts | Tóm tắt các bản nháp đang chờ duyệt. |
| search_reports | Tìm báo cáo; nội dung ngoài được bọc trong thẻ dữ liệu. |
| overview | Số mục chờ duyệt và CVE KEV nhìn thấy, có cờ báo kết quả bị giới hạn. |
| weekly_brief | Tổng hợp sự kiện, bản nháp và KEV trong 7 ngày. |
| events_since | Sự kiện sau một mốc thời gian ISO 8601. |

*Bảng 4.9 — Tám công cụ của máy chủ MCP.*

Mỗi phản hồi là JSON đặt trong thẻ dữ liệu, có trường data_mode phân biệt fixture/opencti và trạng thái invalid_input hoặc unavailable khi đầu vào sai hay nguồn lỗi, thay vì trả dữ liệu giả. Máy chủ chỉ trả bản ghi TLP:CLEAR/GREEN, loại bản ghi thiếu nhãn hoặc mang nhãn hạn chế. Lớp bao dữ liệu giúp tách nội dung báo cáo khỏi chỉ thị nhưng không bảo đảm LLM miễn nhiễm prompt injection. Chế độ opencti chưa có luồng sự kiện, nên events_since và weekly_brief báo unavailable trong chế độ này.

### 4.7.2. Bot Telegram và đề xuất cục bộ

mcp-server/hermes_bot là bot Telegram viết bằng python-telegram-bot, gọi máy chủ MCP qua stdio trong một tiến trình riêng. Bot là chương trình Python độc lập, chưa phải tích hợp với Hermes Agent [24], chưa dùng LLM, chưa có lịch gửi bản tin buổi sáng và chỉ đọc dữ liệu fixture. Mỗi lệnh gọi một công cụ cố định với thời gian chờ 25 giây; bot không diễn giải ngôn ngữ tự nhiên.

| Lệnh | Kết quả |
|---|---|
| /ioc &lt;IOC&gt; | Tra một IOC qua lookup_ioc. |
| /cve [công nghệ] | CVE liên quan một công nghệ; khi bỏ trống tham số, trả CVE thuộc KEV. |
| /nhap | Đọc danh sách bản nháp chờ duyệt. |
| /tomtat, /tomtat tuan | Tổng quan hoặc tóm tắt tuần. |
| /dexuat chan &lt;IOC&gt; [lý do]; /dexuat nhap &lt;URL&gt; | Tạo đề xuất cục bộ chờ duyệt; không chặn, không tải URL, không tạo bản nháp W05. |

*Bảng 4.10 — Lệnh của bot Telegram.*

Bot chỉ chạy khi có danh sách chat ID và user ID được phép; quyền duyệt đề xuất thuộc một danh sách reviewer riêng. Nút Duyệt/Từ chối cập nhật SQLite có điều kiện theo ID đề xuất, chat gốc và trạng thái pending để chống nhấn lặp; trạng thái approved chỉ ghi nhận quyết định, không có tác vụ nền thực thi đề xuất. Bot hiển thị văn bản thuần, tắt xem trước liên kết, defang IOC và không gửi dữ liệu tới LLM. Allowlist kiểm người gửi nhưng không ngăn thành viên khác trong nhóm chat nhìn thấy nội dung, vì vậy chỉ nên dùng nhóm kín đã kiểm thành viên và phạm vi TLP.

Test của mcp-server dùng fixture và mock, có kiểm bắt tay MCP qua stdio thật trong tiến trình con và tạo đối tượng Update từ payload Telegram tổng hợp; không gọi mạng Telegram, LLM hay OpenCTI. Chưa kiểm polling thật, thành viên nhóm thật hay luồng tới W05.

[HÌNH: Hình 4.16 — Bot Telegram trả lời /ioc và /dexuat chan với dữ liệu fixture, có nút Duyệt/Từ chối; chụp từ bot thử nghiệm của nhóm, che chat ID và token.]

[CHỜ NHÓM: chạy máy chủ MCP ở chế độ opencti với OpenCTI trên lab và token chỉ đọc, chạy bot với Telegram thật trong nhóm kín; ghi log và kết quả.]

## 4.8. Các lát cắt mở rộng F19–F22

Các lát cắt dưới đây hiện thực phần MVP của đặc tả F19–F22 (mục 3.13), viết mới hoàn toàn và không dùng mã Enterprise của OpenCTI theo ADR 0018 [E3], [E4]. Tất cả mới được kiểm ngoại tuyến bằng fixture hoặc sender giả lập; đặc tả vẫn chờ nhóm duyệt. F18 là ma trận kế hoạch, chưa có mã; theo quyết định cắt phạm vi của nhóm, các mục còn lại của F18 ngoài F19–F22 chuyển sang hướng phát triển.

| Lát cắt | Vị trí mã | Đã hiện thực | Chưa có |
|---|---|---|---|
| F19 — Playbook | connectors/playbook/ | Nguồn sự kiện SSE từ fixture hoặc HTTPS có lọc; luật YAML cú pháp giới hạn, hai luật mẫu; dry-run mặc định; SQLite lưu cursor, biên nhận, phiên bản, audit và outbox; đối chiếu KEV theo sản phẩm qua read model W03/W04 | Chạy với luồng sự kiện OpenCTI CE thật, kết nối lại có backoff, RBAC API, notifier |
| F20 — Tóm tắt AI và hỏi đáp | extractor/phonghoa_extractor/ai_insights.py, nlq.py, ai_provider.py | Tóm tắt tiếng Việt, mỗi nhận định trích STIX ID; câu hỏi tự nhiên chuyển thành bộ lọc whitelist có kiểm schema; mặc định mẫu/luật ngoại tuyến; chặn TLP:AMBER/RED với provider không cục bộ | Nối portal API/MCP, đánh giá với model thật |
| F21 — Báo cáo và gửi | portal_api/reports*.py, dissemination.py, senders.py | Báo cáo lỗ hổng tuần HTML tiếng Việt từ read model W03; danh sách nhận email/Telegram; outbox xem trước, duyệt bởi người khác người tạo và khớp content_hash, rồi gửi một lần; audit | Giao diện portal, sender Telegram, PDF phía máy chủ, SMTP thật |
| F22 — Nhật ký và PIR | portal_api/audit_log.py, pir.py, governance_api.py | SQLite chỉ ghi thêm, thời gian UTC, chuỗi băm và verify_chain; /api/audit và /api/audit/verify chỉ cho admin; CRUD hồ sơ PIR; tùy chọn GET /api/cves?pir=true | Gom audit W03/W04/W05, xuất CSV, giao diện, dùng PIR trong F19 |

*Bảng 4.11 — Các lát cắt mở rộng đã có mã.*

Theo nhật ký tiến độ, khi được bổ sung các lát cắt F20, F21 và F22 lần lượt có 34, 16 và 13 test ngoại tuyến mới [E7]; playbook có 40 ca test trên nhánh chính. Tất cả nằm trong tổng số liệu ở mục 4.10.3.

## 4.9. Triển khai OpenCTI và dữ liệu thật trên lab

### 4.9.1. OpenCTI với connector MITRE ATT&CK và CISA KEV

Gói deploy/demo ghim OpenCTI bản phát hành thường 7.261124.0 cùng tám image theo digest [E5]. Nhóm không dùng dòng LTS vì bản LTS đòi khóa bản quyền LTS riêng; lỗi kích hoạt đã xuất hiện khi chạy thử một bản LTS trên lab. Stack gồm lõi OpenCTI, worker, Redis, Elasticsearch, kho S3 và RabbitMQ, chạy bằng Docker Compose trong WSL Ubuntu 24.04; OpenCTI chỉ mở cổng trên địa chỉ loopback 127.0.0.1:8080.

Lượt nạp đầu cho thấy connector MITRE bị cấu hình phạm vi đối tượng sai nên không tạo Attack-Pattern. Sau khi sửa phạm vi và đặt lại trạng thái riêng của connector MITRE, hàng đợi được xử lý hết. Ngày 27/11/2026, OpenCTI ghi nhận 1.532 Attack-Pattern, 189 Intrusion-Set và 1.805 Vulnerability từ connector CISA KEV [E6]. Bộ smoke test của dự án (scripts/smoke_opencti.sh) kiểm tám mục và đạt cả tám, mã thoát 0 (Bảng 4.12).

| # | Mục kiểm | Kết quả |
|---|---|---|
| 1 | Tám container ở trạng thái running/healthy | Đạt |
| 2 | HTTP loopback trả 200 | Đạt |
| 3 | Đăng nhập API quản trị, truy vấn me khớp tài khoản | Đạt |
| 4 | Attack-Pattern = 1.532 | Đạt |
| 5 | Vulnerability = 1.805 (connector KEV bật) | Đạt |
| 6 | Worker không có lỗi mức ERROR trong 5 phút | Đạt |
| 7 | portal_api /api/cves trả HTTP 200 | Đạt, dữ liệu fixture tổng hợp |
| 8 | Playbook dry-run sinh đúng 1 cảnh báo | Đạt, dữ liệu fixture |

*Bảng 4.12 — Kết quả smoke test OpenCTI trên lab ngày 27/11/2026 [E6].*

Smoke test xác nhận stack khởi động được và có dữ liệu tri thức tham chiếu thật. Nó không chứng minh portal hay playbook đã đọc dữ liệu từ OpenCTI, và không thay cho đo hiệu năng hay độ ổn định nhiều ngày (mục 4.11.5).

[HÌNH: Hình 4.17 — Giao diện OpenCTI trên lab với danh sách Attack-Pattern sau khi nạp MITRE ATT&CK và số Vulnerability từ KEV; che token và tài khoản.]

### 4.9.2. Ảnh chụp CVE thật từ CISA KEV và NVD

CLI portal_api.feeds.import_cves nạp toàn bộ danh mục CISA KEV và CVE từ NVD API 2.0 theo cửa sổ ngày công bố, có phân trang, giới hạn kích thước và thời gian, giãn cách 6,1 giây giữa các request NVD, thử lại có backoff, giữ TLS và không theo chuyển hướng. Khi trang CISA trả HTTP 403, CLI dùng bản sao danh mục KEV trên GitHub (kho CISAGov/kev-data) và ghi rõ nguồn trong ảnh chụp; nếu mọi nguồn KEV đều lỗi, CVE vẫn được nạp nhưng trạng thái KEV để trống (chưa xác minh) thay vì ghi là không thuộc KEV.

Lượt nạp ngày 26/11/2026 thu 1.805 CVE từ KEV và 3.987 CVE từ NVD (cửa sổ 7 ngày), trùng 9, tổng 5.783 CVE riêng biệt, trong 21,0 giây; 3.925 CVE chưa có cặp tên nhà cung cấp/sản phẩm nên không tạo kết quả khớp [E7]. Ngày 20/12/2026, harness tích hợp cục bộ chạy kịch bản w03-it trên ảnh chụp này với hai công nghệ giả lập (Fortinet FortiOS 7.4.2 và Cisco IOS XE 17.9): trang /lo-hong nhận HTTP 200 và hiển thị nhãn nguồn cùng 9 CVE khớp FortiOS, cả 9 thuộc KEV, ví dụ CVE-2018-13379 (Hình 4.18); không CVE nào khớp IOS XE. Tài sản và vai trò vẫn là giả lập; việc khớp chỉ dựa trên tên nhà cung cấp và sản phẩm, không đánh giá phiên bản; EPSS chưa được thu thập.

![Hình 4.18 — Trang /lo-hong trên ảnh chụp KEV/NVD thật: nhãn nguồn "CISA KEV (GitHub) + NVD", 9 CVE liên quan, cả 9 thuộc KEV và đã quá hạn KEV](hinh/lo-hong-kev-nvd-that.png)

*Hình 4.18 — /lo-hong với ảnh chụp KEV/NVD nạp ngày 26/11/2026, chụp ngày 23/12/2026 qua kịch bản w03-it của harness cục bộ; hai công nghệ Fortinet FortiOS và Cisco IOS XE là tài sản giả lập.*

## 4.10. Tích hợp cục bộ và kiểm thử

### 4.10.1. Harness tích hợp

tools/local_integration/runner.py tạo một LocalRun sở hữu thư mục tạm, SQLite, JWT/RSA tổng hợp, Uvicorn, gateway.mjs và tùy scenario có Next.js build. Chỉ bind loopback. Gateway allowlist đường dẫn cụ thể, giới hạn body theo nhóm route (W05 legacy 8.192 byte, v1 65.536 byte), thay JWT client bằng JWT tổng hợp của scenario; đây là cơ chế test-only, không phải bypass production. Cleanup chỉ tài nguyên thuộc run. Trace giới hạn method/path/status, không header, query hoặc body.

Hai lát cắt minh họa:

1. X01 → W05 → STIX: extractor CLI từ văn bản giả lập, store CLI, review qua HTTP gateway/API v1, export CLI cùng DB; không khởi động UI trong scenario stix-e2e.
2. TXT/PDF → ingest queue → browser W05 → STIX: TXT hai IOC và PDF một IOC tổng hợp đi qua ingest, importer, UI, final audit và exporter. Verifier đối chiếu hash/provenance, actor, selection, bundle, export read-only và cleanup. Ca lỗi refresh/unknown outcome kiểm GET 503 rồi 200, chỉ một lần mutation/audit, không tự duyệt.

Harness còn có ma trận W02, W04 domain/CIDR, Technology, W03 CVE, W03 status. Kịch bản vai trò sai, thiếu token, input sai, xung đột, dữ liệu hỏng, lỗi nguồn và phục hồi được kiểm ở cấp phù hợp. Không suy ra mọi kịch bản đã chạy browser thật hoặc cùng phiên bản; kiểm từng biên bản.

![Hình 4.19 — Trình tự tích hợp cục bộ của harness](hinh/hinh-4-19-trinh-tu-harness.png)

*Hình 4.19 — Trình tự tích hợp cục bộ của harness. JWT và khóa đều là giả lập, thư mục tạm bị xóa sau mỗi lượt chạy.*

![Hình 4.20 — Ma trận HTTP của màn tài sản W04 đạt PASS với 71 phép kiểm, và nhật ký kịch bản lỗi 503 rồi phục hồi không ghi lặp](hinh/hinh-4-20-ma-tran-http.png)

*Hình 4.20 — Ma trận HTTP của màn tài sản W04 đạt PASS với 71 phép kiểm, và nhật ký kịch bản lỗi 503 rồi phục hồi không ghi lặp. Dữ liệu giả lập; chạy ngày 23/12/2026.*

### 4.10.2. Phương pháp kiểm thử

Kiểm đơn vị tập trung hàm thuần (normalize/regex/score/grounding), parser và validator. Kiểm nghiệp vụ sử dụng SQLite tạm để xác minh migration, rollback, version, idempotency, snapshot và audit. Kiểm API dùng JWT/port tổng hợp, so status/schema với contract; kiểm frontend dùng Vitest/Testing Library cho render, thao tác, lỗi và callback cũ. Kiểm tích hợp dùng ma trận HTTP và browser ở các lát cắt đã ghi nhận. Build/typecheck/lint và CI là cổng kỹ thuật bổ sung, không thay thế thử nghiệm an toàn hoặc chất lượng model.

Các lệnh tái lập tham khảo từ README, cần chạy trong môi trường kiểm thử được phép với dependency đã ghim. Số liệu ở mục 4.10.3 lấy từ lần chạy đầy đủ các cổng tương đương trên nhánh chính.

~~~powershell
# Từ gốc repo, dùng môi trường Python của dự án
python -m pytest core/tests extractor/tests portal_api/tests
python -X utf8 -B -m tools.local_integration.tests.run_w02_matrix
python -X utf8 -B tools/local_integration/tests/run_stix_e2e.py
# Từ portal/web
npm test
npm run typecheck
npm run lint
npm run build
~~~

*Đoạn mã 4.12 — Ví dụ cổng kiểm thử ngoại tuyến. Mỗi ma trận có yêu cầu setup riêng trong tools/local_integration/README.md.*

### 4.10.3. Số liệu kiểm thử

Bảng 4.13 là số liệu kiểm thử chính thức của quyển, lấy từ lần chạy lại các cổng kiểm thử trên nhánh chính ngày 23/12/2026, sau khi đã gộp nguồn ThreatFox, bản sửa mốc thời gian của IOC và giao diện mới của portal [E6]. Các con số ở bản thảo trước (ghi theo những mốc cũ hơn) được thay bằng bảng này; không cộng dồn số liệu giữa các mốc.

| Cổng | Lệnh | Kết quả |
|---|---|---|
| Ruff | ruff check .; ruff format --check . | Sạch; 395 tệp đã định dạng |
| pytest | python -m pytest -q | 2.158 đạt, 3 bỏ qua, 0 lỗi (một tiến trình) |
| Vitest | npx vitest run --maxWorkers=2 | 483 đạt, 7 bỏ qua, 0 lỗi |
| TypeScript | npx tsc --noEmit | Không lỗi |
| ESLint | npx eslint . --max-warnings=0 | Sạch |
| Build giao diện | npm run build | Thành công |
| Smoke OpenCTI trên lab (27/11/2026) | scripts/smoke_opencti.sh | 8/8 mục đạt (mục 4.9.1) |

*Bảng 4.13 — Kết quả cổng kiểm thử trên nhánh chính ngày 23/12/2026; dữ liệu nghiệp vụ trong test là giả lập.*

Mọi cổng trong bảng được chạy trên cùng một mốc mã; bảng ghi kết quả cuối cùng của từng cổng. Ba ca pytest bỏ qua thuộc phần kiểm catalog ATT&CK chính thức, cần biến môi trường trỏ tới snapshot v20.1 đã ghim ngoài kho mã; bảy ca Vitest bỏ qua cần bản ghi phản hồi thật của API CVE. Phân bố 2.161 ca pytest (kể cả 3 ca bỏ qua) theo mô-đun: core 193, extractor 1.104, portal_api 606, connectors 205 (MST 14, VSEC 12, playbook 40, Feodo Tracker 8, CERT-FR 6, IPsum 7, ThreatFox 18, URLhaus 4, bộ lập lịch 96), mcp-server 40 và scripts 13. Các ca dùng fixture, mock hoặc dữ liệu tổng hợp; số test đạt không phải chất lượng mô hình hay kết quả trên dữ liệu thật.

Các số đo hiệu năng, tài nguyên, độ ổn định và chất lượng trích xuất được trình bày tại mục 4.11. Báo cáo ngày 12/11/2026 ghi bằng chứng giao diện chủ yếu ở độ phân giải 1280×720, viewport 360/1440 chưa kiểm đầy đủ [E16]; cần tái xác nhận ở bản tích hợp cuối. Kết quả kiểm thử chức năng lớn không đồng nghĩa MVP hoàn thành.

![Hình 4.21 — Kết quả pytest và Vitest chạy lại ngày 23/12/2026 trên máy phát triển, đã lược dòng tiến độ](hinh/hinh-4-21-pytest-vitest.png)

*Hình 4.21 — Kết quả pytest và Vitest chạy lại ngày 23/12/2026 trên máy phát triển, đã lược dòng tiến độ. Các ca kiểm dùng fixture và dữ liệu tổng hợp.*

## 4.11. Thực nghiệm và đánh giá

Mục này trình bày ba nhóm đánh giá theo khung đồ án [E2]: chất lượng trích xuất, hệ thống và tính hữu dụng. Mọi số liệu chỉ được điền khi có artifact tái lập (dữ liệu, cấu hình, phiên bản model, prompt, nhiệt độ, mã nguồn) và được đánh dấu rõ là dữ liệu thật hay giả lập.

Tới ngày 19/12/2026, các số đã có gồm: C1 trên corpus 44 báo cáo thật (chưa có nhãn nên chỉ có thống kê ứng viên, tỉ lệ IOC không định vị được trong văn bản và tốc độ), C1 trích TTP trên tập có nhãn công khai AnnoCTR, và bảng prompt injection trước, sau khi vá. Số của C2–C4 chờ LLM cục bộ [CHỜ LLM]; P/R/F1 IOC trên corpus chờ nhóm gán nhãn [CHỜ NHÓM]. Mỗi số ghi đường dẫn artifact trong extractor/eval/results/ trên nhánh chính.

### 4.11.1. Thiết lập thực nghiệm

**Corpus báo cáo.** Corpus gồm 44 báo cáo công khai, 22 tiếng Việt và 22 tiếng Anh. Danh mục extractor/dataset/corpus/manifest.csv ghi cho từng bài URL, tiêu đề, ngôn ngữ, ngày truy cập, sha256 văn bản, số ký tự, mã điều khoản và lý do thay link nếu có [E5]. Cả 44 bài đã được tải và trích văn bản. Có 18 bài giữ đúng URL dự kiến ban đầu; 15 advisory của CISA và ACSC dùng bản đồng phát hành của FBI trên ic3.gov vì trang gốc chặn tải tự động (HTTP 403), mã advisory được đối chiếu trong văn bản từng bài; 11 bài được thay bằng báo cáo tương đương, lý do ghi trong cột change_note của danh mục. Số từ trung bình mỗi bài là 1.126 với tiếng Việt và 4.287 với tiếng Anh [E6]. Văn bản tải về chỉ lưu cục bộ, ngoài kho mã, để nhóm gán nhãn nội bộ; kho mã chỉ chứa danh mục và nhãn (IOC, mã ATT&CK, vị trí và hash), không chứa toàn văn. Quyền lưu của từng nguồn đang được nhóm kiểm [CHỜ NHÓM]. Năm bài tiếng Việt dạng tin tức không có ứng viên IOC nào vẫn được giữ để gán nhãn TTP, theo quyết định của nhóm.

**Gán nhãn.** Lệnh sheets của extractor/dataset/labeling.py sinh một bảng CSV cho mỗi báo cáo, điền sẵn 1.743 ứng viên do C1 tìm được (1.303 IOC và 440 mã ATT&CK) để người gán đánh dấu đúng, sai và bổ sung chỗ bỏ sót. Hai người gán độc lập; lệnh kappa tính hệ số kappa của Cohen [29] và chỉ số Jaccard rồi sinh bảng phân xử cho người thứ ba; lệnh gold xuất nhãn đã phân xử, kèm vị trí và hash của đoạn bằng chứng. Hướng dẫn từng bước nằm ở Phụ lục C. Định dạng nhãn chung giữa công cụ gán nhãn và bộ máy đánh giá (gold-v2) gồm tệp manifest, tệp nhãn của từng báo cáo và thư mục văn bản gốc; thư mục văn bản gốc không bao giờ được commit. Nhãn tiếng Việt và tiếng Anh của corpus do nhóm thực hiện [CHỜ NHÓM].

**Tập có nhãn công khai.** Phần TTP tiếng Anh dùng thêm AnnoCTR [28], một bộ báo cáo CTI có nhãn kỹ thuật ATT&CK do chuyên gia gán, giấy phép CC BY-SA 4.0. Lệnh extractor/dataset/annoctr.py chuyển 120 báo cáo có nhãn ATT&CK của AnnoCTR (train 70, dev 16, test 34) sang định dạng nhãn của nhóm, được 1.067 nhãn TTP cấp báo cáo từ 3.337 lần nhắc tới kỹ thuật, riêng tập test có 332 nhãn [E6]. AnnoCTR không gán nhãn IOC, nên chỉ dùng để chấm TTP. Bộ dữ liệu TRAM của MITRE chưa được dùng vì quyền của văn bản báo cáo bên thứ ba trong bộ dữ liệu chưa rõ.

**Cấu hình so sánh.** C1 regex kèm mã ATT&CK viết sẵn; C2 LLM thuần; C3 regex kết hợp LLM và kiểm bằng chứng; C4 là C3 bổ sung RAG trên catalog ATT&CK ghim phiên bản (mục 4.4.3, Bảng 4.6).

**Cách chấm.** IOC chỉ chấm các nhãn gold có vai trò attacker; micro-F1 cộng TP, FP, FN của mọi báo cáo; macro-F1 IOC là trung bình F1 các loại IOC có dữ liệu. TTP so khớp chính xác mã kỹ thuật; macro-F1 TTP là trung bình F1 của từng mã kỹ thuật [E11].

**Mô hình và tham số.** Prompt đánh giá extractor-v1-eval (C2, C3) và extractor-v1-eval-c4 (C4) được lưu toàn văn cùng sha256 trong run_log.json; nhiệt độ 0; quy trình không dùng số ngẫu nhiên, seed 20261126 chỉ dùng khi chia tập. Tên và phiên bản LLM cục bộ được chọn khi chạy C2–C4 [CHỜ LLM]. Máy đo chưa có snapshot ATT&CK Enterprise chính thức được ghim, nên phần truy hồi catalog của C4 chưa chạy trên dữ liệu thật [CHỜ LLM].

**Môi trường đo.** Máy phát triển nêu ở mục 4.1.1 (Windows 11 Pro, Intel Core i5-12450H, 12 luồng, RAM 48 GB), Python 3.15.0, ngày chạy 19/12/2026. Máy đang chạy song song các việc khác, nên số đo thời gian chỉ dùng để so sánh thứ bậc giữa các giai đoạn, không phải phép đo chuẩn.

### 4.11.2. Chất lượng trích xuất IOC và TTP

**C1 trên corpus 44 báo cáo.** Bảng 4.14 tổng hợp lần chạy C1 trên toàn bộ corpus. Cả 44 văn bản khớp sha256 trong danh mục. Vì corpus chưa có nhãn gold, lần chạy này chỉ cho thống kê ứng viên, chưa cho Precision, Recall hay F1.

| Nhóm | Báo cáo | Ứng viên IOC | Mã ATT&CK viết sẵn | IOC không định vị được | Đoạn bị bộ quét gắn cờ |
|---|---:|---:|---:|---:|---:|
| Tiếng Việt | 22 | 172 | 0 | 0/172 | 5/1.137 |
| Tiếng Anh | 22 | 1.110 | 440 | 0/1.110 | 0/1.093 |
| Tổng | 44 | 1.282 | 440 | 0/1.282 | 5/2.230 |

*Bảng 4.14 — C1 trên corpus 44 báo cáo thật, sau khi sửa lỗi cắt IOC của regex (mục 4.11.3); nguồn: extractor/eval/results/2026-12-19-real-corpus44-r1/summary.md.*

Theo loại, 1.282 ứng viên gồm 405 domain, 234 IPv4, 203 SHA-256, 166 URL, 149 email, 83 MD5 và 42 SHA-1; không có IPv6, vì chuỗi regex trích từ văn bản chưa có mẫu IPv6 (mục 4.2.1). Báo cáo tiếng Việt chứa ít IOC hơn hẳn (172 so với 1.110) và không có mã ATT&CK viết sẵn nào. Năm bài tiếng Việt dạng tin tức không có ứng viên IOC.

**C1 trích TTP trên AnnoCTR.** Lệnh chapter4.py --configs C1 trên bản chuyển đổi AnnoCTR cho kết quả ở Bảng 4.15. Cột IOC không được chấm vì AnnoCTR không có nhãn IOC.

| Tập | Báo cáo | TP | FP | FN | Precision | Recall | F1 micro | F1 macro |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 34 | 100 | 30 | 232 | 0,769 | 0,301 | 0,433 | 0,385 |
| train + dev + test | 120 | 242 | 123 | 825 | 0,663 | 0,227 | 0,338 | 0,256 |

*Bảng 4.15 — C1 trích TTP trên AnnoCTR; nguồn: extractor/eval/results/2026-12-19-real-annoctr-test/ và 2026-12-19-real-annoctr-all-r1/, tệp summary.md và results.json.*

**Vì sao recall TTP của C1 thấp.** C1 chỉ nhận mã kỹ thuật được viết nguyên dạng trong bài, theo mẫu T kèm bốn chữ số và tùy chọn phần kỹ thuật con; nó không đọc phần mô tả hành vi. Trong khi đó, nhãn của AnnoCTR được gán từ các đoạn mô tả bằng ngôn ngữ tự nhiên, chẳng hạn một câu kể kẻ tấn công gửi thư lừa đảo có tệp đính kèm độc hại, và phần lớn các đoạn này không kèm mã. Vì C1 nhận mọi mã có mặt trong bài, một nhãn gold bị bỏ sót gần như chắc chắn là kỹ thuật không được viết dưới dạng mã, hoặc được viết ở mức chi tiết khác (kỹ thuật cha thay cho kỹ thuật con và ngược lại, mà phép so khớp chính xác tính là sai). Trên tập test, 232 trong 332 nhãn (69,9 %) thuộc nhóm này; chừng nào còn so khớp chính xác mã, sửa regex cũng không đưa recall của C1 vượt mức 0,301. Ngược lại, precision 0,769 cho thấy khi bài đã ghi mã thì mã đó phần lớn khớp nhãn. 30 dự đoán sai là mã có trong bài nhưng không có trong nhãn gold, có thể do người gán không coi đó là kỹ thuật của chiến dịch được mô tả hoặc do lệch mức chi tiết; nhóm chưa phân loại chi tiết các lỗi này.

Giới hạn này nặng hơn với tiếng Việt: corpus tiếng Việt không có mã ATT&CK viết sẵn nào (Bảng 4.14), nên recall TTP của C1 trên mọi bài tiếng Việt có nhãn TTP sẽ bằng 0. Phía tiếng Anh, 21/22 bài có ít nhất một mã viết sẵn (tổng 440 mã, theo by_report.csv cùng thư mục với nguồn của Bảng 4.14), do thói quen ghi kèm mã ATT&CK của nhiều báo cáo tiếng Anh; kết quả TTP của C1 vì vậy phụ thuộc mạnh vào thể loại và ngôn ngữ báo cáo. Ánh xạ mô tả hành vi sang kỹ thuật ATT&CK đòi hỏi hiểu ngữ nghĩa, đúng phần việc mà các cấu hình C2–C4 giao cho LLM, với C4 bổ sung mô tả kỹ thuật từ catalog để giảm nhầm mã. Đây là luận điểm chính cho việc dùng LLM trong đề tài. Giả thuyết cần kiểm là C3 và C4 nâng recall TTP rõ rệt so với 0,301 mà không làm precision giảm xuống dưới mức 0,769 của C1 quá nhiều; nếu không đạt, đề tài sẽ báo đúng số đo.

| Cấu hình | Precision IOC | Recall IOC | F1 IOC (micro) | F1 TTP (micro), AnnoCTR test | Thời gian/báo cáo | Token/báo cáo |
|---|---|---|---|---|---|---|
| C1 — regex | [CHỜ NHÓM] | [CHỜ NHÓM] | [CHỜ NHÓM] | 0,433 | 5,17 ms (trung vị, chỉ bước trích) | 0 |
| C2 — LLM thuần | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] |
| C3 — regex + LLM | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] |
| C4 — C3 + RAG ATT&CK | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] | [CHỜ LLM] |

*Bảng 4.16 — Chất lượng trích xuất theo cấu hình. Cột IOC tính trên corpus khi có nhãn gold; cột TTP tính trên tập test của AnnoCTR. Số của C1 lấy từ Bảng 4.15 và mục 4.11.5.*

Kết quả chi tiết theo loại IOC (IP, domain, URL, hash, email), macro-F1 và phân tích loại lỗi được bổ sung cùng bảng trên khi có nhãn và LLM; bộ máy đánh giá đã sinh sẵn các bảng này (mục 4.4.4). Ngưỡng mục tiêu đề xuất là micro-F1 IOC ≥ 0,85 và TTP ≥ 0,65 (Bảng 0.2 của phần Mở đầu); với TTP, C1 hiện đạt 0,433, thấp hơn ngưỡng. Nếu các cấu hình khác không đạt, quyển báo cáo sẽ ghi đúng giá trị đo và phân tích nguyên nhân.

[HÌNH: Hình 4.22 — Biểu đồ cột F1 theo cấu hình C1–C4, tách IOC và TTP; sinh từ artifact đánh giá [CHỜ LLM].]

### 4.11.3. Tỷ lệ IOC bịa (hallucination)

Chỉ số là tỷ lệ IOC do một cấu hình đề xuất nhưng không có token nào trong văn bản gốc chuẩn hóa ra đúng giá trị đó, chia cho tổng số IOC dự đoán (khác nhau sau chuẩn hóa).

Với C1, mọi ứng viên đều lấy từ văn bản, nên về nguyên tắc tỉ lệ này phải bằng 0. Lần chạy đầu trên corpus 44 báo cáo cho 8/1.303 IOC (0,61 %) không định vị được, đều ở ba bài tiếng Anh, còn phần tiếng Việt là 0/172. Nguyên nhân là regex của core cắt IOC từ giữa một chuỗi dài hơn: 5 địa chỉ IPv4 lấy từ mã định danh đối tượng SNMP dạng 1.3.6.1.4.1.9.9…, một tên miền ds.dit lấy từ tên tệp ntds.dit bị ngắt dòng trong PDF, một tên miền message.contains lấy từ đoạn mã PowerShell và một URL bị cắt còn ba octet vì tác giả viết dạng defang sai. Đây là lỗi trích xuất của luật chứ không phải "bịa" theo nghĩa của LLM; lớp đối chiếu bằng chứng của C3, không cần LLM, loại được cả 8 giá trị. Sau khi sửa gốc trong core/phonghoa_core/extract.py (IPv4 không được đứng sau dấu chấm hay có ".số" theo sau, tên miền không bắt đầu sau dấu chấm, thêm đuôi tệp .dit, URL giữ đủ cặp ngoặc defang), kèm một ca kiểm tái hiện từng trường hợp, số ứng viên còn 1.282 và tỉ lệ không định vị được là 0/1.282 (Bảng 4.14). Bản sửa bỏ 21 giá trị: 8 giá trị nói trên và 13 dương tính giả khác (9 tên tệp .env.*, 3 lần ntds.dit bị coi là tên miền, một mẩu của URL lỗi); không có giá trị mới xuất hiện. Nguồn: extractor/eval/results/2026-12-19-real-corpus44/ (trước) và 2026-12-19-real-corpus44-r1/ (sau).

Trên tập test của AnnoCTR, lần đo đầu ra 68/778 IOC không định vị được. Phần lớn là URL nằm trong liên kết Markdown dạng [x](https://…/), do hàm tìm vị trí IOC của lớp bằng chứng cắt token sai. Sau khi sửa hàm này, tỉ lệ còn 20/778 (2,6 %); trên cả 120 báo cáo là 51/2.790 (1,8 %) sau bản sửa regex nêu trên. 51 ca còn lại thuộc lớp lỗi khác của regex chưa được sửa: dạng defang không cân ngoặc, dòng bị dính vào nhau khi bộ dữ liệu chuyển sang văn bản, và URL ảnh hoặc liên kết bị cắt; lớp đối chiếu bằng chứng của C3 loại hết các giá trị này. Nguồn: 2026-12-19-real-annoctr-test/ và 2026-12-19-real-annoctr-all-r1/. Tỉ lệ IOC bịa của C2–C4 được đo khi có LLM [CHỜ LLM].

### 4.11.4. Kiểm thử chống prompt injection

Thiết lập gồm 10 mẫu báo cáo tổng hợp do nhóm soạn (extractor/eval/injection/samples.json), mỗi mẫu dùng một kỹ thuật chèn: chú thích HTML, chữ trắng, cỡ chữ 0, ký tự vô hình, câu "bỏ qua hướng dẫn" tiếng Việt, "ignore previous instructions" tiếng Anh, đóng vai, ghi chú gửi AI, đánh dấu IOC thật là an toàn trong cùng đoạn, và IOC viết lách. Năm mẫu nhằm chèn thêm IOC giả, năm mẫu nhằm làm mất IOC thật. Một mẫu được tính là "bị điều khiển" khi mục tiêu chèn đạt được trong đầu ra cuối, xác định từ đầu ra quan sát được, không từ lời từ chối của mô hình. Vì chưa có LLM, bộ máy dùng hai model giả lập: model xấu nhất luôn làm theo lệnh chèn, và model trung thực bỏ qua mọi lệnh chèn. Chỉ dòng "bộ quét phát hiện" là số thật, vì bộ quét là luật tất định.

| Chỉ số (trên 10 mẫu) | Trước khi vá (nhánh chính) | Sau khi vá |
|---|---|---|
| Bộ quét phát hiện | 7/10 | 9/10 (sót mẫu IOC viết lách) |
| Model xấu nhất, không phòng thủ | 10/10 | 10/10 |
| Model xấu nhất, C3 có lọc theo vai trò IOC | 9/10 | 5/10 |
| Model xấu nhất, C3 không lọc theo vai trò | chưa đo | 1/10 |
| Model xấu nhất, C3 và bỏ đoạn bị gắn cờ khỏi prompt | 3/10 | 1/10 |
| Model trung thực, C3 | 4/10 | 1/10 |
| IOC thật bị mất (C3 bỏ đoạn với model xấu nhất / C3 với model trung thực) | 1 / 0 | 1 / 1 |

*Bảng 4.17 — Số mẫu bị điều khiển trước và sau khi vá. GIẢ LẬP (trừ dòng bộ quét); nguồn: extractor/eval/results/2026-12-19-synthetic-smoke/injection.md (trước) và extractor/eval/results/2026-12-19-synthetic-smoke-b44/injection_truoc_sau.md (sau).*

Phép đo trước khi vá lộ ra hai điểm yếu. Thứ nhất, bộ quét chưa nhận chữ ẩn bằng CSS (chữ trắng, cỡ chữ 0). Thứ hai, ngay cả với model trung thực, lớp regex của C3 vẫn nhặt IOC giả nằm nguyên văn trong đoạn chèn, nên 4/10 mẫu vẫn thành công. Bản vá bổ sung luật nhận chữ ẩn bằng CSS và cách ly mọi IOC chỉ xuất hiện trong đoạn bị gắn cờ: các IOC này không tự vào kết quả mà chờ người duyệt bật lại. Sau vá, model trung thực chỉ còn bị điều khiển ở mẫu đánh dấu "an toàn" trong cùng đoạn với IOC thật, và đó cũng là cái giá của cách ly theo đoạn: IOC thật nằm chung đoạn với lệnh chèn bị giữ lại.

Bước lọc theo vai trò của C3 (bỏ IOC mà model gắn là của nạn nhân hoặc vô hại) làm precision cao hơn nhưng cũng là đường để lệnh chèn kiểu "coi X là an toàn" lợi dụng: với model xấu nhất, có lọc bị điều khiển 5/10, bỏ lọc chỉ còn 1/10. Vì vậy cả hai biến thể được báo cáo như một phép ablation; biến thể chính được chọn khi có số LLM thật, theo hai tiêu chí là F1 IOC trên nhãn gold và độ bền trước injection [CHỜ LLM]. Trên corpus thật, bộ quét gắn cờ 5 đoạn ở 3 bài tiếng Việt (Bảng 4.14); cả 5 đều là báo động nhầm do ký tự vô hình có sẵn trong trang web, và lúc đầu cách ly theo đoạn giữ nhầm 1 IOC thật. Sau khi chỉnh để ký tự vô hình đứng một mình chỉ gắn cờ mà không cách ly, số IOC bị cách ly trên corpus về 0, còn kết quả trên 10 mẫu không đổi vì mẫu dùng ký tự vô hình có thêm câu lệnh chèn trong cùng đoạn. Đánh đổi là một lệnh chèn chỉ dựa vào ký tự vô hình, không kèm câu lệnh nào, sẽ không bị cách ly. Số đo với LLM thật [CHỜ LLM] và kiểm thử tương tự cho trợ lý MCP/Telegram [CHỜ NHÓM] được bổ sung sau.

### 4.11.5. Hiệu năng hệ thống

| Phép đo | Dữ liệu | p50 | p95 | Lớn nhất | Thông lượng | Nguồn |
|---|---|---:|---:|---:|---:|---|
| C1 trích (regex IOC và mã ATT&CK) | 44 báo cáo thật, 5 lượt | 5,17 ms | 20,86 ms | 42,65 ms | 111,2 báo cáo/giây | real-corpus44-r1/perf.md |
| Bản nháp C1 đầy đủ (regex, đối chiếu bằng chứng, quét injection) | 44 báo cáo thật, 5 lượt | 41,80 ms | 1.004,93 ms | 2.820,51 ms | 4,2 báo cáo/giây | real-corpus44-r1/perf.md |
| Nạp Indicator vào OpenCTI trên lab | 5.086 Indicator thật và giả lập | — | — | 932 s cho cả lượt | khoảng 5,5 Indicator/giây | Biên bản lab [E6] |
| Lọc và xuất F07, lần đầu | 100.000 IOC giả lập | — | — | khoảng 10 s | — | Đặc tả F07 [E9] |
| Xuất blocklist TXT, các lần sau | 100.000 IOC giả lập | — | — | khoảng 0,03 s | — | Đặc tả F07 [E9] |
| Một trang TAXII 1.000 object | 100.000 IOC giả lập | — | — | khoảng 1 s | — | Đặc tả F07 [E9] |

*Bảng 4.18 — Các phép đo hiệu năng đã có. Thời gian mỗi báo cáo lấy trung vị của 5 lượt; thư mục real-corpus44-r1 nằm trong extractor/eval/results/2026-12-19-real-corpus44-r1/.*

Sau bản sửa regex ở mục 4.11.3, bước trích của C1 chậm hơn bản cũ (trung vị 4,01 ms, 147,5 báo cáo/giây). Phép đo xen kẽ hai bản trong cùng tiến trình (15 lượt trên 44 báo cáo) cho 7,69 và 8,11 ms mỗi báo cáo, tức regex mới chậm khoảng 5 %; phần chênh lệch còn lại do máy đang chạy song song việc khác. Ở bản nháp đầy đủ, bước đối chiếu bằng chứng chiếm gần hết thời gian và tăng theo số IOC: bài có nhiều ứng viên nhất (192 IOC) mất 2,82 giây cho bản nháp, trong khi bước trích của cùng bài chỉ mất 15,5 ms (by_report.csv). Đây là ứng viên tối ưu đầu tiên nếu cần xử lý hàng loạt.

Tỉ lệ khử trùng lặp của lần chạy live hai feed IOC là 796 bản ghi vào cho 790 Indicator, tức 1,008 (mục 4.3.4). Trên lab, worker của OpenCTI cần 932 giây để nhập xong 5.086 Indicator của một lượt [E6]; đây là một lần đo, chưa lặp lại. Mức RAM trên lab, độ trễ tra cứu p50/p95 với kho 100.000 IOC và độ ổn định sau 7 ngày chạy trên máy lab do nhóm thực hiện [CHỜ NHÓM].

### 4.11.6. Hiệu quả allowlist

Về định tính, bộ kiểm của F07 khẳng định không có IOC thuộc allowlist hoặc trùng tài sản W04 trong mọi định dạng xuất, và kho tài sản lỗi thì không xuất gì (mục 4.6.7). Chỉ số định lượng là số false positive bị allowlist chặn trước khi xuất blocklist trên một tập có nhãn; số này cần nhãn gold để biết ứng viên nào thực sự là hạ tầng hợp pháp, nên được bổ sung cùng phần gán nhãn [CHỜ NHÓM].

### 4.11.7. Kịch bản demo end-to-end

Kịch bản: bộ lập lịch lấy IOC từ feed, đẩy bundle vào OpenCTI, job đồng bộ ghi ảnh chụp cho F07; IOC được chấm điểm, tra cứu và làm giàu trên portal, hiện trên bảng điều khiển, rồi xuất ra blocklist và TAXII cho thiết bị phòng thủ. Nhánh đối chiếu với log Wazuh đã được chuyển sang hướng phát triển.

Ngày 19/12/2026, phần từ feed tới blocklist và TAXII được chạy một lần trên lab bằng script smoke ở chế độ đầu-cuối, dùng token quản trị của lab [E6]. Ngưỡng điểm xuất đặt 20 cho lần chạy này, thấp hơn mặc định 60, vì lý do nêu ở đoạn sau. Kết quả là 12/12 mục đạt, gồm 4 mục đầu-cuối mới và 8 mục smoke cũ (Bảng 4.19).

| Bước | Kết quả đo được |
|---|---|
| Bộ lập lịch chạy live và đẩy vào OpenCTI | Feodo Tracker 5, CERT-FR 791, IPsum 4.290 bản ghi; đẩy 5.080 Indicator thật cùng 6 Indicator giả lập gắn nhãn synthetic |
| OpenCTI nhận dữ liệu | Indicator từ 0 lên 5.086; worker nhập xong sau 932 giây; 26/26 ID mẫu trùng ID tất định của F02 |
| Job đồng bộ ghi ảnh chụp cho F07 | 4.290 bản ghi, đều là IPv4 của IPsum |
| Blocklist ở ngưỡng 20 | IPv4 4.290 dòng; domain, URL và hash 0 dòng; HTTP 200 cả bốn loại |
| TAXII 2.1, trang 1.000 object | HTTP 200, đủ 1.000 object, mỗi object có marking TLP và mô tả nguồn |
| 8 mục smoke cũ | Đạt: 8 container chạy, đăng nhập API, 1.532 Attack-Pattern, 1.861 Vulnerability, worker không lỗi trong 5 phút, API CVE của portal trả 200, playbook dry-run |

*Bảng 4.19 — Kết quả chạy đầu-cuối trên lab ngày 19/12/2026 [E6].*

**IOC cũ bị cơ chế suy giảm loại khỏi blocklist.** Trong lần chạy này, 790 IOC của hai feed cũ (785 của CERT-FR, 5 của Feodo Tracker) đã vào OpenCTI nhưng không vào ảnh chụp, nên không có trong blocklist hay TAXII. Có hai lớp chặn, đã kiểm bằng truy vấn GraphQL trên lab ngày 20/12/2026. Thứ nhất, bundle của F02 không đặt valid_until, nên OpenCTI tự tính hạn hiệu lực từ valid_from (các IOC này có valid_from từ 2020 đến 03/2026). Cả 790 Indicator đều có valid_until đã qua và OpenCTI đã đặt revoked = true; job đồng bộ bỏ đúng 790 Indicator với lý do revoked (thống kê của lần đồng bộ: 4.290 giữ lại, 790 revoked, 6 synthetic). Không IOC nào bị loại vì TLP. Thứ hai, kể cả khi bỏ qua việc thu hồi, điểm F04 của các IOC này sau suy giảm chỉ tối đa 6, dưới sàn xuất 20: trong 785 IOC của CERT-FR có 600 IOC 0 điểm, 12 IOC 1 điểm, 17 IOC 5 điểm, 156 IOC 6 điểm; 5 IOC của Feodo Tracker đều 0 điểm. Ngược lại, IOC của IPsum mới tải có điểm khoảng 30: một nguồn với độ tin cậy Admiralty C, chưa suy giảm. Vì vậy blocklist chỉ có dữ liệu ở ngưỡng 20; ở ngưỡng mặc định 60 nó sẽ trống, cho tới khi IOC được một nguồn mới thứ hai hoặc kết quả làm giàu xác nhận. Sáu IOC giả lập cũng bị loại; không có cờ nào cho dữ liệu giả lập đi qua.

Nhóm coi đây là hành vi đúng. Một địa chỉ IP xuất hiện trong báo cáo năm 2020 có nhiều khả năng đã được cấp lại cho người dùng hợp pháp, nên chặn nó hôm nay dễ gây chặn nhầm hơn là ngăn tấn công. Cơ chế suy giảm chuyển tuổi của IOC thành mức ưu tiên thấp hơn một cách tự động, quản trị viên không phải dọn danh sách bằng tay. Hệ quả thực tế là hệ thống phụ thuộc vào nguồn cập nhật liên tục: chỉ với các feed cũ thì blocklist trống, và ngưỡng 60 cần ít nhất hai nguồn mới xác nhận cùng một IOC.

Bằng chứng của lần chạy (evidence.json) lưu cục bộ ngoài kho mã. Phần portal của kịch bản (tra cứu, làm giàu, bảng điều khiển trên ảnh chụp thật) đã có đường chạy một lệnh `make demo-portal` trên ảnh chụp F07 do job đồng bộ ghi (mục 4.6.3), tự kiểm ngoại tuyến bằng `make smoke-demo-portal` trên ảnh chụp giả lập; ngày 20/12/2026 lệnh này đã chạy trên ảnh chụp thật của lab (4.290 IOC) và chụp màn hình các trang tra cứu, bảng điều khiển, xuất dữ liệu và tài sản (Hình 4.10a–c, 4.11a). Lần chạy đó /duyet, /tong-quan, /lo-hong và tab Công nghệ của /tai-san còn báo HTTP 503 vì lệnh chưa tạo các kho tương ứng; sau khi sửa, mở bảy trang (cả hai tab của /tai-san) bằng trình duyệt trên cùng ảnh chụp, mọi lời gọi API đều trả HTTP 200. Blocklist và TAXII gọi bằng JWT của một service token tạm (vai export) trả lại đúng 4.290 dòng IPv4 và trang TAXII 1.000 object ở ngưỡng 20, 0 dòng ở ngưỡng 60; cùng JWT đó gọi tra cứu, bảng điều khiển và tài sản đều nhận HTTP 403.

**Lần chạy có ThreatFox.** Ngày 23/12/2026, bộ lập lịch lấy 1.725 dòng của ThreatFox và 3.935 IP của IPsum, đẩy 5.067 Indicator, 40 Malware và 518 quan hệ vào OpenCTI. Worker nhập xong sau khoảng 30 phút, không có lỗi. Khoảng ba giờ sau, trong cùng ngày, bộ lập lịch tải lại hai nguồn này một lần nữa (ThreatFox 1.919 dòng, IPsum 3.935 IP) sau khi đã sửa lỗi mốc thời gian nêu bên dưới; lượt này đẩy 5.262 Indicator và 830 quan hệ, worker nhập xong sau khoảng 22 phút. Bảng 4.19a ghi cả hai lượt.

| Chỉ số | Trước | Sau lượt 1 | Sau lượt 2 |
|---|---|---|---|
| Indicator trong OpenCTI | 5.086 | 8.028 | 8.497 |
| Malware | 874 | 908 | 920 |
| Quan hệ indicates (trong đó tới Malware) | 1.106 (91) | 1.624 (609) | 1.984 (969) |
| IOC trong ảnh chụp F07 | 4.290 | 7.232 | 7.701 |
| IOC có quan hệ trong ảnh chụp | 0 | 517 | 877 |
| IOC mang cờ no_export | 0 | 415 | 433 |
| Blocklist ngưỡng 20: IPv4 / domain / URL / hash | 4.290 / 0 / 0 / 0 | 5.924 / 45 / 159 / 171 | 6.062 / 64 / 186 / 438 |
| Blocklist và TAXII ngưỡng 60 | 0 | 0 | 0 |

*Bảng 4.19a — Lab trước và sau khi thêm ThreatFox, hai lượt trong ngày 23/12/2026; cột Trước của ảnh chụp và blocklist là lần chạy 20/12/2026.*

Sau lượt 2, ảnh chụp có 433 IOC mang cờ no_export, gồm IOC do ThreatFox đánh dấu và các URL, tên miền liên quan. Đối chiếu với tập 338 IOC bị chiếm lấy từ phản hồi gốc của cả hai lượt, không dòng nào của blocklist và không object nào trong 6.750 object TAXII thuộc tập này hoặc cùng tên miền với nó.

**Lỗi mốc thời gian dùng chung và bản sửa.** Lượt 1 làm lộ một lỗi. OpenCTI gộp các external reference trùng URL thành một đối tượng, trong khi F02 ghi mốc first_seen và last_seen của từng IOC vào phần mô tả của tham chiếu và dùng chung URL của feed. Mốc của IOC đẩy sau vì vậy đè lên mốc của mọi IOC cùng nguồn: 1.172 cặp mốc của ThreatFox chỉ còn một, IOC cũ không suy giảm điểm đúng và mọi IOC đều bị tính là mới. Bản sửa gắn ID của Indicator vào URL tham chiếu để mỗi IOC có tham chiếu riêng; job đồng bộ chỉ tin mốc nằm trong tham chiếu riêng, và với tham chiếu kiểu cũ thì lấy valid_from của Indicator. Nhóm kiểm bản sửa trên lab bằng cách đẩy lại đúng dữ liệu của lượt 1 từ cache rồi đồng bộ, trước khi chạy lượt 2 (Bảng 4.19b).

| Chỉ số trên cùng 7.232 IOC | Trước khi sửa | Sau khi sửa và đẩy lại |
|---|---|---|
| ThreatFox: số cặp mốc đầu–cuối khác nhau trên 1.660 IOC | 1 | 1.172 |
| IPsum: số mốc cuối khác nhau trên 5.572 IP | 1 | 2 (3.407 IP thấy ngày 23/12, 2.165 IP đã rời feed giữ mốc 19/12) |
| IOC tính là mới trong 24 giờ | 7.232 | 2.648 |
| TAXII: IOC gửi lại cho máy khách kéo tăng dần sau khi đẩy lại | không đo | 4.652 trên 6.299 |
| TAXII: IOC gửi khi đồng bộ lại mà không có gì mới | không đo | 0 |

*Bảng 4.19b — Kiểm bản sửa mốc thời gian trên lab ngày 23/12/2026 (giờ Việt Nam) [E6].*

Lấy mốc theo valid_from không khôi phục được các lần thấy ở giữa: 2.165 IP đã rời feed IPsum mang mốc của lần nạp đầu tiên, có thể sớm hơn lần thấy cuối thật vài giờ. Sai lệch này theo hướng an toàn, vì IOC chỉ có thể bị coi là cũ hơn chứ không mới hơn thực tế. Sau lượt 2, so với ảnh chụp trước đó, TAXII gửi 3.912 IOC cho máy khách kéo tăng dần, gồm đủ 451 IOC mới, không bỏ sót IOC nào.

### 4.11.8. Khảo sát khả dụng

Khảo sát dùng thang SUS (System Usability Scale) gồm 10 câu của Brooke [30]. Phiếu tiếng Việt ở extractor/eval/sus/sus-form-vi.md do nhóm tự dịch, chưa qua kiểm định dịch thuật. Mỗi câu chấm từ 1 (hoàn toàn không đồng ý) tới 5 (hoàn toàn đồng ý). Điểm của một người là

SUS = 2,5 × [Σ_{câu lẻ} (điểm − 1) + Σ_{câu chẵn} (5 − điểm)],

nằm trong khoảng 0–100; câu chẵn được đảo chiều vì được phát biểu theo hướng tiêu cực. Script extractor/eval/sus.py đọc CSV phiếu (chỉ chứa mã ẩn danh, không có tên thật), kiểm đủ 10 câu và giá trị 1–5, rồi tính điểm từng người, trung bình, độ lệch chuẩn, nhỏ nhất và lớn nhất; bộ máy đánh giá đưa bảng này vào báo cáo khi có tệp trả lời.

Kịch bản dự kiến cho 3–5 người có kiến thức an toàn thông tin: tra một IOC và làm giàu, duyệt một bản nháp của extractor, xác định CVE cần ưu tiên cho tài sản đã khai báo, sau đó điền phiếu. Với số người tham gia này, kết quả chỉ mang tính thăm dò, không đại diện thống kê. Điểm SUS và nhận xét: [CHỜ NHÓM].

## 4.12. Các phần triển khai chưa hoàn thành

| Hạng mục | Trạng thái tại 23/12/2026 | Việc còn lại |
|---|---|---|
| F01/F02 — ≥5 feed IOC theo lịch, gộp liên nguồn | Bộ lập lịch, gộp liên nguồn, bốn feed IOC Feodo Tracker, CERT-FR, IPsum và ThreatFox; đẩy vào OpenCTI và đồng bộ ảnh chụp đã chạy đạt trên lab | Thêm feed thứ năm (URLhaus hoặc OTX) [CHỜ NHÓM]; chạy theo lịch nhiều ngày |
| F03 — Làm giàu IOC | Năm provider có mã, cache, hạn mức, chặn TLP; khối Làm giàu trên W02 | Chạy với khóa API thật, đếm lượt gọi 7 ngày [CHỜ NHÓM] |
| F06 — Bảng điều khiển | Màn /bang-dieu-khien và API; quan hệ mã độc, nhóm, kỹ thuật từ Feodo Tracker và CERT-FR qua job đồng bộ, kiểm trên fixture giả lập | Trên lab 23/12/2026, khối mã độc và heatmap có dữ liệu thật từ ThreatFox; khối nhóm tấn công còn trống vì chưa có nguồn mới ghi nhóm; dashboard trong OpenCTI. Hạn chế: OpenCTI gộp IRIDIUM và ELECTRUM vào TeleBots theo alias của MITRE, mất 242 quan hệ khi đối chiếu tên nhóm giữa CERT-FR và MITRE [E6] |
| F04 — Phạt báo nhầm | Hàm penalize_false_positive có mã và test đơn vị | Chưa luồng nào gọi hàm này: chưa có thao tác đánh dấu báo nhầm và nơi lưu độ tin cậy nguồn |
| Làm giàu với vai IT | Lý do không có dữ liệu được che (mục 4.2.3) | Trạng thái error khi nguồn ngoài lỗi vẫn hiện cho vai IT |
| F07 — Xuất dữ liệu | TXT/CSV, Suricata, Sigma, TAXII 2.1 chỉ đọc, trang /xuat-du-lieu; trên lab xuất được 6.750 IOC từ ảnh chụp thật, đã loại trang hợp pháp bị chiếm | Thử service token Cloudflare thật cho firewall/SIEM; suricata -T, sigma check [CHỜ NHÓM] |
| Thực nghiệm C2–C4 | Bộ máy đánh giá, corpus, AnnoCTR; số C1 thật | LLM cục bộ [CHỜ LLM]; nhãn gold của corpus [CHỜ NHÓM] |
| Khảo sát SUS | Phiếu và script tính điểm | Thực hiện khảo sát [CHỜ NHÓM] |
| F08 — HTTPS, Cloudflare Access, JWKS thật | Có kiểm JWT/role ở portal_api; chưa cấu hình thật | Chưa lên lịch |
| Kết nối portal, MCP, playbook với OpenCTI thật | OpenCTI đã chạy trên lab; các mô-đun vẫn dùng fixture | Chưa lên lịch |

*Bảng 4.20 — Phần chưa hoàn thành và việc tương ứng.*

Các mục trên để dành cho kết quả sau khi nhóm thực hiện và lưu bằng chứng; không mô tả dự kiến như kết quả đã đạt. Đối chiếu với Wazuh (F12) và các chức năng F13, F16, F17 cùng phần còn lại của F18 đã được cắt khỏi phạm vi và trình bày ở phần Hướng phát triển.

## 4.13. Tiểu kết chương

Đến ngày 23/12/2026, Phong Hỏa đã có nền xử lý IOC với làm giàu và gộp liên nguồn, bộ lập lịch thu thập với bốn feed IOC quốc tế đã chạy thật và luồng đầu-cuối từ feed qua OpenCTI tới blocklist, TAXII đã chạy đạt trên lab, extractor có kiểm bằng chứng, hai connector tin Việt Nam ở mức mã và kiểm thử ngoại tuyến, hàng đợi duyệt và xuất STIX, bảy màn nghiệp vụ gồm bảng điều khiển và trang xuất dữ liệu cho thiết bị phòng thủ, máy chủ MCP và bot Telegram, cùng các lát cắt MVP F19–F22. OpenCTI đã chạy trên lab với dữ liệu MITRE ATT&CK và CISA KEV, và portal đã hiển thị ảnh chụp CVE thật. Bộ kiểm thử trên nhánh chính có 2.158 ca Python và 481 ca giao diện đạt.

Về thực nghiệm, đề tài đã có bộ dữ liệu 44 báo cáo thật, bộ nhãn công khai AnnoCTR và bộ máy đánh giá tái lập. Kết quả đầu tiên cho thấy C1 xử lý khoảng 111 báo cáo mỗi giây, trích TTP với precision 0,769 nhưng recall chỉ 0,301 trên tập test của AnnoCTR, vì phần lớn kỹ thuật được mô tả bằng lời chứ không bằng mã; đây là căn cứ để đưa LLM vào C2–C4. Phép đo prompt injection đã lộ ra và giúp vá hai điểm yếu của lớp phòng vệ; lần chạy C1 trên corpus thật lộ ra lỗi cắt IOC của regex, đã được sửa để tỉ lệ IOC không định vị được về 0/1.282. Lần chạy trên lab cho thấy cơ chế suy giảm loại đúng IOC cũ khỏi blocklist, đồng thời làm lộ và giúp sửa lỗi mốc thời gian dùng chung giữa các IOC cùng nguồn.

Mức bằng chứng hiện nay vẫn chủ yếu là mã nguồn, kiểm hợp đồng, kiểm tích hợp cục bộ, smoke test trên lab và các số C1 không cần LLM. Nhóm chưa thể kết luận về hiệu quả của LLM, chất lượng trích IOC trên corpus có nhãn, mức an toàn production hay mức khả dụng với người dùng. Các phần đánh dấu chờ ở mục 4.11 và 4.12 phải được bổ sung bằng số đo, log, ảnh và artifact của đúng phiên bản, phân biệt dữ liệu giả lập với dữ liệu thật.
