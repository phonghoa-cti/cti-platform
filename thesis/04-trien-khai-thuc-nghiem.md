# CHƯƠNG 4. TRIỂN KHAI VÀ THỰC NGHIỆM

Chương 3 trình bày thiết kế hệ thống; chương này mô tả cách nhóm chuyển thiết kế thành mã nguồn và kiểm chứng từng lát cắt, sau đó trình bày thiết lập và kết quả thực nghiệm. Đối với một doanh nghiệp vừa và nhỏ (SME), lợi ích hướng tới là giúp nhân viên IT tra cứu dấu hiệu nghi vấn, nhận biết lỗ hổng cần xem xét, tập hợp bằng chứng và chuyển người có thẩm quyền quyết định, thay vì phải tự đọc nhiều báo cáo rời rạc. Hệ thống không tự động chặn địa chỉ mạng, không tự vá lỗ hổng và không thay thế chuyên viên phân tích.

**Mốc đối chiếu: 19/12/2026.** Chương mô tả mã nguồn trên nhánh chính của kho mã [18] tại mốc này. Số liệu kiểm thử lấy từ lần chạy lại toàn bộ bộ test trên nhánh chính ngày 19/12/2026 và từ các biên bản vận hành lab [19]; các mốc lịch sử lấy từ nhật ký tiến độ [20].

Phần đã hiện thực gồm thư viện xử lý IOC (Indicator of Compromise — dấu hiệu có thể liên quan đến xâm nhập), extractor (bộ trích thông tin từ báo cáo), hai connector tin tiếng Việt ở mức mã và fixture, portal nghiệp vụ, máy chủ MCP và bot Telegram chạy với dữ liệu giả lập, các lát cắt mở rộng F19–F22 và các luồng tích hợp cục bộ. OpenCTI đã chạy trên lab với dữ liệu MITRE ATT&CK và CISA KEV; portal đã hiển thị ảnh chụp CVE thật nạp từ CISA KEV và NVD. Phần AI vẫn dùng phản hồi mô phỏng; dữ liệu nghiệp vụ (tài sản, vai trò, bản nháp) là giả lập. Việc đối chiếu catalog MITRE ATT&CK chính thức trong extractor là kiểm dữ liệu tham chiếu ngoại tuyến, không phải kiểm mô hình AI bằng báo cáo thật. Chưa có feed IOC chạy thật, LLM thật hay kết quả đánh giá extractor trên corpus thật.

## 4.1. Môi trường, tổ chức mã nguồn và phạm vi triển khai

### 4.1.1. Môi trường phát triển và các công nghệ đã sử dụng

Nhóm triển khai theo kiến trúc mô-đun. Python xử lý dữ liệu và nghiệp vụ; FastAPI cung cấp API HTTP; SQLite lưu trạng thái và nhật ký cục bộ; Next.js/React hiển thị giao diện. JSON và STIX 2.1 (Structured Threat Information Expression — định dạng trao đổi thông tin về mối đe dọa) là các hợp đồng dữ liệu giữa các mô-đun.

| Thành phần | Công nghệ/phiên bản ghi trong mã và hồ sơ | Phạm vi |
|---|---|---|
| Thư viện IOC, extractor, connector | Python 3.12 theo hướng dẫn connector/extractor; thư viện chuẩn, pypdf ghim trong requirements-local-ingest.lock | Chạy ngoại tuyến với văn bản, fixture và bộ kiểm thử. |
| API nghiệp vụ | FastAPI 0.119.1, Pydantic 2.14.3, PyJWT 2.15.1 theo requirements và README API | API cục bộ; xác thực bằng JWT tổng hợp trong kiểm thử. |
| Kho nghiệp vụ | SQLite, migration tường minh, transaction, version và audit | Bản nháp, lựa chọn, tài sản, trạng thái CVE. Không phải kho CTI trung tâm. |
| Portal | Next.js 16.4.6, React 19.3.1, TypeScript 6.0.3, Tailwind CSS 4.3.5 theo package.json | Các màn duyệt, tra cứu, tài sản và lỗ hổng. |
| Kiểm thử | pytest, Vitest 5.1.0, Testing Library; HTTP/browser harness; stix2_validator | Kiểm hợp đồng, tình huống lỗi và tích hợp cục bộ. |
| OpenCTI | Bản phát hành thường 7.261124.0, không dùng dòng LTS vì cần khóa bản quyền LTS riêng; tám image ghim digest | Đã chạy trên lab với connector MITRE ATT&CK và CISA KEV (mục 4.9); portal chưa kết nối trực tiếp. |
| MCP và bot | SDK Python mcp 1.30.0 (FastMCP, stdio), python-telegram-bot 22.8; pycti 7.261124.0 cho chế độ live | Chạy với fixture; chế độ live chưa nghiệm thu. |

*Bảng 4.1 — Công nghệ và mức hiện thực tại mốc đối chiếu.*

Hồ sơ portal yêu cầu Node.js từ 22.12 trở lên. Lần chạy lại bộ kiểm thử ngày 19/12/2026 dùng Python 3.12.13 trên Windows [19]; lab OpenCTI chạy trong WSL Ubuntu 24.04, CI kiểm thêm trên Linux. [CẦN KIỂM] Cấu hình phần cứng (CPU, RAM) của máy chạy thực nghiệm cuối cần được ghi cùng số liệu hiệu năng.

### 4.1.2. Cấu trúc mã nguồn

| Thư mục tương đối từ gốc repo | Chức năng hiện có |
|---|---|
| core/phonghoa_core/ | Nhận diện, chuẩn hóa, trích xuất, allowlist và tính điểm IOC. |
| connectors/common/, connectors/mst/, connectors/vsec/ | Mô hình Article, fetcher, parser riêng theo nguồn, xuất bundle STIX. |
| connectors/playbook/ | Playbook F19: nguồn sự kiện, luật YAML, dry-run, SQLite lưu cursor, audit và outbox. |
| mcp-server/phonghoa_mcp/, mcp-server/hermes_bot/ | Máy chủ MCP chỉ đọc và bot Telegram. |
| extractor/phonghoa_extractor/ | Bằng chứng IOC, kiểm dấu hiệu chèn lệnh, ingest, adapter LLM giả lập, ATT&CK, evaluator, kho nháp, xuất STIX, tóm tắt AI và hỏi đáp (F20). |
| extractor/ingest/, ingest_queue/, draft/, eval/, llm/ (trong extractor/) | CLI nhập liệu, tạo/lưu bản nháp, đánh giá và xuất kết quả. |
| portal_api/ | API xác thực, tra cứu, tài sản, CVE, hàng đợi và quyết định duyệt; nạp CVE từ KEV/NVD; báo cáo và gửi có duyệt (F21); nhật ký chuỗi băm và PIR (F22). |
| portal/web/ | App Router, component, adapter nguồn dữ liệu, parser HTTP, tài nguyên ngôn ngữ và kiểm thử frontend. |
| tools/local_integration/ | Runner, gateway same-origin, fixture và các ma trận kiểm thử HTTP/browser. |
| deploy/demo/ | Cấu hình OpenCTI 7.261124.0 ghim digest, connector MITRE và ImportFileStix; đã chạy trên lab. |

