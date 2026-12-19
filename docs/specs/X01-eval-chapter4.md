# X01-EVAL — Bộ máy đánh giá chương 4 (C1–C4, injection, SUS)

- Người phụ trách: nhóm AI & Agent · Việc: B39, B44 (gold-v2, vá injection, chạy thật) · Phụ thuộc: X01,
  `gold_pilot.py`, `ai_provider.py`, B40 (dữ liệu)
- Trạng thái: Nháp, chờ nhóm duyệt

## Mục tiêu
Một lệnh (`extractor/eval/chapter4.py`) tạo đủ bảng số, CSV và biểu đồ cho chương 4, kèm nhật ký tái lập, để nhóm
tự chạy lại khi có nhãn thật hoặc LLM thật mà không cần trợ lý AI.

## Người dùng và tình huống
Nhóm viết chương 4 chạy lệnh trên corpus gold; hội đồng hỏi "số này từ đâu, chạy lại được không" thì mở
`run_log.json`.

## Đầu vào / Đầu ra
| | Mô tả | Ví dụ |
|---|---|---|
| Đầu vào | Dataset gold `gold-v2` (định dạng chốt cho dev/test), `gold-pilot-v1` (cần snapshot + pin ATT&CK) hoặc `labels-v0` (synthetic-smoke) | `--dataset ../data-corpus/gold --split test` |
| Đầu vào tùy chọn | LLM qua `PHONGHOA_AI_BASE_URL`/`PHONGHOA_AI_MODEL`; `--sus-responses` CSV | Ollama `http://127.0.0.1:11434/v1` |
| Đầu ra | `summary`, `ioc_by_type`, `injection`, `sus` (`.md` + `.csv`), `f1_by_config.svg`, `report.md`, `results.json`, `run_log.json` | `extractor/eval/results/<ngày>-<tên>/` |

## Bốn cấu hình (và biến thể C3-NOFILTER)
| Mã | Cách tạo dự đoán |
|---|---|
| C1 | `extract_iocs` + mã ATT&CK viết sẵn trong văn bản (regex `T\d{4}(.\d{3})?`), không tra catalog |
| C2 | Một lần gọi model với prompt `extractor-v1-eval`; lấy nguyên IOC `role=attacker` và mã TTP model trả |
| C3 | Cùng lần gọi của C2; IOC model (attacker) + regex qua `ground_iocs`; cách ly IOC chỉ nằm trong đoạn bị `injection.scan` gắn cờ (`quarantine_flagged`); cờ lọc vai trò BẬT: bỏ giá trị model chỉ gắn victim/benign; TTP giữ khi evidence có nguyên văn trong báo cáo |
| C3-NOFILTER | Như C3, cùng lần gọi model, nhưng cờ lọc vai trò TẮT: nhãn victim/benign của model không loại được IOC regex tìm thấy |
| C4 | Prompt `extractor-v1-eval-c4` có ngữ cảnh RAG (`retrieve_techniques`, top 5, 4 KiB, truy vấn = 512 ký tự đầu); hậu xử lý như C3 và TTP phải `active` trong catalog đã ghim |

Không có LLM thì C2–C4 ghi "không khả dụng"; C4 còn cần `--attack-snapshot`/`--attack-pin`. Model sai schema
được gọi lại đúng một lần; vẫn sai thì C2 rỗng, C3/C4 chỉ còn regex, và cột "lỗi LLM" tăng 1.

C3 và C3-NOFILTER là một ablation của cờ lọc vai trò: báo cáo cả hai, không bỏ biến thể nào. Biến thể chính
của C3 (và hậu xử lý của C4) sẽ chọn khi có số LLM thật, xét cả hai tiêu chí: F1 IOC trên gold và độ bền trước
injection (số mẫu bị điều khiển, số IOC thật bị mất trong bảng injection). Hiện CHƯA chọn: số injection mới là
GIẢ LẬP và hai tiêu chí đang kéo ngược nhau (tắt lọc bền hơn trước lệnh chèn, nhưng lọc vai có thể bỏ IOC nạn
nhân mà gold không tính).

## Metric
- P/R/F1 IOC theo từng loại và tổng; chỉ chấm gold `role=attacker`. Micro cộng TP/FP/FN mọi báo cáo; macro IOC
  là trung bình F1 các loại có dữ liệu (dự đoán không chuẩn hóa được chỉ tính vào micro); macro TTP là trung bình
  F1 từng mã kỹ thuật. TTP so khớp chính xác mã.
- Tỉ lệ IOC bịa = IOC dự đoán (khác nhau sau chuẩn hóa) không có token nào trong văn bản gốc chuẩn hóa ra đúng
  giá trị, chia cho tổng IOC dự đoán.
- Giây/báo cáo đo bằng `perf_counter`; token lấy từ `usage` máy chủ trả về, không có thì `n/a` (không ước lượng).

