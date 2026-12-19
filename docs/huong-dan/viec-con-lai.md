# Việc còn lại tới hạn nộp (lập 19/12/2026)

Đóng băng **31/01/2027**, nộp **27/02/2027**. Trạng thái tính năng: [HANDOFF](../HANDOFF.md).
Vai: **HT** = Hạ tầng & Dữ liệu, **WR** = Web & Red team, **AI** = AI & Agent; P1, P2, P3 là ba người gán nhãn
(chia ở [gan-nhan.md](gan-nhan.md) mục 1). Hạn là đề xuất; đổi thì ghi lại vào bảng này.

Mọi lệnh chạy ở thư mục gốc repo, trong `.venv`. Thư mục dữ liệu nằm ngoài git, cạnh repo: `DATA=../data-corpus`.
Cột "Thử" ghi lệnh đã chạy thử ngoại tuyến ngày 19/12/2026 hay chưa.

| # | Việc | Ai | Cách làm | Xong khi | Hạn | Thử |
|---|---|---|---|---|---|---|
| 1 | Gán nhãn đợt thử (5 bài) | P1, P2; P3 phân xử | Mục A, bước 1–2; [gan-nhan.md](gan-nhan.md) | Jaccard ≥ 0,80 và kappa ≥ 0,75 | 06/01 | đã thử |
| 2 | Gán nhãn nhóm A, B, C (39 bài) | P1–P3 theo bảng chia | Mục A, bước 1–2 | Đủ 44 tệp ở `gan-nhan/nguoi1/` và `nguoi2/` | 22/01 | — |
| 3 | Kappa, phân xử, xuất gold-v2 | Người phân xử + HT | Mục A, bước 2–3 | `$DATA/gold/manifest.json` có 44 bài, lệnh không báo lỗi | 24/01 | đã thử |
| 4 | Chạy lại C1 trên gold | AI | Mục A, bước 4 | `report.md` có dòng C1 `ok`; điền Bảng 4.16 | 25/01 | đã thử |
| 5 | Chọn và cài LLM cục bộ | AI | [CHAY_LLM.md](../../extractor/eval/CHAY_LLM.md) bước 1–3 | `curl .../v1/models` thấy tên model; tên model ghi vào quyển | 06/01 | chưa (cần cài) |
| 6 | Chạy C2–C4, điền `[CHỜ LLM]` | AI | Mục B | C2–C4 `ok` trong `report.md`; 0 marker `[CHỜ LLM]` | 27/01 | chưa (cần LLM) |
| 7 | Lần chạy lab cuối | HT + WR | Mục C | `SMOKE PASS`; hình lab đã chụp; lý do 790 IOC có số | 10/01 | chưa (cần lab) |
| 8 | Khảo sát SUS 3–5 người | WR | Mục D | `sus.py` in điểm; điền mục 4.11.8 | 17/01 | đã thử |
| 9 | Thông tin nhóm, điều khoản 44 bài | Cả nhóm | Mục E | 0 marker `[NHÓM ĐIỀN]`; cột `source_license` không còn `unknown` | 10/01 | đã thử (lệnh đếm) |
| 10 | Kiểm luật Suricata và Sigma | HT | Mục F | `suricata -T` và `sigma check` không lỗi; chụp kết quả | 17/01 | một phần |
| 11 | Cập nhật số vào slide | WR | Mục G | Slide không còn ô `[CHỜ]`; xem lại ảnh render | 29/01 | chưa |
| 12 | Đóng băng | Cả nhóm | Mục H | Cổng test xanh, đếm marker = 0, `main` đã merge | 31/01 | đã thử (đếm) |
| 13 | In và nộp | Cả nhóm | Mục H | Đã nộp quyển và bản mềm | 27/02 | — |

