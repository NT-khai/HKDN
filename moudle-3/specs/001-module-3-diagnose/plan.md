# Kế hoạch kiến trúc — Module 3

**Đặc tả** · [spec.md](spec.md)  
**Contract nháp** · [OpenAPI](contracts/diagnose.openapi.yaml)  
**Mục tiêu bàn giao** · Một dịch vụ AI độc lập với BE, cung cấp hướng dẫn ba cấp cho các lỗi có bằng chứng trong request, từ lỗi cú pháp đến lỗi lúc chạy và sai logic, đồng thời hỗ trợ RAG tri thức chung.

## Constitution Check

BE tiếp tục sở hữu phiên và định danh. Các quyết định thay đổi Contract 2 đi qua Clarify. Mỗi kết luận sử dụng bằng chứng có nguồn, khớp phạm vi và cập nhật mức trợ giúp theo từng request. Fixture, các ca suy giảm và đo chất lượng được truy vết trong task.

## 1. Kiến trúc và trách nhiệm

API tích hợp hiện chạy qua `app.api:app` trong `moudle-3`. API và CLI dùng chung `app/diagnosis.py` để áp quy tắc hướng dẫn và `app/ai.py` để gọi provider bằng API key. Bốn tầng dưới đây mô tả ranh giới kiến trúc, gồm các adapter phân tích tĩnh và RAG sẽ được bổ sung.

```mermaid
flowchart LR
    BE["Module 2"] --> API["API · FastAPI"]
    API --> APP["Application · DiagnoseCode"]
    APP --> DOMAIN["Domain · Evidence, LevelPolicy"]
    APP --> AST["Infrastructure · Python AST"]
    APP --> RAG["Infrastructure · ChromaDB"]
    APP --> LLM["Infrastructure · Gemini API"]
    APP -->|Kết quả đã kiểm tra| API
    API -->|HTTP response| BE
```

| Tầng | Thành phần dự kiến | Trách nhiệm và điểm kiểm |
| --- | --- | --- |
| API | `app/api/diagnose.py`, `app/api/schemas.py` | Nhận `POST /internal/v1/ai/diagnose`, xác thực hợp đồng, gắn correlation ID, ánh xạ HTTP. Router gọi một use case và dùng schema output bốn trường. |
| Application | `app/diagnosis.py` | Chuẩn bị dữ liệu để gọi model, áp chính sách cấp hướng dẫn và tạo response. Analyzer và retriever sẽ được bổ sung theo task. |
| Domain | `app/domain/evidence.py`, `app/domain/pedagogy.py` | Kiểu bằng chứng, phạm vi nguồn, quy tắc định vị lỗi và quy tắc riêng cho từng cấp. Thử nghiệm bằng đối tượng Python thuần. |
| Infrastructure | `app/ai.py` và các adapter phân tích, truy xuất | `app/ai.py` đọc `.env`, gọi Gemini API và giới hạn thời gian chờ. Adapter parse tĩnh và truy vấn vector thuộc các task tiếp theo. |

Module 2 sở hữu danh tính, phiên, lịch sử, file gốc và metadata tài liệu. Module 3 sở hữu việc phân tích snippet, nguồn trích, embedding và chỉ mục vector. Luồng ingest/delete dùng use case riêng để lỗi hoặc tải lớn ở ingest ít ảnh hưởng diagnose.

## 2. Luồng diagnose

