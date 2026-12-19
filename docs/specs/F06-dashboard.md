# F06 — Dashboard

> Trang tổng quan cho lãnh đạo xem `W01-tong-quan.md`. File này mô tả dashboard tình báo trên portal
> (`/bang-dieu-khien`, API `GET /api/dashboard`) và phần dashboard trong OpenCTI cho analyst.

- Vai: Web & Red team · Mốc: v0.5 · Trạng thái: Nháp (khớp mã ngày 19/12/2026, chờ nhóm duyệt)
- Mã: `portal_api/dashboard.py`, `portal/web/components/dashboard-app.tsx`, sync quan hệ trong
  `connectors/scheduler/opencti_sync.py`. Test: `portal_api/tests/test_dashboard_api.py`,
  `test_dashboard_sync.py`, `portal/web/tests/dashboard.test.tsx`.

## Mục tiêu
1. **Portal (IT, analyst, admin, lãnh đạo):** một trang tóm tắt bằng tiếng Việt: có bao nhiêu IOC, IOC nào mới,
   nguồn nào đang đóng góp, mã độc, nhóm tấn công và kỹ thuật ATT&CK nào đang nổi, CVE nào cần vá trước.
2. **Analyst:** dashboard tùy chỉnh ngay trong OpenCTI (không code) cho việc điều tra sâu.

## Đầu vào / Đầu ra
| | Mô tả |
|---|---|
| Đầu vào IOC | Ảnh chụp JSON của F07 (`F07_EXPORT_SNAPSHOT_PATH`), job `opencti_sync` ghi. Mỗi dòng có thể có `related: [{"kind": "malware"\|"actor"\|"technique", "value", "tlp"}]` |
| Đầu vào CVE | Read model W03 (`CveReadService`), dạng tóm tắt như vai lãnh đạo thấy |
| Đầu ra | `GET /api/dashboard` → `{"iocs": {...} \| null, "cves": {...} \| null}` (chi tiết ở `api-portal.md`) |

## Quy tắc
1. **TLP theo vai.** Mọi IOC đi qua `LookupService` của W02 với vai người hỏi. IT và lãnh đạo chỉ thấy bản ghi,
   nguồn và quan hệ TLP:CLEAR/GREEN; analyst và admin thấy mọi mức. Kết quả nhớ tạm theo mức TLP, tự tính lại
   khi ảnh chụp hoặc kho tài sản đổi.
2. **Không đếm** IOC allowlist hoặc trùng tài sản W04.
3. **Số đếm:** tổng IOC, số IOC mức cao, số IOC mới trong 24 giờ, theo loại (ip, domain, url, hash, email), top
   10 nguồn, dòng thời gian 30 ngày theo ngày thấy lần đầu (giờ Việt Nam).
4. **Quan hệ:** top 5 mã độc, top 5 nhóm tấn công, tối đa 200 kỹ thuật ATT&CK. Chỉ tính IOC còn được thấy trong
   30 ngày gần nhất (theo `last_seen`). Mỗi kỹ thuật cha xếp vào một tactic chính bằng bảng cố định trong
   `dashboard.py`; mã lạ vào cột `other`.
5. **Sync quan hệ (B45).** `opencti_sync` đọc thêm, cho mỗi Indicator: quan hệ `indicates` tới Malware,
   Intrusion-Set, Attack-Pattern; và Attack-Pattern mà Malware/Intrusion-Set đó `uses`. TLP của một quan hệ là
   marking chặt nhất trên cả chuỗi (quan hệ và đối tượng); không có marking TLP thì TLP:RED. Kỹ thuật thiếu
   `x_mitre_id` bị bỏ. Trùng nhau thì giữ TLP thoáng nhất; tối đa 100 mục mỗi loại. Quan hệ hỏng chỉ làm mất
   quan hệ, không làm mất IOC khỏi F07.
6. **Lỗi từng khối.** Nguồn IOC hoặc CVE lỗi thì khối đó là `null`, khối kia vẫn trả. Giao diện ghi "trống không
   có nghĩa là an toàn".
7. **Quyền:** vai `it`, `analyst`, `admin`, `leader`. Vai máy `export` (service token) bị 403. Không nhận tham số.

## Tiêu chí chấp nhận
- [x] API và trang `/bang-dieu-khien` (kèm `/bang-dieu-khien/mau` dữ liệu giả lập), có test hai phía (B43).
- [x] IT và lãnh đạo không thấy AMBER/RED, có test riêng cho từng vai (B43).
- [x] Sync ghi `related`; dashboard chạy trên ảnh chụp do sync tạo từ fixture GraphQL có đủ ba khối mã độc, nhóm
      tấn công, heatmap (B45, `test_dashboard_sync.py`).
- [x] Tiếng Việt mặc định, có nút chuyển tiếng Anh; biểu đồ có `aria-label` và bảng ẩn cho trình đọc màn hình.
- [ ] Chạy trên dữ liệu thật của lab: cần nguồn trong OpenCTI có quan hệ `indicates` (xem rủi ro).
- [ ] Dashboard OpenCTI cho analyst được xuất cấu hình và lưu trong `deploy/opencti-dashboards/`.
- [ ] Trang tải < 2 giây với 100.000 IOC [CẦN KIỂM].

## Rủi ro và câu hỏi còn mở
- Các nguồn hiện có (IPsum, Feodo, CERT-FR) chỉ tạo Indicator, không tạo Malware hay quan hệ, nên trên dữ liệu
  lab hiện tại ba khối vẫn trống cho tới khi có nguồn hoặc analyst tạo quan hệ trong OpenCTI.
- Câu truy vấn GraphQL quan hệ khớp schema OpenCTI 6 (`stixCoreRelationships` trên Indicator, `x_mitre_id` trên
  AttackPattern) nhưng chưa chạy trên lab thật [CẦN KIỂM].
- Quan hệ đọc lồng trong từng Indicator, mỗi tầng tối đa 50; kho lớn có thể làm sync chậm.
- Heatmap hiện mã kỹ thuật, chưa có tên tiếng Việt; kỹ thuật thuộc nhiều tactic chỉ hiện một cột.

## Ghi chú học tập
Trước khi code, vẽ phác 3 màn hình trên giấy hoặc Excalidraw, chụp đưa vào devlog — làm bằng chứng thiết kế cho chương 3.