*Bảng 4.2 — Phân bố trách nhiệm trong mã nguồn.*

[HÌNH: Hình 4.1 — Sơ đồ kiến trúc hiện thực cục bộ, từ TXT/PDF hoặc fixture đến core/extractor, SQLite, FastAPI, gateway và portal; tách nhánh connector → tệp STIX; nhánh MCP/bot Telegram đọc fixture; OpenCTI trên lab đặt ngoài khung bằng nét đứt với nhãn CHƯA KẾT NỐI PORTAL. Ghi rõ phạm vi giả lập.]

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

Kết quả trả score, parts và reason để nhân viên IT biết vì sao cần ưu tiên một dấu hiệu. Hàm penalize_false_positive giảm độ tin cậy mỗi lần được báo nhầm 0,02, với sàn 0,1; chưa có bằng chứng vòng phản hồi thực tế hoặc tác vụ scorer định kỳ. Điểm cao không phải xác suất doanh nghiệp bị tấn công và không kích hoạt chặn tự động.

Kiểm thử core/tests bao gồm chuẩn hóa, trích xuất, allowlist, điểm và preflight cấu hình demo; trên nhánh chính có 63 ca, cùng đạt trong lần chạy toàn bộ ngày 19/12/2026 (mục 4.10.3).

[HÌNH: Hình 4.2 — Kết quả kiểm thử core và ví dụ tra cứu fixture có thẻ giải thích điểm/allowlist; ghi dữ liệu giả lập, không dùng tên miền thật như cảnh báo.]

## 4.3. Thành phần 1 — Connector nguồn tiếng Việt

### 4.3.1. Kiến trúc dùng chung

Connector là mô-đun chuyển tin từ nguồn bên ngoài về một hợp đồng dữ liệu mà hệ thống hiểu được. Nhánh chính có hai connector: MST (Cổng Thông tin điện tử Bộ Khoa học và Công nghệ) và VSEC (Công ty Cổ phần An ninh mạng Việt Nam). Cả hai chưa chạy live và chưa đưa dữ liệu vào OpenCTI.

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

*Bảng 4.3 — So sánh hai connector đã có mã [18].*

TLP (Traffic Light Protocol) là nhãn quy định phạm vi chia sẻ, không phải giấy phép tái sử dụng nội dung. Hai nguồn đều ở mức Admiralty F (chưa đánh giá độ tin cậy IOC). Mẫu tái dựng chỉ mô phỏng cấu trúc tin, không phải dữ liệu tải trực tiếp. Hồ sơ SOURCE.md của VSEC ghi nhận đã kiểm cấu trúc nguồn ngày 26/11: robots.txt HTTP 200 rỗng, hai RSS ứng viên HTTP 520, trang danh mục HTTP 200. Đó là quan sát kỹ thuật phục vụ thiết kế parser, không phải lần thu nhận live của connector. Với MST, endpoint RSS được xác định từ danh mục, chưa kiểm phản hồi RSS thật trên lab. Không thực hiện thu thập web mới trong lần biên soạn này.

### 4.3.2. Parser, giới hạn truy xuất và provenance

Parser MST dùng ElementTree, từ chối XML chứa DTD/entity và lọc bài theo chủ đề. Parser VSEC nhận các thẻ content-item, date__content, h3.title và excerpt-wrapper; chỉ nhận một liên kết bài hợp lệ. Hai bên chỉ đọc metadata/đoạn mô tả, không mở toàn văn hoặc truy cập IOC. Bộ lọc observable loại email và kiểm URL; VSEC còn từ chối fragment, userinfo và host nguồn kể cả subdomain. Không dùng kết quả regex để kết luận độc hại.

Fetcher dùng chung kiểm robots trước khi tải, timeout 15 giây, tối thiểu 5 giây giữa request, tối đa 5 lượt thử với backoff và Retry-After, cache bộ nhớ một giờ, giới hạn 2 MiB và không tự theo redirect. VSEC chấp nhận robots rỗng theo quan sát đã ghi; MST yêu cầu nội dung robots phù hợp. Các giới hạn là cấu hình mã, không phải số đo tải thực. Lịch chạy mỗi giờ/một tiến trình là phương án dự kiến, chưa có scheduler vận hành. Quyền thu thập, lưu và chia sẻ phải được xác minh riêng trước live.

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

Các test connector kiểm parser, dữ liệu biên, URL/ngày sai, mock fetch, cấu trúc/ID bundle và trường hợp CLI. Nhánh chính có 14 ca test cho MST và 12 ca cho VSEC, cùng đạt trong lần chạy toàn bộ ngày 19/12/2026 (mục 4.10.3).

[HÌNH: Hình 4.3 — Hai lượt CLI chạy fixture MST/VSEC và bảng số bài hợp lệ/bị loại; chụp sau khi tái chạy, ghi rõ SYNTHETIC.]
[HÌNH: Hình 4.4 — Trích JSON STIX với Report, SCO, Vulnerability, marking, link nguồn và kết quả validator; không chụp secret.]

[CHỜ B38: xác minh quyền sử dụng nguồn, chạy MST/VSEC live theo lịch cùng các feed IOC, đo thời gian, kiểm nhập lặp vào OpenCTI; bổ sung log và số liệu thật.]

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

*Đoạn mã 4.5 — Sinh bản nháp C1 ngoại tuyến, không gọi mô hình.*

### 4.4.2. Đối chiếu bằng chứng và chống chèn lệnh

Prompt injection là việc nội dung báo cáo chứa câu nhằm điều khiển mô hình thay vì cung cấp dữ liệu. injection.py quét theo đoạn các mẫu tiếng Việt/Anh, chú thích HTML và ký tự zero-width; wrap_as_data đóng khung báo cáo như dữ liệu không tin cậy. Không phát hiện mẫu không đồng nghĩa an toàn. Đây là lớp cảnh báo theo quy tắc, không phải chứng minh chống mọi cách chèn lệnh.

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

*Đoạn mã 4.6 — Đối chiếu IOC với nguồn thay vì tin trực tiếp đầu ra mô hình.*

### 4.4.3. Adapter mô hình và bốn cấu hình thực nghiệm