1. **API.** Validate input theo Contract 2. Giữ lỗi validation riêng với lỗi provider. Ưu tiên dữ liệu đã chuẩn hóa từ BE và lấy `request_id` để liên kết log.
2. **Bằng chứng.** Tạo `Evidence` có ID, nguồn, tệp và dòng nếu xác định được. `absolute_line = line_offset + snippet_line - 1`. Dùng AST và quy tắc cục bộ để xác nhận off-by-one đơn giản. Khi AST không đọc được, dùng log/diagnostics và đưa ra giả thuyết phù hợp với dữ liệu.
3. **RAG.** Dùng câu hỏi, tên lỗi, ngôn ngữ và symbol làm query. Tra collection chung. Khi mở rộng kho cá nhân, yêu cầu danh tính từ BE và áp bộ lọc `user_id` trước truy xuất. RAG thiếu hoặc lỗi thì giữ kết quả phân tích code và log.
4. **Sinh hướng dẫn.** `app/diagnosis.py` đọc [runtime-policy.json](runtime-policy.json) và đưa quy tắc cùng danh sách bước của cấp đã chọn vào system instruction. `generateContent` của Gemini API nhận schema yêu cầu một phần tử `steps` cho mỗi bước. Level 1–2 bỏ lịch sử khỏi ngữ cảnh. Level 3 có thêm `suggested_code` có thể là `null`. Module 3 kiểm tra các bước và ghép nội dung Gemini với tiêu đề từ cấu hình vào `answer` của Contract 2.
5. **Kiểm tra kết quả.** Kiểm tra ID, cấp độ, vị trí và phạm vi bản sửa. Lọc các phần lịch sử, câu trả lời và trích dẫn làm lộ lời giải ở Level 1–2. Khi bằng chứng không đủ, dùng phản hồi kiểm tra có giới hạn. Tạo references từ metadata truy xuất thay vì lấy URL do model sinh.
6. **Trả kết quả.** REST đồng bộ. Trả `level`, `answer`, `suggested_code`, `references` hoặc lỗi có mã. Ghi `request_id`, stage, latency và mã lỗi. Đưa timeout tới BE trước 25 giây theo ngân sách 23 giây đề xuất, dùng monotonic deadline và giới hạn từng truy vấn theo thời gian còn lại.

## 3. Luồng lập chỉ mục tài liệu

PoC đưa một mẫu tri thức chung vào ChromaDB. Ở giai đoạn tiếp theo, endpoint ingest/delete nội bộ tiếp nhận yêu cầu đã được BE kiểm quyền. Dùng PyMuPDF hoặc python-docx để trích nội dung, chia theo trang/tiêu đề, rồi embedding cùng phiên bản với query. Lưu `document_id`, scope, định danh, vị trí nguồn và phiên bản embedding. ID chunk xác định theo tài liệu, phiên bản và vị trí để ingest lại không tạo bản sao. Khi cập nhật, giữ phiên bản đang phục vụ đến khi phiên bản mới sẵn sàng. Khôi phục trạng thái bằng đối soát theo tài liệu và phiên bản sau timeout.

## 4. Mô hình dữ liệu và lựa chọn kỹ thuật

| Kiểu | Ý nghĩa |
| --- | --- |
| DiagnoseRequest | UUID, level, code, ngữ cảnh lỗi và cờ RAG. Payload BE là dữ liệu đầu vào; giữ các trường API tại biên. |
| Evidence | Nguồn `code`, `diagnostic` hoặc `terminal`, ID nội bộ, vị trí và mô tả đối chiếu. |
| KnowledgeChunk | ID, nội dung, phạm vi, nguồn, vị trí và phiên bản embedding. |
| MentorDraft | Hướng dẫn, ID bằng chứng, ID nguồn, tùy chọn bản sửa. Qua quy tắc cấp độ trước khi chuyển sang response public. |
| DiagnoseResponse | Bốn trường Contract 2. BE quản lý phiên và ánh xạ sang Contract 1. |

PoC hiện dùng Python 3.12, FastAPI/Pydantic và Gemini API theo cấu hình `.env`. Chọn code điều phối trực tiếp để kiểm thử bằng stub. Phân tích tĩnh, model cục bộ theo SRS và ChromaDB là các phần mở rộng. Giữ embedding sau adapter và chọn model sau khi có baseline trên máy demo.

## 5. Kiểm thử và điểm rà soát

- Dùng fixture BE và OpenAPI để kiểm tra format, giá trị thiếu, case sai payload và ánh xạ HTTP ngay khi chưa có model.
- Dùng stub để kiểm deadline, lọc history và cấu trúc output. Dùng provider AI thật sau khi cấu hình key để đo chất lượng và độ trễ, rồi test thêm truy xuất và nguồn khi nối ChromaDB.
- Đối soát SRS và file BE thật qua bước Clarify trước khi chốt schema. Giữ trạng thái giả định của các trường bổ sung trong tài liệu đến khi hai nhóm thống nhất.
- Đánh giá sản phẩm theo [tasks.md](tasks.md). Các smoke test trên tài liệu và JSON chưa đo được chất lượng inference hay tính đúng của API chạy thật.
