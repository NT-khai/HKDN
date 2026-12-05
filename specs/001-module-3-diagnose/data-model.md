# Mô hình dữ liệu Module 3

| Thực thể | Dữ liệu và quy tắc |
| --- | --- |
| DiagnoseRequest | `request_id` và `session_id` là UUID v4. `hint_level` là một trong ba cấp. Ít nhất có câu hỏi hoặc snippet. Chuẩn hóa giá trị thiếu ở tầng API. |
| Evidence | ID nội bộ duy nhất trong request, loại nguồn, đường dẫn và số dòng nếu có, mô tả và mức chắc chắn. Ưu tiên bằng chứng khớp file và nằm trong snippet. |
| Scope | `GLOBAL` hoặc `USER`. Kho cá nhân cần định danh đã xác thực và filter trước truy xuất. Quy tắc áp dụng cho prompt và references. |
| KnowledgeChunk | `chunk_id`, `document_id`, scope, người sở hữu nếu có, văn bản, tài liệu nguồn, vị trí và phiên bản embedding. Khóa index theo tài liệu, phiên bản nội dung và vị trí chunk. |
| MentorDraft | Cấp độ, answer, ID bằng chứng, ID chunk được sử dụng và bản sửa tùy chọn. Chỉ đi ra contract sau khi kiểm tra liên kết ID và chính sách cấp độ. |
| DiagnoseResponse | `level`, `answer`, `suggested_code`, `references`. References được dựng từ metadata đã truy xuất. |
| ErrorResponse | `request_id` có thể `null` nếu request không cung cấp ID hợp lệ, kèm `error.code` và `error.message`. |

Tọa độ tuyệt đối của snippet được dùng khi có `line_offset` 1-based. Dấu hiệu ngoài snippet hoặc lệch file chỉ hỗ trợ giả thuyết. Snippet và log thuộc bộ nhớ xử lý của request. ChromaDB lưu chunk tài liệu. Phiên, danh tính và metadata chính thức của file thuộc BE.