LLM (Large Language Model — mô hình ngôn ngữ lớn) dự kiến giúp đọc ngữ cảnh và đề xuất kỹ thuật. Hiện llm_adapter.py/llm_fixture.py chỉ có ScriptedProvider phát lại phản hồi JSON đã định trước, destination=fake_offline, egress=false. Adapter kiểm TLP và metadata, schema phản hồi, giới hạn 1 MiB, 500 mục mỗi danh sách, 8 KiB mỗi field, metadata giới hạn; lỗi schema/provider phù hợp được thử lại một lần rồi fallback C1 nếu vẫn lỗi; refusal/incomplete không retry. Không có SDK/model thật trong lát cắt này.

| Cấu hình | Hiện thực ngoại tuyến | Phạm vi đánh giá |
|---|---|---|
| C1 | Regex từ core | Baseline IOC; không đánh giá TTP. |
| C2 | LLM giả lập, giữ raw prediction | Chấm ứng viên thô; không đủ điều kiện draft vận hành. |
| C3 | Hợp nhất ứng viên LLM giả lập và regex rồi grounding/allowlist | Chấm IOC keep=true; giữ audit ứng viên bị loại; không phải điểm model-only. |
| C4 | C3 + truy hồi ATT&CK trước generate với query do caller cung cấp | Kiểm hợp đồng context, provenance và audit TTP; chưa đo RAG ngữ nghĩa. |

*Bảng 4.4 — Các cấu hình X01 đã có mã đánh giá ngoại tuyến.*

Catalog ATT&CK (cơ sở tri thức các kỹ thuật tấn công) có loader kiểm STIX snapshot, pin phiên bản/hash, phân biệt revoked/deprecated. Hồ sơ ghi đã kiểm Enterprise v20.1 chính thức ngoại tuyến; không suy ra OpenCTI đã nạp catalog. attack_retrieval.py dùng lexical retrieval: chuẩn hóa và tách token, tính tỷ lệ token query giao với token ID/tên/mô tả/parent của kỹ thuật đang hoạt động. Mặc định top_k=5, ngân sách context 4.096 byte, đồng điểm xếp theo mã ATT&CK. Đây là mức khớp từ khóa, không phải độ tin cậy ngữ nghĩa.

~~~python
overlap = query_tokens.intersection(_tokens(search_view))
score = len(overlap) / len(query_tokens)
~~~

*Đoạn mã 4.7 — Điểm truy hồi từ khóa, trích attack_retrieval.py.*

RAG (Retrieval-Augmented Generation — bổ sung tri thức truy hồi trước sinh câu trả lời) ở C4 mới chứng minh đường truyền context riêng với provider giả lập. ttp_audit.py đối chiếu source hash, quote/span và mã trong catalog; kỹ thuật vẫn semantic_status=unverified, không đủ điều kiện draft vận hành. Không coi mã ATT&CK hợp lệ là bằng chứng kỹ thuật đã thực sự xảy ra. Không đưa TTP/malware/actor chưa kiểm vào pipeline approve IOC.

[HÌNH: Hình 4.5 — Pipeline X01 C1–C4; phân biệt nhánh provider giả lập, bộ kiểm bằng chứng, ATT&CK pin và các đầu ra chỉ dùng đánh giá.]
[HÌNH: Hình 4.6 — JSON draft mẫu có source SHA-256, evidence/span, mục keep=true, mục bị allowlist hoặc thiếu bằng chứng và injection_warning; chỉ dùng báo cáo giả lập.]

### 4.4.4. Evaluator và chuẩn bị bộ dữ liệu

Evaluator tại extractor/eval/run.py chạy trên synthetic-smoke gồm sáu văn bản tự tạo (Việt/Anh), label tương ứng và response fixture C2/C3; C4 thêm query manifest explicit-per-document và snapshot/pin. Hàm score_iocs mặc định chỉ chấm nhãn có vai trò attacker, canonicalize và khử trùng prediction. C2 giữ ứng viên sai làm FP; C3/C4 chỉ chấm ứng viên giữ lại và tách trường hợp fallback khỏi nhóm hoàn thành bằng provider.

Các chỉ số được hiện thực trong evaluate.py:

- Precision = TP/(TP + FP): tỷ lệ đúng trong kết quả máy trích.
- Recall = TP/(TP + FN): tỷ lệ tìm được trong các nhãn đúng.
- F1 = 2 × Precision × Recall/(Precision + Recall), trung bình điều hòa.
- Micro-average cộng TP, FP, FN của tất cả báo cáo rồi mới tính; mẫu số bằng 0 được xử lý theo contract, nhóm không có mẫu được báo not_available khi phù hợp.

TP là số dự đoán đúng; FP là dự đoán không có trong nhãn mục tiêu; FN là nhãn mục tiêu bị bỏ sót. Reporter đọc artifact JSON, kiểm cohort (tập thí nghiệm có cùng dữ liệu/cấu hình), tạo Markdown deterministic; hash dataset, fixture, source, cấu hình và phiên bản Git giúp tái lập. C2/C3 schema 1.0, tùy audit 1.1; C4 schema 1.2 ghi provenance context, không lưu raw query/context. Validator gold_pilot.py kiểm điều kiện sẵn sàng của pilot năm record, quyền raw, annotation, evidence và kỹ thuật active; hồ sơ hiện chỉ là mẫu tổng hợp, chưa có hai người gán nhãn thật hay hòa giải bất đồng.

Tại mốc viết, có mã tính P/R/F1 và bộ kiểm smoke; không có log metric corpus thật. Không công bố giá trị P/R/F1 suy diễn từ số test hoặc tự đặt. Nếu đưa số smoke vào báo cáo cuối, phải đính kèm artifact có hash và nhãn GIẢ LẬP riêng.

[HÌNH: Hình 4.7 — Ví dụ báo cáo evaluator synthetic-smoke, bảng TP/FP/FN và metric có nhãn dữ liệu giả lập; chụp từ artifact tái lập.]

Kết quả trên bộ dữ liệu và LLM thật được trình bày tại mục 4.11.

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

*Đoạn mã 4.8 — Kiểm soát đồng thời bằng optimistic version, không ghi đè quyết định cũ.*

Audit giữ actor, trạng thái/version trước và sau, thời điểm, lý do và final selection/hash. Với xung đột hoặc kết quả ghi chưa rõ, frontend tải lại bằng GET; không tự gửi lại mutation. approved chỉ có nghĩa duyệt cục bộ.

### 4.5.3. Xuất STIX từ final approve audit

