# Chạy C2–C4 khi đã có LLM cục bộ

Hiện máy dev chưa có LLM nên C2, C3, C3-NOFILTER, C4 ghi "không khả dụng". Tài liệu này để nhóm tự cài một
LLM chạy trên máy (không gửi báo cáo ra cloud) rồi chạy lại toàn bộ chương 4 bằng một lệnh. Trợ lý AI không tự
cài phần mềm; mọi bước cài dưới đây do nhóm làm.

## 1. Chọn máy và model (nhóm quyết định)
- Dùng máy Ubuntu của nhóm hoặc máy Windows có RAM trống nhiều nhất. Model 7B lượng tử 4-bit thường cần vài GB
  RAM; xem dung lượng thật trên trang model trước khi tải [CẦN KIỂM].
- Ví dụ trong repo dùng `qwen2.5:7b` (đọc được tiếng Việt). Chủ chưa chốt model (câu hỏi B39 số 2); chọn xong thì
  ghi tên model vào báo cáo, `run_log.json` sẽ tự lưu.

## 2. Cài Ollama (một lần)
- Ubuntu: làm theo lệnh cài trên trang chính thức `https://ollama.com/download` (thường là một dòng
  `curl ... | sh`). Đọc kỹ lệnh trên trang trước khi chạy [CẦN KIỂM].
- Windows: tải bộ cài từ cùng trang, cài như phần mềm thường.
- Kiểm: `ollama --version` in ra số phiên bản.

## 3. Tải model và kiểm endpoint
```bash
ollama pull qwen2.5:7b                      # tải model về máy (một lần)
curl http://127.0.0.1:11434/v1/models       # phải thấy tên model trong JSON trả về
```
Báo cáo tiếng Anh dài (tới ~13.000 từ) có thể vượt cửa sổ ngữ cảnh mặc định của Ollama và bị cắt mà không báo
lỗi. Nên tạo bản model có ngữ cảnh lớn hơn [CẦN KIỂM giá trị phù hợp với RAM]:
```bash
printf 'FROM qwen2.5:7b\nPARAMETER num_ctx 16384\n' > Modelfile
ollama create qwen2.5-16k -f Modelfile      # rồi dùng PHONGHOA_AI_MODEL=qwen2.5-16k
```

## 4. Chuẩn bị dữ liệu
- Gold: thư mục gold-v2 do `labeling.py gold` xuất (xem `docs/huong-dan/gan-nhan.md`). Để C4 kiểm được mã TTP
  còn hiệu lực, xuất gold với `--attack-version 20.1` (trùng `version` trong pin bên dưới).
- AnnoCTR (chỉ chấm TTP): `../data-corpus/cong-khai/annoctr-gold-v2`.
- Catalog ATT&CK cho C4: tải tệp `enterprise-attack-20.1.json` từ `source_url` ghi trong
  `extractor/tests/fixtures/attack_official/official-pin.json`, đặt NGOÀI repo (ví dụ
  `../data-corpus/attack/`). Lệnh chạy tự so sha256 với pin; sai tệp thì dừng với lỗi.

## 5. Một lệnh chạy cả chương 4
Ubuntu (bash), chạy ở thư mục gốc repo trong `.venv`:
```bash
PHONGHOA_AI_BASE_URL=http://127.0.0.1:11434/v1 PHONGHOA_AI_MODEL=qwen2.5:7b PHONGHOA_AI_TIMEOUT=300 \
  python extractor/eval/chapter4.py --dataset ../data-corpus/gold --split test \
  --attack-snapshot ../data-corpus/attack/enterprise-attack-20.1.json \
  --attack-pin extractor/tests/fixtures/attack_official/official-pin.json \
  --out extractor/eval/results/$(date +%F)-real-gold-test-llm
```
Windows (PowerShell), cùng một dòng:
```powershell
$env:PHONGHOA_AI_BASE_URL="http://127.0.0.1:11434/v1"; $env:PHONGHOA_AI_MODEL="qwen2.5:7b"; $env:PHONGHOA_AI_TIMEOUT="300"; python extractor/eval/chapter4.py --dataset ..\data-corpus\gold --split test --attack-snapshot ..\data-corpus\attack\enterprise-attack-20.1.json --attack-pin extractor/tests/fixtures/attack_official/official-pin.json --out extractor/eval/results/<ngày>-real-gold-test-llm
```
Đổi `--dataset ../data-corpus/cong-khai/annoctr-gold-v2` để chấm TTP trên AnnoCTR (cột IOC ghi "không chấm").
Thêm `--sus-responses extractor/eval/sus/responses.csv` khi đã có phiếu SUS.

## 6. Đọc kết quả
- `report.md`: các dòng C2, C3, C3-NOFILTER, C4 phải ở trạng thái `ok`, nguồn số liệu THẬT. Cột "lỗi LLM" > 0
  nghĩa là model trả sai JSON hai lần liên tiếp ở báo cáo đó (C3/C4 khi ấy chỉ còn regex).
- Bảng injection chuyển sang THẬT (model thật thay model giả lập); dòng "model trung thực" không còn.
- `run_log.json` ghi model, endpoint (chỉ host), nhiệt độ 0, toàn văn prompt và sha256: nộp kèm chương 4.
- Không đổi prompt, model hay ngưỡng sau khi đã xem số trên split `test`; muốn chỉnh thì chỉnh trên `dev`.

## Lỗi thường gặp
- `không khả dụng: chưa bật LLM`: chưa đặt hai biến môi trường trong cùng phiên lệnh.
- `invalid_timeout`: `PHONGHOA_AI_TIMEOUT` phải trong (0, 300] giây.
- Gold TLP:AMBER/RED bị chặn nếu endpoint không phải `127.0.0.1`/`localhost` (quy tắc an toàn của repo).