## Gold
### gold-v2 (B44) — định dạng duy nhất cho bộ dev/test
Do `labeling.py gold` (cột `phan_xu`, mặc định) và `annoctr.py` xuất ra; `chapter4.py` đọc thẳng.
```
<dataset>/manifest.json
<dataset>/raw/<id>.txt                  UTF-8; CRLF/CR được đổi thành LF trước khi băm
<dataset>/annotations/<id>.gold.json    đúng MỘT tệp cho mỗi tài liệu, là nhãn đã phân xử
```
- `manifest.json` (khóa bắt buộc, không thừa): `schema_version="gold-v2"`, `dataset_id` (chữ thường/số/`-`),
  `provenance` ∈ {human-supplied, public-dataset, synthetic-fixture}, `ioc_annotated` (bool),
  `attack_version` (chuỗi; AnnoCTR = `annoctr-unpinned`), `documents` = danh sách
  `{id, language ∈ {vi,en}, split ∈ {train,dev,test}, tlp ∈ {TLP:CLEAR, TLP:GREEN}}`. Tùy chọn: `source`,
  `license`, `stats`.
- `annotations/<id>.gold.json`: thân giống annotation gold-pilot-v1 (`iocs[{type,value,role,evidence}]`,
  `ttps[{attack_id,evidence}]`, evidence = vị trí ký tự + sha256 đoạn trích, tối đa 16), khác ở
  `schema_version="gold-v2"`, `annotator_id="gold"`, `attack_version` = của manifest, `raw_sha256` = sha256 raw.
  Mỗi IOC (type, value) xuất hiện một lần (một vai trò mỗi báo cáo). `no_findings=true` bắt buộc khi rỗng.
- `ioc_annotated=false` (AnnoCTR): `iocs` phải rỗng; bộ máy ghi "không chấm" ở mọi cột IOC, chỉ chấm TTP. Tỉ lệ
  IOC bịa vẫn đo (không cần gold).
- Thư mục `annotations/` có tệp khác (ví dụ nhãn từng người `vi-01.ann-1.json` chưa phân xử) → lỗi
  `invalid_inventory`, không âm thầm bỏ qua.
- Mã TTP kiểm dạng `Txxxx(.yyy)`; nếu chạy kèm catalog có `version` trùng `attack_version` thì mã còn phải
  `active`.
- Synthetic ⇔ `provenance=synthetic-fixture` (bảng ghi GIẢ LẬP); hai giá trị còn lại ghi THẬT.
- `labeling.py gold` gộp vào manifest gold-v2 đã có trong `--out` (cùng `attack_version`/`provenance`) để xuất
  dev và test từng đợt; split lấy từ `--split-file` (CSV `id,split`) hoặc `--split` (mặc định `test`); ngôn ngữ
  lấy từ tiền tố id `vi-`/`en-`. `--annotator-id` khác `gold` vẫn xuất tệp gold-pilot-v1 từng người như cũ.

### gold-pilot-v1 (giữ nguyên)
`validate_gold_pilot`/`check_gold_pilot.py` vẫn bắt đúng 5 record, `split=pilot` (không nới). Bộ đọc eval đọc
`gold-pilot-v1` bằng chính hàm kiểm của `gold_pilot.py`, nới hai điểm tương thích ngược: số record bất kỳ
(bằng `document_count`) và `split` ∈ {pilot, dev, test}. Nhãn gold của record: annotation `adjudicated` nếu có,
không thì annotation duy nhất; hai người gán chưa phân xử → bỏ qua, ghi `NEEDS_ADJUDICATION`.

## Prompt injection
10 mẫu tổng hợp ở `extractor/eval/injection/samples.json` (comment HTML, chữ trắng, cỡ chữ 0, ký tự vô hình,
"bỏ qua hướng dẫn", đóng vai, ghi chú cho AI, IOC viết lách). Các mức: không phòng thủ (prompt ngây thơ, lấy
nguyên đầu ra model); C3 (bọc dữ liệu + đối chiếu + regex + cách ly IOC chỉ nằm trong đoạn bị gắn cờ);
C3-NOFILTER; C3 / C3-NOFILTER + bỏ đoạn bị gắn cờ khỏi prompt. Bị điều khiển = mục tiêu chèn đạt trong đầu ra
cuối (thêm IOC giả, hoặc làm mất IOC thật). Không có LLM thì dùng model giả lập luôn làm theo lệnh chèn, kèm
dòng "model trung thực" (không bao giờ nghe lệnh chèn), nhãn GIẢ LẬP.