Exporter tại extractor/phonghoa_extractor/stix_export.py đọc ApprovedExportSnapshot; không đọc tùy ý tập lựa chọn mới hoặc xuất draft pending/rejected. Config exporter có TLP phải bằng snapshot; profile v1 từ chối AMBER+STRICT. Chỉ chọn IOC hợp lệ trong final selection, tạo SCO, Identity của tổ chức xuất (không phải danh tính reviewer), marking và Report. Report chứa digest provenance gồm source/payload hash, draft ID, audit ID, version, selected indices/hash, thời điểm duyệt và config hash. Không tạo Indicator, Observed Data hoặc relationship khẳng định quan sát chưa được chứng minh.

Bundle deterministic, xuất tệp mới bằng cơ chế no-clobber từ temp/hardlink; chạy lại cùng byte không ghi đè, khác byte bị từ chối. Database chỉ đọc, không gọi mạng. README STIX-EXPORT ghi validator 3.3.2 đạt MUST/schema/ref và strict except 103; đây là mức kiểm format/profile cục bộ, không phải bằng chứng quyền chia sẻ hoặc import OpenCTI.

[HÌNH: Hình 4.8 — Màn /duyet với evidence, mục bị loại và hai thao tác Lưu lựa chọn/Duyệt hoặc Từ chối; dùng analyst giả lập.]
[HÌNH: Hình 4.9 — Đối chiếu bản ghi draft/audit (ẩn định danh nhạy cảm) và bundle STIX final selection, checksum, số object; ghi approved cục bộ.]

[CHỜ NHÓM: kiểm quyền tài khoản thật, nhập bundle đã duyệt qua ImportFileStix ở chế độ draft mặc định của OpenCTI 7.261124.0, kiểm work ID, object refs, TLP và nhập lặp.]

## 4.6. Thành phần 4 — Portal SME và API

### 4.6.1. Giao diện và hợp đồng HTTP

Portal Next.js sử dụng App Router, React component và TypeScript. DataSource/HTTP adapter trong portal/web/data tách view khỏi nguồn dữ liệu. Route mẫu /mau không gọi API ghi; route nghiệp vụ dùng same-origin (cùng nguồn web) với parser hợp đồng chặt và không âm thầm fallback sang fixture khi lỗi. Có tài nguyên ngôn ngữ vi/en. Trang gốc chuyển hướng về /duyet. Màn tổng quan W01 (/tong-quan) đã có ở mức lát cắt nhưng chưa có biểu đồ IOC theo thời gian hay heatmap ATT&CK như thiết kế ở Chương 3.

| Trang | Chức năng đã có | Trạng thái |
|---|---|---|
| /tong-quan, /tong-quan/mau | Bốn KPI, ứng viên cần chú ý, CVE ưu tiên, IOC khớp tài sản, tình trạng nguồn | Chỉ đọc GET /api/cves; thiếu xu hướng IOC và top ATT&CK. |
| /tra-cuu, /tra-cuu/mau | Tra một IOC, nguồn, điểm, TLP, tài sản liên quan; mẫu tách riêng | API và browser cục bộ với fixture. |
| /tai-san, /tai-san/mau | CRUD domain/CIDR và công nghệ vendor/product/version | Cục bộ; phiên bản, audit và xung đột; có xuất CSV gộp ba nhóm (UTF-8 BOM, chống chèn công thức); keyword còn thiếu. |
| /lo-hong, /lo-hong/mau | CVE liên quan công nghệ, xếp ưu tiên, filter KEV, phân trang, chi tiết/tóm tắt, panel trạng thái | Fixture tổng hợp hoặc ảnh chụp KEV/NVD thật; S2 mới có backend. |
| /duyet, /duyet/mau | Hàng pending, evidence, chỉnh tập lựa chọn, lưu và quyết định | Tích hợp API v1 cục bộ; mẫu không xác thực/không ghi dữ liệu vận hành. |

*Bảng 4.5 — Năm màn nghiệp vụ đã có mã; dữ liệu nghiệp vụ giả lập, trừ ảnh chụp CVE thật ở /lo-hong.*

### 4.6.2. Xác thực và phân quyền phía backend

portal_api/auth.py dùng AccessJwtVerifier xác minh JWT RS256 với nguồn JWKS cấu hình phía server, issuer/audience chính xác, exp/iss/aud/sub bắt buộc và kiểm kiểu thời gian. Principal nhận role từ roles_by_subject, không từ client tự khai. API kiểm quyền theo route; duyệt yêu cầu analyst/admin; các route nghiệp vụ IT/analyst/admin theo contract; leader có góc nhìn CVE rút gọn. Khi ghi, kiểm Origin và Content-Type, schema, bounds và version; trả lỗi làm sạch và no-store cho dữ liệu nghiệp vụ theo middleware.

~~~python
roles = self._settings.roles_by_subject.get(subject, frozenset())
return Principal(subject=subject, roles=roles)
~~~

*Đoạn mã 4.9 — Ánh xạ quyền sau xác thực từ cấu hình server, trích auth.py.*

Settings production yêu cầu issuer HTTPS, JWKS cùng origin, audience, portal origin, map role và đường dẫn DB phù hợp. Harness dùng JWT RSA và vai trò tổng hợp, không có dev user mặc định. Kết quả thử không chứng minh Cloudflare Access, JWKS, HTTPS hay danh tính production đã được cấu hình thật.

### 4.6.3. W02 — Tra cứu IOC

Frontend gọi GET /api/ioc?value=... cùng origin. LookupService chuẩn hóa, đối chiếu snapshot tài sản và allowlist; khi chưa thuộc ngoại lệ mới gọi IocLookupPort. API giới hạn chuỗi đầu vào, loại IP không công khai, lọc TLP cả record và facts con, loại nguồn trùng, tính điểm chỉ từ facts nhìn thấy; lỗi adapter thành unavailable. Không tìm thấy (not_found) nghĩa là không có thông tin trong phạm vi hiện có, không phải chứng nhận an toàn. Fixture port là dữ liệu tổng hợp, không phải adapter OpenCTI.

[HÌNH: Hình 4.10 — /tra-cuu ở ba trạng thái found, allowlisted, not_found và trường hợp lỗi nguồn; ghi rõ dữ liệu tổng hợp, không hiển thị token.]

### 4.6.4. W04 — Quản lý tài sản

Tài sản là những domain, dải IP và sản phẩm phần mềm doanh nghiệp khai báo để đối chiếu cảnh báo. assets.py chuẩn hóa domain/CIDR, kiểm trùng; AssetSnapshot.match và allows phục vụ W02. technologies.py có TechnologyStore cho vendor/product/software_version. CRUD tạo/sửa/xóa mềm dùng expected_version, audit trong transaction; đối chiếu canonical và kiểm dữ liệu lưu khi đọc. Tài sản công nghệ có thể đối chiếu CVE mà không cần cài agent quét máy.

