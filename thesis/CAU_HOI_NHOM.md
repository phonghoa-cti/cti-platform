# Câu hỏi và quyết định chờ nhóm (không đưa vào quyển nộp)

Tệp gom các mục "Câu hỏi cho nhóm" ở cuối bốn bản thảo chương cũ và các marker mang tính quyết định nội bộ đã gỡ khỏi thân bài. Khi nhóm chốt một mục, sửa thân bài tương ứng rồi xóa mục khỏi tệp này.

## 1. Hình thức quyển

1. Mẫu quyển của trường: tên đề tài, tên thành viên, giảng viên hướng dẫn, trang bìa, quy định độ dài, cách đánh số bảng/hình ở phần Mở đầu và Kết luận (hiện dùng 0.x và KL.x).
2. Xác nhận cấu trúc Mở đầu + 4 chương + Kết luận theo khung đồ án (Ch1 lý thuyết, Ch2 khảo sát, Ch3 thiết kế, Ch4 triển khai và thực nghiệm).
3. Quy định khai báo sử dụng công cụ AI và nội dung `docs/ai-log/` (Phụ lục D).
4. Rà lại các URL và cập nhật ngày truy cập (đa số đang ghi 27/11/2026).
5. Dựng hoặc chụp các hình đánh dấu `[HÌNH: ...]`; ghi rõ hình là sơ đồ thiết kế hay minh chứng triển khai, không dùng ảnh mockup làm ảnh triển khai.

## 2. Nguồn và số liệu bối cảnh

6. R02 không mở được nội dung trang NCA (chỉ thấy tiêu đề), trong khi lượt rà soát trước ghi đã đối chiếu. Mở lại trang, lưu bản chụp làm bằng chứng cho các số 552.000, 52,30%, 5.300 đơn vị.
7. R02 không xác minh được DOI của TTPXHunter. Kiểm lại DOI 10.1145/3696427.
8. Đọc toàn văn bốn công trình ở Bảng 2.3 (Chương 2), bổ sung mô tả dữ liệu của khóa luận Twente.
9. Chọn và bổ sung ít nhất hai TIP thương mại có tài liệu chính thức cho mục 2.1.4, hoặc bỏ đoạn này.

## 3. Phạm vi và chính sách (marker cũ đã gỡ khỏi thân bài)

10. Ngưỡng M3 (micro-F1 IOC ≥ 0,85, TTP ≥ 0,65), M6 (100.000 IOC, p95 < 1 giây, 7 ngày) và phạm vi bộ test M5: nhóm và giảng viên xác nhận trước khi khóa dữ liệu đánh giá.
11. Phiên bản ATT&CK cho corpus chính và quy tắc chấm parent/sub-technique.
12. Phạm vi người nhận của từng nguồn; xử lý TLP:GREEN khi dùng nhà cung cấp LLM; chính sách mặc định khi thiếu hoặc sai nhãn TLP (đề xuất: từ chối mặc định cho luồng ra ngoài).
13. Feed IOC: đã có Feodo Tracker, CERT-FR, IPsum (không cần khóa) và ThreatFox (đã có khóa, chỉ dùng trong lab). Còn: duyệt mức Admiralty C và mức 5 của IPsum, có đưa dải IP máy quét nghiên cứu vào allowlist không; duyệt điều khoản URLhaus hoặc đăng ký khóa OTX để đủ ≥5 feed IOC; hỏi abuse.ch về quyền phát lại IOC.
14. Quyền thu thập, lưu và chia sẻ nội dung MST và VSEC; robots/quota; lịch chạy live.
15. Đã chốt: R là trung bình độ tin cậy các nguồn, Feodo và CERT-FR mức B, ngưỡng xuất mặc định 60 (chỉnh 20–100), làm giàu VT ≥ 3 / AbuseIPDB ≥ 75 tính một nguồn mức C. Còn: tiêu chuẩn nhận diện nguồn trùng xuất xứ, cơ chế phạt báo nhầm.
16. Đã chốt: corpus 44 bài (22 vi, 22 en), rubric, cách tính micro/macro, AnnoCTR cho TTP tiếng Anh, giữ 5 bài tiếng Việt không có IOC để gán TTP, commit nhãn gold không kèm văn bản. Còn: kiểm quyền lưu văn bản của từng nguồn (bản sao 44 bài đang giữ cục bộ); chia việc gán nhãn hai người và phân xử; chọn LLM cục bộ (tên, phiên bản) cho C2–C4; quyền gửi dữ liệu lên cloud.
17. Mô hình doanh nghiệp giả định, danh sách tài sản được phép dùng trong demo, người có quyền duyệt.

## 4. Trợ lý MCP/Telegram và mở rộng F18–F22

18. Revision đặc tả MCP mà SDK `mcp` 1.30.0 hỗ trợ, đối chiếu với revision 2025-11-25 nêu ở Chương 1.
19. Có tích hợp Hermes Agent upstream hay giữ bot Python riêng; nếu giữ, đổi cách gọi "Hermes" trong quyển cho khớp.
20. Telegram: chat ID, user ID, reviewer, nhóm kín; service credential chỉ đọc cho OpenCTI; danh sách công cụ bị tắt.
21. F22: nơi lưu hash đầu chuỗi ngoài hệ thống; thư viện sinh PDF cho F21; mô hình đa tenant. (Đã chốt: xuất F07 chặn khi không ghi được nhật ký.)
22. Duyệt đặc tả F18–F22 và ADR 0018 (đang ở trạng thái đề xuất).

## 5. Thực nghiệm và minh chứng

23. Số đo hiện có chạy trên máy phát triển (Windows 11, i5-12450H, RAM 48 GB, mục 4.1.1). Còn: số đo trên máy lab Ubuntu i3/16 GB nếu dùng máy này cho demo.
24. Chạy lại Phụ lục A trên máy Ubuntu sạch; bổ sung cấu hình connector CISA KEV dùng trên lab vào `deploy/demo` hoặc ghi rõ nguồn.
25. Nhập bundle đã duyệt vào OpenCTI qua ImportFileStix, kiểm marking, định danh, quan hệ và nhập lặp.
26. Khảo sát SUS: chọn 3–5 người tham gia, kịch bản và lịch; xác nhận bản dịch phiếu SUS tiếng Việt.
27. Chọn biến thể C3 làm cấu hình chính: có lọc theo vai trò IOC (dễ bị lệnh chèn "coi là an toàn" lợi dụng: 5/10 với model xấu nhất) hay không lọc (1/10). Quyết định cùng kết quả LLM thật.
28. Đăng ký khóa API làm giàu (VirusTotal, AbuseIPDB, Shodan, IPinfo) và kiểm điều khoản, hạn mức VirusTotal bản miễn phí trước khi chạy thật.
29. Kiểm luật xuất bằng công cụ thật: `suricata -T` và `sigma check` trên máy lab.

## 6. Đã chốt (19/12/2026)

- Tài liệu nội bộ chuyển khỏi danh mục tham khảo sang Phụ lục E, trích bằng mã [En].
- Tập có nhãn công khai: AnnoCTR (CC BY-SA 4.0), chỉ chấm TTP; TRAM chưa dùng vì quyền văn bản chưa rõ.
- Cắt khỏi phạm vi: F12 (Wazuh), F13, F16, F17 và phần còn lại của F18; trình bày ở Hướng phát triển.
- TAXII cho thiết bị phòng thủ do portal tự cung cấp, không dùng TAXII của OpenCTI.
