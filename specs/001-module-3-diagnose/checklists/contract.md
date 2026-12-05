# Checklist rà Contract 2 trước tích hợp

Đối chiếu [SRS BE §4.2](../../../doc/SRS_Backend_Orchestrator_Module2_Nhom3.3_v4.0.docx), OpenAPI nháp và file chính thức khi BE bàn giao.

- [x] CHK101 · Đặc tả đề cập kiểu request, UUID, enum cấp độ và điều kiện có code hoặc câu hỏi.
- [x] CHK102 · Có quy ước tọa độ, trường thay thế khi thiếu và cách xử lý file hoặc dòng mâu thuẫn.
- [x] CHK103 · Có response thành công, lỗi HTTP, điều kiện dùng nguồn và giới hạn timeout.
- [x] CHK104 · Đã định nghĩa nguyên tắc hạ cấp, phạm vi tài liệu cá nhân và fallback khi RAG lỗi.
- [ ] CHK105 · Đối chiếu schema thực tế của BE cho `relative_path`, diagnostics, history, trường nullable và nội dung trace.
- [ ] CHK106 · Hai nhóm xác nhận mã lỗi, ánh xạ timeout, trường references và cách xác thực dịch vụ.