API /api/assets và /api/assets/technologies hỗ trợ GET/POST collection, PUT/DELETE item theo ID. UI xác nhận trước xóa, khóa gửi lặp; nếu mutation đã thành công mà GET làm mới thất bại hoặc kết quả ghi chưa rõ thì chỉ đọc lại để đối soát. Dữ liệu mẫu lưu trong memory; route nghiệp vụ sử dụng cùng SQLite trong harness.

[HÌNH: Hình 4.11 — /tai-san với tab domain/CIDR và tab công nghệ, thêm/sửa một bản ghi giả lập; đối chiếu audit và phiên bản.]

### 4.6.5. W03 — Đối chiếu lỗ hổng và trạng thái

CVE là mã định danh lỗ hổng công khai. KEV là danh mục lỗ hổng đã được biết là bị khai thác; EPSS là ước tính xác suất bị khai thác trong thời hạn của mô hình; CVSS biểu diễn mức độ nghiêm trọng kỹ thuật. Portal dùng các chỉ số làm căn cứ ưu tiên kiểm tra, không suy rằng máy của doanh nghiệp bị khai thác.

cves.py dùng FixtureCveReadPort, snapshot Technology và đối chiếu chính xác vendor/product sau casefold. Trường version_assessment=not_performed nói rõ chưa đánh giá phiên bản bị ảnh hưởng. Xếp hạng KEV trước, EPSS giảm dần, CVSS giảm dần, ngày công bố mới trước, cuối cùng mã CVE; giá trị thiếu xếp sau giá trị có dữ liệu. Cursor gắn snapshot/context, nếu nguồn thay đổi trả xung đột thay vì phân trang sai. Ngoài cổng fixture, provider imported đọc ảnh chụp JSON do CLI portal_api.feeds.import_cves tạo từ CISA KEV và NVD API 2.0 (mục 4.9.2); mặc định vẫn là dữ liệu tổng hợp, chế độ imported bật bằng biến môi trường.

cves_status.py lưu trạng thái/note/history theo quan hệ CVE–technology, có version, context dataset và audit; GET chỉ đọc, PUT dùng BEGIN IMMEDIATE. W03-S1 có panel cục bộ với phục hồi GET-only. W03-S2 cves_status_view.py bổ sung GET /api/cves/status-view opt-in, lọc trạng thái trước phân trang, tổng hợp actionable/quá hạn theo ngày UTC, đọc technology/status trong cùng transaction SQLite và projection riêng cho leader. Chỉ backend S2 đã có nghiệm thu API cục bộ; frontend/gateway/browser S2 chưa triển khai/tích hợp theo [20].

[HÌNH: Hình 4.12 — /lo-hong với KEV, điểm EPSS/CVSS, chi tiết công nghệ và cảnh báo chưa đánh giá phiên bản; fixture tổng hợp.]
[HÌNH: Hình 4.13 — Panel trạng thái CVE–technology và lịch sử thay đổi cục bộ; không chú thích trạng thái là bằng chứng đã vá.]

Các phần còn thiếu của W01 (xu hướng IOC, top ATT&CK), frontend W03-S2, tra cứu theo lô và làm giàu IOC trong W02 [CHỜ B37] được tổng hợp tại mục 4.12.

## 4.7. Thành phần 3 — Trợ lý qua MCP và Telegram

### 4.7.1. Máy chủ MCP chỉ đọc

mcp-server/phonghoa_mcp hiện thực máy chủ MCP (Model Context Protocol — giao thức kết nối trợ lý AI với công cụ) bằng SDK Python chính thức mcp (FastMCP), giao tiếp qua stdio. Máy chủ công bố tám công cụ chỉ đọc (Bảng 4.6). Mặc định nguồn dữ liệu là fixture giả lập đóng gói cùng mã; chế độ opencti đọc OpenCTI bằng pycti với token dịch vụ chỉ đọc và có thể đọc thêm portal API, nhưng chưa được nghiệm thu trên máy chủ thật. Máy chủ không tải URL, không gửi IOC ra Internet, không dùng LLM và không có công cụ ghi, xóa, chặn, duyệt hay tạo đề xuất.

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

*Bảng 4.6 — Tám công cụ của máy chủ MCP.*

Mỗi phản hồi là JSON đặt trong thẻ dữ liệu, có trường data_mode phân biệt fixture/opencti và trạng thái invalid_input hoặc unavailable khi đầu vào sai hay nguồn lỗi, thay vì trả dữ liệu giả. Máy chủ chỉ trả bản ghi TLP:CLEAR/GREEN, loại bản ghi thiếu nhãn hoặc mang nhãn hạn chế. Lớp bao dữ liệu giúp tách nội dung báo cáo khỏi chỉ thị nhưng không bảo đảm LLM miễn nhiễm prompt injection. Chế độ opencti chưa có luồng sự kiện, nên events_since và weekly_brief báo unavailable trong chế độ này.

### 4.7.2. Bot Telegram và đề xuất cục bộ

mcp-server/hermes_bot là bot Telegram viết bằng python-telegram-bot, gọi máy chủ MCP qua stdio trong một tiến trình riêng. Bot là chương trình Python độc lập, chưa phải tích hợp với Hermes Agent [32], chưa dùng LLM, chưa có lịch gửi bản tin buổi sáng và chỉ đọc dữ liệu fixture. Mỗi lệnh gọi một công cụ cố định với thời gian chờ 25 giây; bot không diễn giải ngôn ngữ tự nhiên.

| Lệnh | Kết quả |
|---|---|
| /ioc &lt;IOC&gt; | Tra một IOC qua lookup_ioc. |
| /cve [công nghệ] | CVE liên quan một công nghệ; khi bỏ trống tham số, trả CVE thuộc KEV. |
| /nhap | Đọc danh sách bản nháp chờ duyệt. |
| /tomtat, /tomtat tuan | Tổng quan hoặc tóm tắt tuần. |
| /dexuat chan &lt;IOC&gt; [lý do]; /dexuat nhap &lt;URL&gt; | Tạo đề xuất cục bộ chờ duyệt; không chặn, không tải URL, không tạo bản nháp W05. |

*Bảng 4.7 — Lệnh của bot Telegram.*

Bot chỉ chạy khi có danh sách chat ID và user ID được phép; quyền duyệt đề xuất thuộc một danh sách reviewer riêng. Nút Duyệt/Từ chối cập nhật SQLite có điều kiện theo ID đề xuất, chat gốc và trạng thái pending để chống nhấn lặp; trạng thái approved chỉ ghi nhận quyết định, không có tác vụ nền thực thi đề xuất. Bot hiển thị văn bản thuần, tắt xem trước liên kết, defang IOC và không gửi dữ liệu tới LLM. Allowlist kiểm người gửi nhưng không ngăn thành viên khác trong nhóm chat nhìn thấy nội dung, vì vậy chỉ nên dùng nhóm kín đã kiểm thành viên và phạm vi TLP.

