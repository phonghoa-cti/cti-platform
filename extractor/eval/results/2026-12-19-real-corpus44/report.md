# Chạy thật không cần LLM: C1 regex trên corpus 44 báo cáo (B40)

> Nguồn số liệu: **THẬT** — 44 báo cáo thật (22 vi, 22 en) ở `data-corpus/text` (ngoài repo), chưa có nhãn gold nên không có P/R/F1.

- Commit `4448ab7b00fc0a2e47c8ac961fe224b30203bbc6` (dirty=False); corpus sha256 `6243896d0a2e4170…`; Python 3.15.0; 12 CPU.
- Máy đo chạy song song việc khác; thời gian chỉ để so thứ bậc, không phải benchmark chuẩn.

## 1. Tổng hợp

| nhóm | số báo cáo | sha256 khớp manifest | ứng viên IOC | domain | ipv4 | ipv6 | url | email | md5 | sha1 | sha256 | mã ATT&CK viết sẵn | IOC không có trong văn bản | tỉ lệ | đối chiếu C3 loại | đoạn bị gắn cờ/tổng đoạn | báo cáo bị gắn cờ | IOC C3 sẽ cách ly | nguồn số liệu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vi | 22 | 22/22 | 172 | 81 | 20 | 0 | 13 | 3 | 1 | 0 | 54 | 0 | 0/172 | 0.0000 | 0 | 5/1137 | 3 | 1 | THẬT |
| en | 22 | 22/22 | 1131 | 339 | 219 | 0 | 154 | 146 | 82 | 42 | 149 | 440 | 8/1131 | 0.0071 | 8 | 0/1093 | 0 | 0 | THẬT |
| tất cả | 44 | 44/44 | 1303 | 420 | 239 | 0 | 167 | 149 | 83 | 42 | 203 | 440 | 8/1303 | 0.0061 | 8 | 5/2230 | 3 | 1 | THẬT |

## 2. Hiệu năng extractor

| giai đoạn | báo cáo | lượt | p50 ms | p95 ms | max ms | TB ms | báo cáo/giây | nguồn |
|---|---|---|---|---|---|---|---|---|
| C1 trích (regex IOC + mã ATT&CK) | 44 | 5 | 4.01 | 15.69 | 33.64 | 6.69 | 147.5 | THẬT |
| Bản nháp C1 đầy đủ (build_regex_draft: regex + đối chiếu + quét injection) | 44 | 5 | 34.51 | 911.40 | 2803.90 | 222.20 | 4.5 | THẬT |

## 3. IOC regex không định vị được trong văn bản gốc

| báo cáo | loại | giá trị (defang) |
|---|---|---|
| en-02 | url | hxxp://188[.]34[.]188/ |
| en-12 | ipv4 | 1[.]3[.]6[.]1 |
| en-12 | ipv4 | 4[.]1[.]9[.]9 |
| en-12 | ipv4 | 95[.]1[.]2[.]4 |
| en-12 | ipv4 | 1[.]3[.]69[.]65 |
| en-12 | ipv4 | 65[.]65[.]65[.]65 |
| en-13 | domain | ds[.]dit |
| en-13 | domain | message[.]contains |

Chi tiết từng báo cáo: `by_report.md`.
