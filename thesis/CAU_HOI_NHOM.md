# Câu hỏi và quyết định chờ nhóm (không đưa vào quyển nộp)

Tệp gom các mục "Câu hỏi cho nhóm" ở cuối bốn bản thảo chương cũ và các marker mang tính quyết định nội bộ đã gỡ khỏi thân bài. Khi nhóm chốt một mục, sửa thân bài tương ứng rồi xóa mục khỏi tệp này.

## 1. Hình thức quyển

1. Mẫu quyển của trường: tên đề tài, tên thành viên, giảng viên hướng dẫn, trang bìa, quy định độ dài, cách đánh số bảng/hình ở phần Mở đầu và Kết luận (hiện dùng 0.x và KL.x).
2. Xác nhận cấu trúc Mở đầu + 4 chương + Kết luận theo khung đồ án (Ch1 lý thuyết, Ch2 khảo sát, Ch3 thiết kế, Ch4 triển khai và thực nghiệm).
3. Quy định khai báo sử dụng công cụ AI và nội dung `docs/ai-log/` (Phụ lục D).
4. Tài liệu nội bộ (B01, ADR, đặc tả, biên bản vận hành) đang nằm trong danh mục tài liệu tham khảo, có ghi "tài liệu nội bộ". Giữ như vậy hay chuyển hết sang Phụ lục E?
5. Rà lại các URL và cập nhật ngày truy cập (đa số đang ghi 27/11/2026).
6. Dựng hoặc chụp các hình đánh dấu `[HÌNH: ...]`; ghi rõ hình là sơ đồ thiết kế hay minh chứng triển khai, không dùng ảnh mockup làm ảnh triển khai.

## 2. Nguồn và số liệu bối cảnh

7. R02 không mở được nội dung trang NCA (chỉ thấy tiêu đề), trong khi lượt rà soát trước ghi đã đối chiếu. Mở lại trang, lưu bản chụp làm bằng chứng cho các số 552.000, 52,30%, 5.300 đơn vị.
8. R02 không xác minh được DOI của TTPXHunter. Kiểm lại DOI 10.1145/3696427.
9. Đọc toàn văn bốn công trình ở Bảng 2.3 (Chương 2), bổ sung mô tả dữ liệu của khóa luận Twente.
10. Chọn và bổ sung ít nhất hai TIP thương mại có tài liệu chính thức cho mục 2.1.4, hoặc bỏ đoạn này.
11. Chọn tập có nhãn công khai (AnnoCTR, TRAM, dữ liệu AZERG) dùng cho phần tiếng Anh và kiểm giấy phép.

## 3. Phạm vi và chính sách (marker cũ đã gỡ khỏi thân bài)

12. Ngưỡng M3 (micro-F1 IOC ≥ 0,85, TTP ≥ 0,65), M6 (100.000 IOC, p95 < 1 giây, 7 ngày) và phạm vi bộ test M5: nhóm và giảng viên xác nhận trước khi khóa dữ liệu đánh giá.
13. Phiên bản ATT&CK cho corpus chính và quy tắc chấm parent/sub-technique.
14. Phạm vi người nhận của từng nguồn; xử lý TLP:GREEN khi dùng nhà cung cấp LLM; chính sách mặc định khi thiếu hoặc sai nhãn TLP (đề xuất: từ chối mặc định cho luồng ra ngoài).
15. Danh sách feed IOC chính thức, điều khoản, API key, quota và chu kỳ cập nhật (liên quan B38).
16. Quyền thu thập, lưu và chia sẻ nội dung MST và VSEC; robots/quota; lịch chạy live.
17. Quy tắc tổng hợp reliability khi nhiều nguồn, tiêu chuẩn nguồn độc lập, thời gian thiếu, ngưỡng xuất, cơ chế phạt báo nhầm.
18. Corpus Việt/Anh, quyền sử dụng, rubric, cách tính macro và xử lý mẫu số 0, quy tắc TTP ngữ nghĩa, provider/model và quyền gửi dữ liệu lên cloud.
19. Mô hình doanh nghiệp giả định, danh sách tài sản được phép dùng trong demo, người có quyền duyệt.

## 4. Trợ lý MCP/Telegram và mở rộng F18–F22

20. Revision đặc tả MCP mà SDK `mcp` 1.30.0 hỗ trợ, đối chiếu với revision 2025-11-25 nêu ở Chương 1.
21. Có tích hợp Hermes Agent upstream hay giữ bot Python riêng; nếu giữ, đổi cách gọi "Hermes" trong quyển cho khớp.
22. Telegram: chat ID, user ID, reviewer, nhóm kín; service credential chỉ đọc cho OpenCTI; danh sách công cụ bị tắt.
23. F22: audit lỗi thì chặn hay cho qua (fail-closed/fail-open); nơi lưu hash đầu chuỗi ngoài hệ thống; thư viện sinh PDF cho F21; mô hình đa tenant.
24. Duyệt đặc tả F18–F22 và ADR 0018 (đang ở trạng thái đề xuất).

## 5. Thực nghiệm và minh chứng

25. Cấu hình phần cứng của máy chạy thực nghiệm cuối; ghi cùng số liệu hiệu năng.
26. Chạy lại Phụ lục A trên máy Ubuntu sạch; bổ sung cấu hình connector CISA KEV dùng trên lab vào `deploy/demo` hoặc ghi rõ nguồn.
27. Nhập bundle đã duyệt vào OpenCTI qua ImportFileStix, kiểm marking, định danh, quan hệ và nhập lặp.
28. Giữ hay bỏ nhánh Wazuh trong kịch bản demo; nếu giữ, chuẩn bị máy ảo theo `deploy/README.md`.
29. Khảo sát SUS: chọn 3–5 người tham gia, kịch bản và lịch.