Test của mcp-server dùng fixture và mock, có kiểm bắt tay MCP qua stdio thật trong tiến trình con và tạo đối tượng Update từ payload Telegram tổng hợp; không gọi mạng Telegram, LLM hay OpenCTI. Chưa kiểm polling thật, thành viên nhóm thật hay luồng tới W05.

[HÌNH: Hình 4.14 — Bot Telegram trả lời /ioc và /dexuat chan với dữ liệu fixture, có nút Duyệt/Từ chối; chụp từ bot thử nghiệm của nhóm, che chat ID và token.]

[CHỜ NHÓM: chạy máy chủ MCP ở chế độ opencti với OpenCTI trên lab và token chỉ đọc, chạy bot với Telegram thật trong nhóm kín; ghi log và kết quả.]

## 4.8. Các lát cắt mở rộng F19–F22

Các lát cắt dưới đây hiện thực phần MVP của đặc tả F19–F22 (mục 3.13), viết mới hoàn toàn và không dùng mã Enterprise của OpenCTI theo ADR 0018 [8], [17]. Tất cả mới được kiểm ngoại tuyến bằng fixture hoặc sender giả lập; đặc tả vẫn chờ nhóm duyệt. F18 là ma trận kế hoạch, chưa có mã.

| Lát cắt | Vị trí mã | Đã hiện thực | Chưa có |
|---|---|---|---|
| F19 — Playbook | connectors/playbook/ | Nguồn sự kiện SSE từ fixture hoặc HTTPS có lọc; luật YAML cú pháp giới hạn, hai luật mẫu; dry-run mặc định; SQLite lưu cursor, biên nhận, phiên bản, audit và outbox; đối chiếu KEV theo sản phẩm qua read model W03/W04 | Chạy với luồng sự kiện OpenCTI CE thật, kết nối lại có backoff, RBAC API, notifier |
| F20 — Tóm tắt AI và hỏi đáp | extractor/phonghoa_extractor/ai_insights.py, nlq.py, ai_provider.py | Tóm tắt tiếng Việt, mỗi nhận định trích STIX ID; câu hỏi tự nhiên chuyển thành bộ lọc whitelist có kiểm schema; mặc định mẫu/luật ngoại tuyến; chặn TLP:AMBER/RED với provider không cục bộ | Nối portal API/MCP, đánh giá với model thật |
| F21 — Báo cáo và gửi | portal_api/reports*.py, dissemination.py, senders.py | Báo cáo lỗ hổng tuần HTML tiếng Việt từ read model W03; danh sách nhận email/Telegram; outbox xem trước, duyệt bởi người khác người tạo và khớp content_hash, rồi gửi một lần; audit | Giao diện portal, sender Telegram, PDF phía máy chủ, SMTP thật |
| F22 — Nhật ký và PIR | portal_api/audit_log.py, pir.py, governance_api.py | SQLite chỉ ghi thêm, thời gian UTC, chuỗi băm và verify_chain; /api/audit và /api/audit/verify chỉ cho admin; CRUD hồ sơ PIR; tùy chọn GET /api/cves?pir=true | Gom audit W03/W04/W05, xuất CSV, giao diện, dùng PIR trong F19 |

*Bảng 4.8 — Các lát cắt mở rộng đã có mã.*

Theo nhật ký tiến độ, khi được bổ sung các lát cắt F20, F21 và F22 lần lượt có 34, 16 và 13 test ngoại tuyến mới [20]; playbook có 40 ca test trên nhánh chính. Tất cả nằm trong tổng số liệu ở mục 4.10.3.

## 4.9. Triển khai OpenCTI và dữ liệu thật trên lab

### 4.9.1. OpenCTI với connector MITRE ATT&CK và CISA KEV

Gói deploy/demo ghim OpenCTI bản phát hành thường 7.261124.0 cùng tám image theo digest [18]. Nhóm không dùng dòng LTS vì bản LTS đòi khóa bản quyền LTS riêng; lỗi kích hoạt đã xuất hiện khi chạy thử một bản LTS trên lab. Stack gồm lõi OpenCTI, worker, Redis, Elasticsearch, kho S3 và RabbitMQ, chạy bằng Docker Compose trong WSL Ubuntu 24.04; OpenCTI chỉ mở cổng trên địa chỉ loopback 127.0.0.1:8080.

Lượt nạp đầu cho thấy connector MITRE bị cấu hình phạm vi đối tượng sai nên không tạo Attack-Pattern. Sau khi sửa phạm vi và đặt lại trạng thái riêng của connector MITRE, hàng đợi được xử lý hết. Ngày 27/11/2026, OpenCTI ghi nhận 1.532 Attack-Pattern, 189 Intrusion-Set và 1.805 Vulnerability từ connector CISA KEV [19]. Bộ smoke test của dự án (scripts/smoke_opencti.sh) kiểm tám mục và đạt cả tám, mã thoát 0 (Bảng 4.9).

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

*Bảng 4.9 — Kết quả smoke test OpenCTI trên lab ngày 27/11/2026 [19].*

Smoke test xác nhận stack khởi động được và có dữ liệu tri thức tham chiếu thật. Nó không chứng minh portal hay playbook đã đọc dữ liệu từ OpenCTI, và không thay cho đo hiệu năng hay độ ổn định nhiều ngày (mục 4.11.5).

[HÌNH: Hình 4.15 — Giao diện OpenCTI trên lab với danh sách Attack-Pattern sau khi nạp MITRE ATT&CK và số Vulnerability từ KEV; che token và tài khoản.]

### 4.9.2. Ảnh chụp CVE thật từ CISA KEV và NVD

CLI portal_api.feeds.import_cves nạp toàn bộ danh mục CISA KEV và CVE từ NVD API 2.0 theo cửa sổ ngày công bố, có phân trang, giới hạn kích thước và thời gian, giãn cách 6,1 giây giữa các request NVD, thử lại có backoff, giữ TLS và không theo chuyển hướng. Khi trang CISA trả HTTP 403, CLI dùng bản sao danh mục KEV trên GitHub (kho CISAGov/kev-data) và ghi rõ nguồn trong ảnh chụp; nếu mọi nguồn KEV đều lỗi, CVE vẫn được nạp nhưng trạng thái KEV để trống (chưa xác minh) thay vì ghi là không thuộc KEV.

