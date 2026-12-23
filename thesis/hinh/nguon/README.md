# Nguồn hình của quyển

Mỗi tệp ở đây sinh ra một ảnh cùng tên trong `thesis/hinh/`. Sửa hình thì sửa tệp nguồn rồi dựng lại, không vẽ đè lên PNG.

| Nguồn | Dùng cho | Sửa bằng |
|---|---|---|
| `hinh-*.mmd` | Sơ đồ khối, trình tự (Mermaid) | Trình soạn thảo văn bản |
| `hinh-*.svg` | Hình 1.1, 1.3, 1.4, 3.7 (Mermaid không vẽ được bố cục này) | Trình soạn thảo văn bản hoặc Inkscape; giữ `viewBox="0 0 rộng cao"` |
| `ket-qua/hinh-*.txt` | Hình 4.2, 4.3, 4.4, 4.6, 4.7, 4.9, 4.20, 4.21 | Không sửa tay; chạy lại lệnh ở dưới |
| `mermaid.json` | Phông, màu, khoảng cách chung | Trình soạn thảo văn bản |

## Dựng lại ảnh

Cần Python 3.12 trở lên, Node.js và Edge hoặc Chrome. Chạy ở thư mục gốc repo:

```bash
python thesis/hinh/nguon/dung_hinh.py                              # mọi hình, khoảng 8 phút
python thesis/hinh/nguon/dung_hinh.py hinh-3-9-trang-thai-duyet    # một hình
```

Lần đầu `npx` tải mermaid-cli từ npm; sau đó ảnh dựng hoàn toàn trên máy, nội dung hình không gửi đi đâu.
Không dán sơ đồ vào trang vẽ trực tuyến. Không thấy trình duyệt thì đặt biến `TRINH_DUYET` trỏ tới tệp chạy của nó.

Script in cỡ chữ thật khi ảnh đặt vừa khổ A4. Dưới 6,5 pt là khó đọc: bớt chữ hoặc bớt số khối trên một hàng.
Mở ảnh xem lại sau mỗi lần dựng.

## Quy ước vẽ

- Nét liền: đã có trong mã. Nét đứt: dự kiến, chưa nghiệm thu (thêm `:::chua` sau khối, dùng `-.->` cho mũi tên). Khi làm xong một phần, đổi về nét liền và sửa chú thích trong quyển.
- Lớp màu: `loi` xám đậm viền dày, `nhom` trắng, `ngoai` xám nhạt, `nguoi` xanh nhạt (bước do người làm), `tuchoi` viền mờ. Hình phải đọc được khi in đen trắng nên không dùng màu làm dấu hiệu duy nhất.
- Chuỗi `&emsp;` trong tên khung chỉ để đẩy tên khung sang bên, tránh mũi tên đè lên chữ.
- F12 và F13 đã cắt khỏi phạm vi, không vẽ.

## Hình kết quả chạy

`chay_ket_qua.py` chạy lại lệnh thật trên dữ liệu giả lập, bỏ đường dẫn máy rồi ghi `ket-qua/*.txt`. Lệnh đã chạy nằm ở dòng bắt đầu bằng `$` trong từng tệp.

```bash
python thesis/hinh/nguon/chay_ket_qua.py 4-2 4-7     # chọn hình; không ghi gì là chạy hết
python thesis/hinh/nguon/dung_hinh.py hinh-4-2-core-va-tra-cuu hinh-4-7-evaluator
```

Cần cài các tệp `*.lock` như `.github/workflows/ci.yml` và `stix2-validator`. Riêng 4-21 cần `npm ci` trong `portal/web` và chạy khoảng 6 phút; 4-20 và 4-9 mở cổng 127.0.0.1 tạm rồi tự đóng.
Lần chạy hiện có: ngày 23/12/2026, mã `ecb18cd`. Số ca kiểm thử đổi thì sửa cả Hình 4.21 lẫn Bảng 4.13.

## Hình chưa có

Hình 4.16 (bot Telegram thật), 4.17 (giao diện OpenCTI) và 4.22 (F1 của C1–C4, chờ LLM). Chụp xong thì lưu PNG vào `thesis/hinh/` và thay marker `[HÌNH: ...]` trong quyển bằng:

```markdown
![Hình 4.17 — mô tả ngắn](hinh/ten-tep.png)

*Hình 4.17 — Chú thích, ghi rõ ngày chụp và dữ liệu thật hay giả lập.*
```

Trước khi chụp, che token, tài khoản và chat ID. Không để IOC của ThreatFox trong ảnh: điều khoản phát lại chưa rõ.