## A. Gán nhãn và chạy lại C1
```bash
DATA=../data-corpus
# 1) Sinh bảng điền sẵn (44 bài), chép mau/ thành nguoi1/ và nguoi2/ gửi người gán
python extractor/dataset/labeling.py sheets --text-dir $DATA/text --out $DATA/gan-nhan/mau
# 2) Hai người nộp xong: kappa + bảng phân xử (ô trùng đã điền sẵn)
python extractor/dataset/labeling.py kappa --sheets $DATA/gan-nhan/nguoi1 --sheets-2 $DATA/gan-nhan/nguoi2 \
  --out $DATA/gan-nhan/phan-xu --report $DATA/gan-nhan/kappa.json
# 3) Người phân xử điền hết cột phan_xu, rồi xuất gold-v2 (C4 cần đúng 20.1)
python extractor/dataset/labeling.py gold --sheets $DATA/gan-nhan/phan-xu --text-dir $DATA/text \
  --out $DATA/gold --attack-version 20.1
# 4) Chấm C1
python extractor/eval/chapter4.py --dataset $DATA/gold --split test --configs C1 \
  --out extractor/eval/results/$(date +%F)-real-gold
```
Gán theo đợt thì chạy lại bước 3 với cùng `--out` và `--attack-version`. Không commit CSV hay `raw/`.

## B. LLM và C2–C4
Làm đúng [CHAY_LLM.md](../../extractor/eval/CHAY_LLM.md) bước 1–6 (lệnh một dòng ở bước 5, gold từ mục A).
Chạy thêm một lần với `--dataset $DATA/cong-khai/annoctr-gold-v2` để chấm TTP. Tìm chỗ cần điền:
```bash
grep -n "\[CHỜ LLM" thesis/0*.md thesis/9*.md
```
Lấy số từ `report.md` và `results.json` của lần chạy; không ước lượng. Chọn biến thể C3 chính
(`thesis/CAU_HOI_NHOM.md` câu 27) trước khi xem số trên split `test`.

## C. Lần chạy lab cuối (Ubuntu/WSL, máy lab)
```bash
make config && make up                                # bật; chờ "healthy" bằng: docker ps
make smoke                                            # 8 mục, không ghi dữ liệu
DEMO_DIR=$PWD/deploy/demo PYTHON=.venv/bin/python make smoke-e2e   # GHI vào OpenCTI lab
```
1. **Lý do 790 IOC cũ bị loại:** chạy lệnh thứ hai ở mục 5 của [chay-lab-dau-cuoi.md](chay-lab-dau-cuoi.md).
   Dòng log `Ảnh chụp F07: {...}` đếm IOC bị bỏ theo lý do (`expired`, `revoked`, `synthetic`, ...). Mở thêm một
   Indicator CERT-FR trong OpenCTI, xem trường "Valid until". Ghi số vào mục 4.11.7, bỏ `[CẦN KIỂM]` ở đó.
2. **Quan hệ và heatmap:** đếm quan hệ trong ảnh chụp, phải có `malware` và `technique` khác 0:
   ```bash
   python -c "import json,collections,sys;d=json.load(open(sys.argv[1],encoding='utf-8'));print(len(d['iocs']),dict(collections.Counter(f.get('kind') for r in d['iocs'] for f in (r.get('related') or []) if isinstance(f,dict))))" data/f07-snapshot.json
   ```
   Trong OpenCTI, mở một Indicator Feodo, tab Knowledge phải thấy Malware với quan hệ `indicates`.
   Kỹ thuật ATT&CK cần connector MITRE (đã có trong `make up`).
3. **Hình:** chụp các hình lab trong danh sách "Hình còn thiếu" của [thesis/README.md](../../thesis/README.md)
   (ví dụ Hình 4.17, 4.18), lưu vào `thesis/hinh/`, thay marker `[HÌNH:]`.
4. **Demo còn lại:** chạy phần portal của kịch bản demo (tra cứu, làm giàu, bảng điều khiển trên ảnh chụp thật)
   theo kịch bản trong bộ bảo vệ (thư mục `BAO_VE`, ngoài repo).
5. **Tắt an toàn** (giữ container và dữ liệu):
   ```bash
   docker compose --env-file deploy/demo/.env -f deploy/demo/compose.yml -f deploy/demo/compose.mitre.yml -f deploy/demo/compose.kev.yml stop
   ```
   Không dùng `down -v` hay `docker volume rm`.

