# Hướng dẫn gán nhãn bộ dữ liệu (cho người không chuyên)

**Mục đích:** làm "đáp án" (gold) cho 44 báo cáo thật để chấm điểm AI extractor ở chương 4. Máy đã điền sẵn
các ứng viên; việc của bạn là **đọc bài, rồi xác nhận, bỏ hoặc thêm**. Quy tắc chi tiết nằm ở
`extractor/dataset/GUIDELINE.md` và `VAN_HANH/ket_qua/B15.md` mục 4; tệp này chỉ nói cách làm từng bước.

Từ cần biết:
- **IOC**: dấu vết kỹ thuật của vụ tấn công (tên miền, IP, URL, email, mã băm md5/sha1/sha256).
- **TTP**: hành vi tấn công, ghi bằng mã MITRE ATT&CK (ví dụ `T1566.001` = email lừa đảo có tệp đính kèm).
- **Gold**: nhãn cuối cùng đã được người thứ ba phân xử. **Kappa**: con số đo hai người gán có giống nhau không (1 = giống hệt, 0 = như đoán bừa).

## 1. Chia việc 3 người

Gọi ba bạn là **P1, P2, P3**. Mỗi báo cáo do **2 người gán độc lập**, người còn lại **phân xử**.

| Đợt | Báo cáo | Người gán | Phân xử |
|---|---|---|---|
| Thử (làm trước, cả nhóm họp rút kinh nghiệm) | vi-03, vi-10, vi-12, en-17, en-18 | P1 + P2 | P3 |
| Nhóm A | vi-01, vi-05, vi-08, vi-13, vi-16, vi-19, vi-22, en-03, en-06, en-09, en-13, en-15, en-20 | P1 + P2 | P3 |
| Nhóm B | vi-02, vi-06, vi-09, vi-14, vi-17, vi-20, en-01, en-04, en-07, en-10, en-12, en-16, en-21 | P2 + P3 | P1 |
| Nhóm C | vi-04, vi-07, vi-11, vi-15, vi-18, vi-21, en-02, en-05, en-08, en-11, en-14, en-19, en-22 | P3 + P1 | P2 |

Trong mỗi cặp, người đứng trước điền cột `nguoi_1`, người đứng sau điền cột `nguoi_2`.
**Không xem bảng của người kia** cho tới khi cả hai nộp xong.

## 2. Mất bao lâu (ước tính, chưa đo — đo thật ở đợt thử)

| Việc | Mỗi lần | Ghi chú |
|---|---|---|
| Báo cáo tiếng Việt (~1.100 từ, ~8 ứng viên) | 20–30 phút | |
| Báo cáo tiếng Anh (~4.300 từ, ~70 ứng viên) | 40–60 phút | Bảng IOC/ATT&CK trong bài đã được điền sẵn nên xác nhận nhanh |
| Phân xử một báo cáo | 10–15 phút | Chỉ xem các dòng hai người khác nhau |

Mỗi người gán khoảng 29 lượt và phân xử khoảng 15 báo cáo: **~20–22 giờ/người**, tức ~4–5 giờ/tuần trong 5 tuần.
Nếu đợt thử cho thấy báo cáo tiếng Anh vượt 60 phút, báo nhóm để thu hẹp phạm vi (chỉ gán một đoạn cố định của bài dài).

## 3. Người gán làm gì (P1, P2, P3)

1. Nhận từ người điều phối: thư mục bảng `nguoiX/` (mỗi báo cáo một tệp `.csv`) và văn bản `text/<id>.txt`.
2. Mở `.csv` bằng **Google Sheets** (Tệp → Nhập → Tải lên) hoặc **Excel**. Mở văn bản `text/<id>.txt` bên cạnh để đọc.
3. **Đọc toàn bài trước**, rồi đi từng dòng của bảng. Chỉ điền cột của mình (`nguoi_1` hoặc `nguoi_2`):

| Cột `loai` | Ghi một trong các nhãn | Khi nào |
|---|---|---|
| ipv4, ipv6, domain, url, email, md5, sha1, sha256 | `attacker` | hạ tầng/tệp của kẻ tấn công trong vụ việc |
| | `victim` | thuộc nạn nhân |
| | `benign` | hợp pháp: trang tham khảo, DNS công cộng, cisa.gov, email báo cáo… |
| | `khong` | không phải IOC (tên tệp, số phiên bản, máy đọc nhầm) |
| ttp | `co` / `khong` | `co` chỉ khi bài **mô tả hành vi**, không chỉ nêu tên mã |

4. **Thêm dòng** cho IOC hoặc TTP mà máy bỏ sót: điền `doc_id`, `gia_tri` (IOC chép từ bài, hoặc mã `T1059.001`),
   `loai` (có thể để trống), `nguon` = `them`, nhãn của bạn. Với TTP, chép **câu mô tả hành vi** vào `bang_chung`.
