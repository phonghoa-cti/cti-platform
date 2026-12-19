# Chạy thật không cần LLM: C1 regex trên corpus 44 báo cáo (B40)

> Nguồn số liệu: **THẬT** — 44 báo cáo thật (22 vi, 22 en) ở `data-corpus/text` (ngoài repo), chưa có nhãn gold nên không có P/R/F1.

- Commit `67554c3c44a3535eb5afac0c454b88e131cc5ee6` (dirty=False); corpus sha256 `6243896d0a2e4170…`; Python 3.15.0; 12 CPU.
- Máy đo chạy song song việc khác; thời gian chỉ để so thứ bậc, không phải benchmark chuẩn.

## 1. Tổng hợp

| nhóm | số báo cáo | sha256 khớp manifest | ứng viên IOC | domain | ipv4 | ipv6 | url | email | md5 | sha1 | sha256 | mã ATT&CK viết sẵn | IOC không có trong văn bản | tỉ lệ | đối chiếu C3 loại | đoạn bị gắn cờ/tổng đoạn | báo cáo bị gắn cờ | IOC C3 sẽ cách ly | nguồn số liệu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vi | 22 | 22/22 | 172 | 81 | 20 | 0 | 13 | 3 | 1 | 0 | 54 | 0 | 0/172 | 0.0000 | 0 | 5/1137 | 3 | 0 | THẬT |
| en | 22 | 22/22 | 1110 | 324 | 214 | 0 | 153 | 146 | 82 | 42 | 149 | 440 | 0/1110 | 0.0000 | 0 | 0/1093 | 0 | 0 | THẬT |
| tất cả | 44 | 44/44 | 1282 | 405 | 234 | 0 | 166 | 149 | 83 | 42 | 203 | 440 | 0/1282 | 0.0000 | 0 | 5/2230 | 3 | 0 | THẬT |

## 2. Hiệu năng extractor

| giai đoạn | báo cáo | lượt | p50 ms | p95 ms | max ms | TB ms | báo cáo/giây | nguồn |
|---|---|---|---|---|---|---|---|---|
| C1 trích (regex IOC + mã ATT&CK) | 44 | 5 | 5.17 | 20.86 | 42.65 | 8.82 | 111.2 | THẬT |
| Bản nháp C1 đầy đủ (build_regex_draft: regex + đối chiếu + quét injection) | 44 | 5 | 41.80 | 1004.93 | 2820.51 | 232.83 | 4.2 | THẬT |

## 3. IOC regex không định vị được trong văn bản gốc

| báo cáo | loại | giá trị (defang) |
|---|---|---|

Chi tiết từng báo cáo: `by_report.md`.