## D. Khảo sát SUS
Phiếu: `extractor/eval/sus/sus-form-vi.md`. Chép `responses-template.csv` thành `extractor/eval/sus/responses.csv`,
mỗi người một dòng, chỉ ghi mã ẩn danh (R01, R02...), không ghi tên.
```bash
python extractor/eval/sus.py --responses extractor/eval/sus/responses.csv
```
Thêm `--sus-responses extractor/eval/sus/responses.csv` vào lệnh chương 4 để bảng SUS vào báo cáo.

## E. Thông tin nhóm và điều khoản
```bash
grep -n "\[NHÓM ĐIỀN\|\[CHỜ NHÓM" thesis/0*.md thesis/9*.md     # chỗ cần điền
python -c "import csv,collections;r=list(csv.DictReader(open('extractor/dataset/corpus/manifest.csv',encoding='utf-8-sig')));print(collections.Counter(x['source_license'] for x in r))"
```
- Điền tên 3 sinh viên, giảng viên hướng dẫn, trường, ngày bảo vệ; mẫu quyển và mẫu slide của trường;
  trả lời các mục trong `thesis/CAU_HOI_NHOM.md`.
- Điều khoản: mở `url` từng dòng của `extractor/dataset/corpus/manifest.csv`, đọc điều khoản sử dụng, ghi giấy
  phép vào cột `source_license`. Ngày 19/12/2026 cả 44 dòng đang `unknown`, `storage_right` đều `link-only`.
  Kiểm luôn hai điểm `[CẦN KIỂM]` về CC0 và etalab-2.0 trong tệp câu hỏi phản biện của bộ bảo vệ.

## F. Kiểm luật Suricata và Sigma
Sinh tệp từ ảnh chụp (đổi tệp fixture thành `data/f07-snapshot.json` để dùng dữ liệu lab):
```bash
PYTHONPATH=core:extractor python -c "import sys,datetime;from portal_api.export import JsonSnapshotPort,select_iocs,render_suricata,render_sigma;i=select_iocs(JsonSnapshotPort(sys.argv[1]).snapshot().records,min_score=60);open('phonghoa.rules','w',encoding='utf-8').write(render_suricata(i));open('phonghoa-sigma.yml','w',encoding='utf-8').write(render_sigma(i,today=datetime.date.today()))" portal_api/tests/fixtures/f07-export-snapshot.json
```
Trên Windows thay `core:extractor` bằng `"core;extractor"`. Hai tệp sinh ra không commit.
Trên Ubuntu (chưa chạy thử; tên gói `[CẦN KIỂM]`):
```bash
sudo apt install suricata && sudo suricata -T -c /etc/suricata/suricata.yaml -S phonghoa.rules
pipx install sigma-cli && sigma check phonghoa-sigma.yml
```

## G. Slide bảo vệ
Nguồn slide ở thư mục `BAO_VE/nguon-slide` (ngoài repo). Sửa số trong `build.js` cho khớp quyển, rồi:
```bash
npm ci && node build.js
```
`build.js` ghi thẳng ra `slide-bao-ve.pptx` theo hằng `OUT` ở đầu tệp; đổi hằng này nếu máy khác.
Xem ảnh từng slide bằng `render.ps1` (Windows, cần PowerPoint).

## H. Đóng băng và nộp
Đếm marker còn lại trong quyển (README và CAU_HOI_NHOM không tính):
```bash
for m in 'CẦN KIỂM' 'CHỜ LLM' 'CHỜ NHÓM' 'NHÓM ĐIỀN' 'HÌNH:'; do printf '%s: ' "$m"; cat thesis/0*.md thesis/9*.md | grep -o "\[$m" | wc -l; done
```
Số ngày 19/12/2026: CẦN KIỂM 7, CHỜ LLM 32, CHỜ NHÓM 37, NHÓM ĐIỀN 1, HÌNH 47. Lúc đóng băng phải là 0 cả năm.
Sau đó chạy cổng test ở [HANDOFF](../HANDOFF.md), merge `main`, ráp quyển theo thứ tự ở
[thesis/README.md](../../thesis/README.md), in và nộp.