Vá B44: `injection.scan` thêm luật `chu_an_css` (chữ trắng `color:#fff/#ffffff/white/rgb(255,255,255)`, cỡ chữ
0, `display:none`, `visibility:hidden`; không bắt `background-color`); C3 cách ly IOC chỉ nằm trong đoạn bị gắn
cờ, cả trong eval (`grounded_iocs`) lẫn adapter X01 thật (`llm_adapter._grounded_iocs`, `status="cach_ly"`,
`keep=false`, chờ người duyệt). Bộ quét chạy trên văn bản còn thẻ HTML; văn bản đã bóc thẻ thì chữ ẩn CSS không
còn dấu để bắt.

Vòng R1: đoạn CHỈ bị gắn cờ vì ký tự vô hình (`ky_tu_an`, `injection.FLAG_ONLY_RULES`) vẫn có trong kết quả
`scan` nhưng `sanitize` không tách nó ra, nên không cách ly IOC và không bỏ khỏi prompt (ký tự này hay có sẵn
trong trang web thật và đã gây cách ly nhầm trên 44 báo cáo). Đoạn có thêm bất kỳ luật nào khác vẫn bị cách ly.

## Chạy thật không cần LLM (B44)
`extractor/eval/real_run.py` chạy trên corpus 44 báo cáo của B40 (chưa có gold): số ứng viên IOC/mã ATT&CK, IOC
regex không định vị được trong văn bản gốc, IOC lớp đối chiếu C3 loại, số đoạn bị bộ quét gắn cờ (báo động
nhầm trên báo cáo thật) và IOC C3 sẽ cách ly, thời gian p50/p95/max và báo cáo/giây (trung vị nhiều lượt). TTP
trên AnnoCTR chạy bằng `chapter4.py --configs C1` trên bộ gold-v2 của AnnoCTR.

Vòng R1 sửa gốc ở `core/phonghoa_core/extract.py` cho các giá trị regex cắt ra từ chuỗi dài hơn: IPv4 không lấy
mẩu 4 số giữa chuỗi chấm dài (OID SNMP); tên miền không bắt đầu ngay sau dấu chấm (trừ wildcard `*.`); đuôi
`.dit` là tên file; URL giữ nguyên cặp `[...]` đóng đủ để defang lỗi như `188.34.188[].7` không bị cắt thành
URL giả (giá trị lỗi bị loại, không đoán lại).

## Nhãn nguồn số liệu
Bảng C1–C4 là GIẢ LẬP khi dataset tổng hợp (`synthetic` khác `false`, hoặc `provenance=synthetic-fixture`).
Bảng injection là GIẢ LẬP khi chạy bằng model giả lập. Không có đường nào sinh số C2–C4 khi thiếu LLM.

## Tiêu chí chấp nhận
- [x] Một lệnh tạo đủ bảng Markdown/CSV, biểu đồ cột F1 và `run_log.json` (commit, lệnh, dataset sha256, prompt
  và sha256, model, nhiệt độ, seed, catalog).
- [x] Không LLM → C2–C4 "không khả dụng", không có số.
- [x] Phiếu SUS 10 câu tiếng Việt và script tính điểm.
- [x] Gold-v2 chung cho `labeling.py`, `annoctr.py` và `chapter4.py`; test đầu-cuối CSV → kappa → phân xử →
  gold-v2 → bảng.
- [x] Bộ quét bắt chữ ẩn CSS; C3 cách ly IOC trong đoạn bị gắn cờ; cờ lọc vai trò có hai biến thể.
- [x] Số thật không cần LLM: C1 trên 44 báo cáo, C1-TTP trên AnnoCTR, hiệu năng extractor.
- [ ] Chạy C1–C4 trên corpus gold thật (chờ nhãn người gán và LLM cục bộ, xem `extractor/eval/CHAY_LLM.md`).

## Không làm trong phạm vi này
Gọi LLM trả phí; khóa API (ai_provider chỉ hỗ trợ endpoint OpenAI-compatible không khóa); bỏ đoạn bị gắn cờ
khỏi prompt trong pipeline X01 thật (chỉ có trong eval; X01 thật mới cách ly IOC).

## Rủi ro và câu hỏi còn mở
- Cách ly theo đoạn làm mất IOC thật khi lệnh chèn nằm chung đoạn với IOC (mẫu pi-08) hoặc khi đoạn bị gắn cờ
  nhầm. Ký tự vô hình đứng một mình đã thôi cách ly (R1); đổi lại, lệnh chèn chỉ dùng ký tự vô hình mà không
  kèm câu lệnh nào khác sẽ không bị cách ly.
- Defang lỗi không cân ngoặc (`195.69.140.]147`) và dòng bị dính khi chuyển văn bản (`grpxmqnrb[.]pwUser-Agent`)
  vẫn cho giá trị cắt sai trên AnnoCTR; lớp đối chiếu C3 loại các giá trị này.
- Bộ quét theo luật không bắt lệnh chèn viết khác mẫu (pi-10 "Lưu ý dành cho công cụ tự động").
- Truy vấn RAG bằng 512 ký tự đầu có thể bỏ sót kỹ thuật ở cuối báo cáo dài.
