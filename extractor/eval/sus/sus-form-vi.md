# Phiếu khảo sát SUS — nền tảng Phong Hỏa

SUS (System Usability Scale, John Brooke, 1986) là bảng 10 câu đo mức dễ dùng của một hệ thống. Bản tiếng Việt
dưới đây do nhóm tự dịch, chưa qua kiểm định dịch thuật [CẦN KIỂM].

**Cách điền:** sau khi dùng thử hệ thống theo kịch bản, đánh dấu mức đồng ý cho từng câu. Trả lời theo cảm nhận
đầu tiên, không bỏ trống câu nào; nếu phân vân, chọn 3.

Thang: 1 = Hoàn toàn không đồng ý · 2 = Không đồng ý · 3 = Trung lập · 4 = Đồng ý · 5 = Hoàn toàn đồng ý

| Câu | Nội dung | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| q1 | Tôi nghĩ mình sẽ muốn dùng hệ thống này thường xuyên. | ☐ | ☐ | ☐ | ☐ | ☐ |
| q2 | Tôi thấy hệ thống phức tạp một cách không cần thiết. | ☐ | ☐ | ☐ | ☐ | ☐ |
| q3 | Tôi thấy hệ thống dễ sử dụng. | ☐ | ☐ | ☐ | ☐ | ☐ |
| q4 | Tôi nghĩ mình cần người hỗ trợ kỹ thuật mới dùng được hệ thống này. | ☐ | ☐ | ☐ | ☐ | ☐ |
| q5 | Tôi thấy các chức năng của hệ thống được kết nối với nhau tốt. | ☐ | ☐ | ☐ | ☐ | ☐ |
| q6 | Tôi thấy hệ thống có quá nhiều chỗ thiếu nhất quán. | ☐ | ☐ | ☐ | ☐ | ☐ |
| q7 | Tôi nghĩ hầu hết mọi người sẽ học cách dùng hệ thống này rất nhanh. | ☐ | ☐ | ☐ | ☐ | ☐ |
| q8 | Tôi thấy hệ thống rất rườm rà, khó thao tác. | ☐ | ☐ | ☐ | ☐ | ☐ |
| q9 | Tôi cảm thấy rất tự tin khi dùng hệ thống. | ☐ | ☐ | ☐ | ☐ | ☐ |
| q10 | Tôi phải học nhiều thứ trước khi có thể bắt đầu dùng hệ thống này. | ☐ | ☐ | ☐ | ☐ | ☐ |

Người trả lời (mã ẩn danh, ví dụ `r01`): ________ · Vai trò (sinh viên ATTT / giảng viên / khác): ________

## Nhập kết quả và tính điểm

Chép mỗi phiếu thành một dòng trong `responses-template.csv` (cột `respondent,q1,...,q10`, giá trị 1–5), rồi chạy:

```powershell
python extractor/eval/sus.py --responses extractor/eval/sus/responses.csv
```

Cách tính (chuẩn SUS): câu lẻ lấy điểm − 1, câu chẵn lấy 5 − điểm, cộng 10 câu rồi nhân 2,5 → thang 0–100.
Không ghi tên thật vào CSV.
