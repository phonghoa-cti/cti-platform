# F02 — Chuẩn hóa và khử trùng lặp

- Vai: Hạ tầng & Dữ liệu · Mốc: v0.1 · Trạng thái: Nháp (đã có mã B38, chờ nhóm duyệt)

## Mục tiêu
Cùng một IOC từ nhiều nguồn chỉ là một object trong OpenCTI, với danh sách nguồn đã báo nó.

## Bối cảnh
OpenCTI tự gộp object có cùng ID STIX. Vì vậy chỉ cần: (1) chuẩn hóa giá trị trước khi tạo ID;
(2) dùng ID "xác định" (deterministic) — cùng giá trị luôn ra cùng ID.

## Thiết kế (B38, `core/phonghoa_core/dedup.py`)
- Mỗi lần một nguồn báo một IOC là một `Sighting`: IOC đã chuẩn hóa, tên nguồn, độ tin cậy (0–1), first_seen, last_seen, URL tham chiếu, TLP.
- `merge()` gom các Sighting theo IOC. Một nguồn báo cùng IOC nhiều lần thì vẫn tính là một nguồn. Kết quả xếp theo (loại, giá trị) nên chạy lại cho ra cùng thứ tự.
- Mỗi IOC sau khi gộp thành một Indicator STIX 2.1:
  - `id` = `indicator--uuid5(namespace STIX, {"pattern": ...})`, theo cùng cách `pycti.Indicator.generate_id`. [CẦN KIỂM] chạy đối chiếu trực tiếp với pycti trên lab.
  - `external_references`: mỗi nguồn một mục, gồm tên nguồn, URL và first/last seen của nguồn đó. URL có đuôi `#<ID Indicator>`, `external_id` = ID Indicator: OpenCTI gộp các tham chiếu trùng URL, nên dùng chung URL feed sẽ làm mốc của IOC này đè IOC khác.
  - `valid_from` = `created` = first_seen sớm nhất; `modified` = `x_phonghoa_last_seen` = last_seen muộn nhất. Không dùng giờ chạy, nên chạy lại ra object y hệt.
  - `confidence` = công thức F04 với độ nguội bằng 0: 100 × R trung bình × (1 − e^(−0,7 × số nguồn)). Độ nguội được tính lúc tra cứu, không tính lúc gộp.
  - TLP là mức chặt nhất trong các nguồn (CLEAR < GREEN < AMBER < RED). Nhãn lạ bị từ chối để không hạ mức chia sẻ.
- Scheduler bỏ IOC thuộc allowlist mặc định trước khi xuất.
- ID observable (SCO) của connector MST/VSEC giữ nguyên, không đổi ID đã sinh.
- Tin tức MST/VSEC không góp vào Indicator gộp: SOURCE.md của hai nguồn quy định chỉ xuất observable "unverified".

## Tiêu chí chấp nhận
- [x] Mọi connector tự viết gọi `phonghoa_core.normalize()` trước khi tạo object.
- [x] Chạy hai lần liên tiếp: số object không tăng, bundle y hệt (`test_cli_fixture_mode_is_offline_and_idempotent`).
- [x] Thử nghiệm: `EVIL.com.`, `evil[.]com`, `evil.com` qua 3 nguồn giả cho ra 1 object với 3 tham chiếu (`core/tests/test_dedup.py`).
- [x] Tỉ lệ trùng lặp đo được (số bản ghi vào / số object). Scheduler in dòng "Gộp liên nguồn: X bản ghi vào -> Y Indicator". Chạy live 19/12/2026: 796 / 790 ≈ 1,008. Feodo và CERT-FR chưa trùng IOC nào; 6 bản ghi trùng nằm giữa các sự kiện CERT-FR.

## Task
1. [x] Test bước tạo ID STIX (không gọi mạng): `core/tests/test_dedup.py`. Tái hiện thuật toán pycti, không import pycti vì CI không cài.
2. [x] Thử nghiệm 3 nguồn giả: `core/tests/test_dedup.py` và `connectors/scheduler/tests/test_scheduler.py`. Không dùng thư mục `connectors/_experiments/dedup/` như dự kiến cũ.
