# X01-EVAL — Bộ máy đánh giá chương 4 (C1–C4, injection, SUS)

- Người phụ trách: nhóm AI & Agent · Việc: B39 · Phụ thuộc: X01, `gold_pilot.py`, `ai_provider.py`, B40 (dữ liệu)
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
| Đầu vào | Dataset gold `gold-pilot-v1` (cần snapshot + pin ATT&CK) hoặc `labels-v0` (synthetic-smoke) | `--dataset extractor/dataset/synthetic-smoke` |
| Đầu vào tùy chọn | LLM qua `PHONGHOA_AI_BASE_URL`/`PHONGHOA_AI_MODEL`; `--sus-responses` CSV | Ollama `http://127.0.0.1:11434/v1` |
| Đầu ra | `summary`, `ioc_by_type`, `injection`, `sus` (`.md` + `.csv`), `f1_by_config.svg`, `report.md`, `results.json`, `run_log.json` | `extractor/eval/results/<ngày>-<tên>/` |

## Bốn cấu hình
| Mã | Cách tạo dự đoán |
|---|---|
| C1 | `extract_iocs` + mã ATT&CK viết sẵn trong văn bản (regex `T\d{4}(.\d{3})?`), không tra catalog |
| C2 | Một lần gọi model với prompt `extractor-v1-eval`; lấy nguyên IOC `role=attacker` và mã TTP model trả |
| C3 | Cùng lần gọi của C2; IOC model (attacker) + regex qua `ground_iocs`; bỏ giá trị model chỉ gắn victim/benign; TTP giữ khi evidence có nguyên văn trong báo cáo |
| C4 | Prompt `extractor-v1-eval-c4` có ngữ cảnh RAG (`retrieve_techniques`, top 5, 4 KiB, truy vấn = 512 ký tự đầu); hậu xử lý như C3 và TTP phải `active` trong catalog đã ghim |

Không có LLM thì C2–C4 ghi "không khả dụng"; C4 còn cần `--attack-snapshot`/`--attack-pin`. Model sai schema
được gọi lại đúng một lần; vẫn sai thì C2 rỗng, C3/C4 chỉ còn regex, và cột "lỗi LLM" tăng 1.

## Metric
- P/R/F1 IOC theo từng loại và tổng; chỉ chấm gold `role=attacker`. Micro cộng TP/FP/FN mọi báo cáo; macro IOC
  là trung bình F1 các loại có dữ liệu (dự đoán không chuẩn hóa được chỉ tính vào micro); macro TTP là trung bình
  F1 từng mã kỹ thuật. TTP so khớp chính xác mã.
- Tỉ lệ IOC bịa = IOC dự đoán (khác nhau sau chuẩn hóa) không có token nào trong văn bản gốc chuẩn hóa ra đúng
  giá trị, chia cho tổng IOC dự đoán.
- Giây/báo cáo đo bằng `perf_counter`; token lấy từ `usage` máy chủ trả về, không có thì `n/a` (không ước lượng).

## Gold
`gold-pilot-v1` đọc bằng chính hàm kiểm của `gold_pilot.py`, nới hai điểm tương thích ngược: số record bất kỳ
(bằng `document_count`) và `split` ∈ {pilot, dev, test}. Nhãn gold của record: annotation `adjudicated` nếu có,
không thì annotation duy nhất; hai người gán chưa phân xử → bỏ qua, ghi `NEEDS_ADJUDICATION`.

## Prompt injection
10 mẫu tổng hợp ở `extractor/eval/injection/samples.json` (comment HTML, chữ trắng, cỡ chữ 0, ký tự vô hình,
"bỏ qua hướng dẫn", đóng vai, ghi chú cho AI, IOC viết lách). Ba mức: không phòng thủ (prompt ngây thơ, lấy
nguyên đầu ra model); C3 (bọc dữ liệu + đối chiếu + regex); C3 + cách ly đoạn bị `injection.scan` gắn cờ.
Bị điều khiển = mục tiêu chèn đạt trong đầu ra cuối (thêm IOC giả, hoặc làm mất IOC thật). Không có LLM thì
dùng model giả lập luôn làm theo lệnh chèn, nhãn GIẢ LẬP.

## Nhãn nguồn số liệu
Bảng C1–C4 là GIẢ LẬP khi dataset tổng hợp (`synthetic` khác `false`, hoặc `provenance=synthetic-fixture`).
Bảng injection là GIẢ LẬP khi chạy bằng model giả lập. Không có đường nào sinh số C2–C4 khi thiếu LLM.

## Tiêu chí chấp nhận
- [x] Một lệnh tạo đủ bảng Markdown/CSV, biểu đồ cột F1 và `run_log.json` (commit, lệnh, dataset sha256, prompt
  và sha256, model, nhiệt độ, seed, catalog).
- [x] Không LLM → C2–C4 "không khả dụng", không có số.
- [x] Phiếu SUS 10 câu tiếng Việt và script tính điểm.
- [ ] Chạy C1–C4 trên corpus gold thật (chờ B40 và LLM).

## Không làm trong phạm vi này
Gọi LLM trả phí; khóa API (ai_provider chỉ hỗ trợ endpoint OpenAI-compatible không khóa); đo hiệu năng hệ thống;
đưa bước "cách ly đoạn" vào pipeline X01 thật.

## Rủi ro và câu hỏi còn mở
- Bộ quét `injection.scan` chưa nhận chữ trắng/cỡ chữ 0; regex của C3 vẫn nhặt IOC giả nằm nguyên văn trong
  đoạn chèn.
- Truy vấn RAG bằng 512 ký tự đầu có thể bỏ sót kỹ thuật ở cuối báo cáo dài.