5. Dòng TTP có sẵn `bang_chung` là câu chứa mã trong bài. Nếu câu đó chỉ là tên kỹ thuật trong bảng, thay bằng câu
   mô tả hành vi thật (chép nguyên văn từ `text/<id>.txt`). Bỏ trống `bang_chung` thì không thành gold được.
6. Phân vân thì ghi vào `ghi_chu`, không đoán. Cột `ngu_canh` cho xem đoạn quanh IOC (IOC nằm giữa `[[ ]]`).
7. **An toàn:** IOC đã được "vô hiệu hóa" (`evil[.]com`, `hxxp://`). **Không bấm, không mở, không sửa lại** thành link thật.

Lưu ý: máy chỉ gợi ý, có thể sai hoặc thiếu. Không đánh `attacker` hàng loạt; từng dòng phải có căn cứ trong bài.

## 4. Lưu và nộp

- Google Sheets: Tệp → Tải xuống → **CSV**. Excel: Lưu thành → **CSV UTF-8 (Comma delimited)**. Giữ nguyên tên tệp `<id>.csv`.
- Nộp vào thư mục Drive chung của nhóm, đúng ngăn của mình: `gan-nhan/nguoi1/` (ai điền cột `nguoi_1`) hoặc `gan-nhan/nguoi2/`.
- **Không đưa văn bản bài báo hay tệp CSV lên GitHub**: chúng có bản quyền của nguồn. Chỉ tệp gold JSON (không chứa văn bản) mới được cân nhắc commit, khi chủ đồng ý.

## 5. Người điều phối chạy lệnh (máy có repo, thư mục dữ liệu `E:\phonghoa-doan\data-corpus`)

```bash
# 1) Tải báo cáo theo manifest và trích văn bản (chỉ chạy lại khi thêm/sửa nguồn; --network mới gọi Internet)
python extractor/dataset/corpus.py --manifest extractor/dataset/corpus/manifest.csv --data-dir E:/phonghoa-doan/data-corpus --network
# 2) Sinh bảng điền sẵn ứng viên, rồi chép thư mục mau/ thành nguoi1/ và nguoi2/ gửi cho người gán
python extractor/dataset/labeling.py sheets --text-dir E:/phonghoa-doan/data-corpus/text --out E:/phonghoa-doan/data-corpus/gan-nhan/mau
# 3) Khi hai người nộp xong: tính kappa và sinh bảng phân xử (ô hai người trùng đã điền sẵn)
python extractor/dataset/labeling.py kappa --sheets <thu-muc-nguoi1> --sheets-2 <thu-muc-nguoi2> --out E:/phonghoa-doan/data-corpus/gan-nhan/phan-xu --report kappa.json
# 4) Người phân xử điền hết cột phan_xu, rồi tạo gold đúng định dạng gold-pilot-v1
python extractor/dataset/labeling.py gold --sheets E:/phonghoa-doan/data-corpus/gan-nhan/phan-xu --text-dir E:/phonghoa-doan/data-corpus/text --out E:/phonghoa-doan/data-corpus/gold --attack-version <phien-ban-ATT&CK-da-ghim>
```

- Báo cáo bị chặn tải tự động (ví dụ cisa.gov): người điều phối tự mở bằng trình duyệt, lưu `.pdf`/`.html` vào
  `data-corpus/thu-cong/<id>.pdf` rồi chạy lại bước 1 (không cần `--network`).
- Kappa in theo nhóm `tat-ca`, `vi`, `en`; `a` = hai người cùng dương, `b`/`c` = chỉ một người, `d` = cùng âm.
  Cổng đợt thử (B15): Jaccard ≥ 0,80 và kappa ≥ 0,75. Chưa đạt thì họp sửa quy tắc rồi gán lại đợt thử.
- Muốn kiểm hồ sơ 5 báo cáo thử bằng bộ kiểm có sẵn: xuất nhãn từng người bằng
  `gold --column nguoi_1 --annotator-id ann-1` (và `nguoi_2`/`ann-2`), rồi chạy `extractor/dataset/check_gold_pilot.py`.
- Lỗi thường gặp: "cột … còn trống" (chưa gán hết dòng), "không phải UTF-8" (lưu sai kiểu CSV),
  "không tìm thấy … trong văn bản" (IOC thêm tay gõ sai), "bang_chung … không có trong văn bản" (chép lệch câu).

## 6. Bộ công khai AnnoCTR (đánh giá TTP tiếng Anh, không phải tự gán)

AnnoCTR (giấy phép CC BY-SA 4.0) có 120 báo cáo tiếng Anh đã gán kỹ thuật ATT&CK. Lệnh tải và chuyển đổi nằm ở đầu
tệp `extractor/dataset/annoctr.py`; kết quả ở `data-corpus/cong-khai/annoctr-gold/`. AnnoCTR **không gán IOC**,
nên chỉ dùng để chấm TTP. TRAM chưa dùng vì chưa rõ quyền của văn bản báo cáo bên thứ ba trong đó.