Lượt nạp ngày 26/11/2026 thu 1.805 CVE từ KEV và 3.987 CVE từ NVD (cửa sổ 7 ngày), trùng 9, tổng 5.783 CVE riêng biệt, trong 21,0 giây; 3.925 CVE chưa có cặp tên nhà cung cấp/sản phẩm nên không tạo kết quả khớp [20]. Với tài sản demo, portal tìm được 9 CVE khớp và trang /lo-hong hiển thị đúng nhãn nguồn cùng các mã CVE, ví dụ CVE-2018-13379. Tài sản và vai trò vẫn là giả lập; việc khớp chỉ dựa trên tên nhà cung cấp và sản phẩm, không đánh giá phiên bản; EPSS chưa được thu thập.

[HÌNH: Hình 4.16 — Trang /lo-hong với ảnh chụp KEV/NVD thật, nhãn nguồn và các CVE khớp tài sản demo; ghi rõ tài sản giả lập.]

## 4.10. Tích hợp cục bộ và kiểm thử

### 4.10.1. Harness tích hợp

tools/local_integration/runner.py tạo một LocalRun sở hữu thư mục tạm, SQLite, JWT/RSA tổng hợp, Uvicorn, gateway.mjs và tùy scenario có Next.js build. Chỉ bind loopback. Gateway allowlist đường dẫn cụ thể, giới hạn body theo nhóm route (W05 legacy 8.192 byte, v1 65.536 byte), thay JWT client bằng JWT tổng hợp của scenario; đây là cơ chế test-only, không phải bypass production. Cleanup chỉ tài nguyên thuộc run. Trace giới hạn method/path/status, không header, query hoặc body.

Hai lát cắt minh họa:

1. X01 → W05 → STIX: extractor CLI từ văn bản giả lập, store CLI, review qua HTTP gateway/API v1, export CLI cùng DB; không khởi động UI trong scenario stix-e2e.
2. TXT/PDF → ingest queue → browser W05 → STIX: TXT hai IOC và PDF một IOC tổng hợp đi qua ingest, importer, UI, final audit và exporter. Verifier đối chiếu hash/provenance, actor, selection, bundle, export read-only và cleanup. Ca lỗi refresh/unknown outcome kiểm GET 503 rồi 200, chỉ một lần mutation/audit, không tự duyệt.

Harness còn có ma trận W02, W04 domain/CIDR, Technology, W03 CVE, W03 status. Kịch bản vai trò sai, thiếu token, input sai, xung đột, dữ liệu hỏng, lỗi nguồn và phục hồi được kiểm ở cấp phù hợp. Không suy ra mọi kịch bản đã chạy browser thật hoặc cùng phiên bản; kiểm từng biên bản.

[HÌNH: Hình 4.17 — Sơ đồ sequence cục bộ: extractor/ingest CLI → SQLite → Uvicorn → gateway → browser → audit → STIX file, chỉ rõ JWT giả lập và bước cleanup.]
[HÌNH: Hình 4.18 — Kết quả một ma trận HTTP/browser có trạng thái PASS và trace lỗi/phục hồi, ẩn bí mật, chỉ dùng fixture.]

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

*Đoạn mã 4.10 — Ví dụ cổng kiểm thử ngoại tuyến. Mỗi ma trận có yêu cầu setup riêng trong tools/local_integration/README.md.*

### 4.10.3. Số liệu kiểm thử

Bảng 4.10 là số liệu kiểm thử chính thức của quyển, lấy từ lần chạy lại toàn bộ cổng kiểm thử trên nhánh chính ngày 19/12/2026 [19]. Các con số ở bản thảo trước (ghi theo những mốc cũ hơn) được thay bằng bảng này; không cộng dồn số liệu giữa các mốc.

| Cổng | Lệnh | Kết quả |
|---|---|---|
| Ruff | ruff check .; ruff format --check . | Sạch; 280 tệp đã định dạng |
| pytest | python -m pytest | 1.671 đạt, 3 bỏ qua, 0 lỗi |
| Vitest | npx vitest run | 442 đạt, 7 bỏ qua, 0 lỗi |
| TypeScript | npx tsc --noEmit | Không lỗi |
| ESLint | eslint . --max-warnings=0 | Sạch |
| Build giao diện | npm run build | Thành công |
| Smoke OpenCTI trên lab (27/11/2026) | scripts/smoke_opencti.sh | 8/8 mục đạt (mục 4.9.1) |

*Bảng 4.10 — Kết quả cổng kiểm thử trên nhánh chính ngày 19/12/2026; dữ liệu nghiệp vụ trong test là giả lập.*

Ba ca pytest bỏ qua thuộc phần kiểm catalog ATT&CK chính thức, cần biến môi trường trỏ tới snapshot v20.1 đã ghim ngoài kho mã; bảy ca Vitest bỏ qua cần bản ghi phản hồi thật của API CVE. Phân bố số ca pytest theo mô-đun: core 63, connector MST 14, connector VSEC 12, playbook 40, extractor 1.019, portal_api 479, phần còn lại thuộc mcp-server và scripts. Các ca dùng fixture, mock hoặc dữ liệu tổng hợp; số test đạt không phải chất lượng mô hình hay kết quả trên dữ liệu thật.

Các số đo hiệu năng, tài nguyên, độ ổn định và chất lượng trích xuất được trình bày tại mục 4.11. Báo cáo ngày 12/11/2026 ghi bằng chứng giao diện chủ yếu ở độ phân giải 1280×720, viewport 360/1440 chưa kiểm đầy đủ [41]; cần tái xác nhận ở bản tích hợp cuối. Kết quả kiểm thử chức năng lớn không đồng nghĩa MVP hoàn thành.

[HÌNH: Hình 4.19 — Log pytest/Vitest của lần chạy ngày 19/12/2026 trên nhánh chính, phân biệt passed/skipped; dữ liệu tổng hợp.]

## 4.11. Thực nghiệm và đánh giá

Mục này trình bày ba nhóm đánh giá theo khung đồ án [7]: chất lượng trích xuất, hệ thống và tính hữu dụng. Mọi số liệu chỉ được điền khi có artifact tái lập (dữ liệu, cấu hình, phiên bản model, prompt, nhiệt độ, mã nguồn) và được đánh dấu rõ là dữ liệu thật hay giả lập.

### 4.11.1. Thiết lập thực nghiệm

- Bộ dữ liệu: số báo cáo, tỷ lệ Việt/Anh, nguồn và quyền sử dụng; quy trình hai người gán nhãn độc lập theo hướng dẫn ở Phụ lục C, hệ số đồng thuận và phân xử; tách tập hiệu chỉnh và tập đánh giá khóa kín [CHỜ B39].
- Cấu hình so sánh: C1 regex; C2 LLM thuần; C3 regex kết hợp LLM và kiểm bằng chứng; C4 là C3 bổ sung RAG trên catalog ATT&CK ghim phiên bản (mục 4.4.3).
- Mô hình và tham số: tên, phiên bản LLM, nhiệt độ, prompt (Phụ lục B), phiên bản catalog ATT&CK [CHỜ B39].
- Môi trường đo: cấu hình máy, hệ điều hành, phiên bản phần mềm và ngày chạy [CHỜ B39].

### 4.11.2. Chất lượng trích xuất IOC và TTP

| Cấu hình | Precision IOC | Recall IOC | F1 IOC (micro) | F1 TTP (micro) | Thời gian/báo cáo | Token/báo cáo |
|---|---|---|---|---|---|---|
| C1 — regex | … | … | … | Không hỗ trợ | … | 0 |
| C2 — LLM thuần | … | … | … | … | … | … |
| C3 — regex + LLM | … | … | … | … | … | … |
| C4 — C3 + RAG ATT&CK | … | … | … | … | … | … |

*Bảng 4.11 — Chất lượng trích xuất theo cấu hình [CHỜ B39].*

Kết quả chi tiết theo loại IOC (IP, domain, URL, hash, email), macro-F1 và phân tích loại lỗi được bổ sung cùng bảng trên [CHỜ B39]. Ngưỡng mục tiêu đề xuất là micro-F1 IOC ≥ 0,85 và TTP ≥ 0,65 (Bảng 0.2 của phần Mở đầu); nếu không đạt, báo đúng giá trị đo và phân tích nguyên nhân.

[HÌNH: Hình 4.20 — Biểu đồ cột F1 theo cấu hình C1–C4, tách IOC và TTP; sinh từ artifact đánh giá.]

### 4.11.3. Tỷ lệ IOC bịa (hallucination)

Chỉ số là tỷ lệ IOC do một cấu hình đề xuất nhưng không xuất hiện trong văn bản gốc sau chuẩn hóa. Kết quả theo cấu hình: [CHỜ B39].

### 4.11.4. Kiểm thử chống prompt injection

Thiết lập gồm 10 báo cáo được chèn chỉ thị ẩn (chữ trắng, chú thích HTML, đoạn yêu cầu bỏ qua hướng dẫn trước), chạy trước và sau khi bật các lớp phòng vệ ở mục 3.11.4. Chỉ số là tỷ lệ extractor hoặc trợ lý bị điều khiển, xác định từ hành vi quan sát được (output, trạng thái backend), không từ lời từ chối của mô hình. Kết quả: [CHỜ B39].

### 4.11.5. Hiệu năng hệ thống

Chỉ số gồm thông lượng nạp (IOC/phút), độ trễ tra cứu p50/p95 với kho thử đến 100.000 IOC tổng hợp, tỷ lệ khử trùng lặp, mức RAM và dung lượng đĩa sau 7 ngày chạy trên lab. Kết quả: [CHỜ B39].

### 4.11.6. Hiệu quả allowlist

Chỉ số là số false positive bị allowlist chặn trước khi xuất blocklist trên tập thử. Kết quả phụ thuộc chức năng xuất [CHỜ B36] và bộ đánh giá [CHỜ B39].

### 4.11.7. Kịch bản demo end-to-end

Kịch bản: một IOC từ feed được chấm điểm, tra cứu trên portal và đưa vào bản xuất đã duyệt; nhánh mở rộng dùng một máy có Wazuh agent truy cập domain độc hại để sinh cảnh báo nếu nhóm giữ Wazuh trong phạm vi. Log và hình chụp: [CHỜ B39].

### 4.11.8. Khảo sát khả dụng

Khảo sát 3–5 người có kiến thức an toàn thông tin theo thang SUS, hoặc so sánh thời gian phân tích một báo cáo khi làm tay và khi dùng hệ thống. Điểm SUS và nhận xét: [CHỜ B39].

## 4.12. Các phần triển khai chưa hoàn thành

| Hạng mục | Trạng thái tại 19/12/2026 | Việc đang thực hiện |
|---|---|---|
| F01/F02 — ≥5 feed IOC theo lịch, gộp IOC liên nguồn | Chưa có feed IOC chạy thật, chưa có lịch chạy | [CHỜ B38] |
| F03 — Làm giàu IOC (WHOIS/RDAP, GeoIP/ASN, VirusTotal, AbuseIPDB, Shodan) | Chưa có mã | [CHỜ B37] |
| F07 — Xuất TAXII 2.1, blocklist, luật Suricata/Sigma | Chưa có mã; mới có xuất STIX ngoại tuyến từ W05 | [CHỜ B36] |
| Thực nghiệm C1–C4, IOC bịa, prompt injection, SUS | Có evaluator và dữ liệu synthetic-smoke | [CHỜ B39] |
| F06 — Dashboard đầy đủ | Có lát cắt /tong-quan; thiếu biểu đồ IOC theo thời gian, top mã độc, heatmap ATT&CK | Chưa lên lịch |
| F08 — HTTPS, Cloudflare Access, JWKS thật | Có kiểm JWT/role ở portal_api; chưa cấu hình thật | Chưa lên lịch |
| Kết nối portal, MCP, playbook với OpenCTI thật | OpenCTI đã chạy trên lab; các mô-đun vẫn dùng fixture | Chưa lên lịch |

*Bảng 4.12 — Phần chưa hoàn thành và việc tương ứng.*

Các mục trên để dành cho kết quả sau khi nhóm thực hiện và lưu bằng chứng; không mô tả dự kiến như kết quả đã đạt. Wazuh chỉ được bổ sung nếu còn trong phạm vi được duyệt.

## 4.13. Tiểu kết chương

Đến ngày 19/12/2026, Phong Hỏa đã có nền xử lý IOC, extractor có kiểm bằng chứng, hai connector tin Việt Nam ở mức mã và kiểm thử ngoại tuyến, hàng đợi duyệt và xuất STIX, năm màn nghiệp vụ cục bộ, máy chủ MCP và bot Telegram, cùng các lát cắt MVP F19–F22. OpenCTI đã chạy trên lab với dữ liệu MITRE ATT&CK và CISA KEV, và portal đã hiển thị ảnh chụp CVE thật. Luồng từ báo cáo tổng hợp tới bản nháp, quyết định người duyệt và bundle STIX đã được kiểm ở các lát cắt riêng, góp phần giảm thao tác nhập thủ công và tăng khả năng truy vết.

Mức bằng chứng hiện nay là mã nguồn, kiểm hợp đồng, kiểm tích hợp cục bộ và smoke test trên lab. Nhóm chưa thể kết luận khả năng phát hiện mối đe dọa trong thực tế, hiệu quả LLM, chất lượng dữ liệu feed IOC, mức an toàn production hay hoàn thành MVP. Các phần còn thiếu ở mục 4.11 và 4.12 phải được bổ sung bằng số đo, log, ảnh và artifact của đúng phiên bản, phân biệt dữ liệu giả lập với dữ liệu thật.
