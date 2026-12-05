# Kế hoạch kiến trúc — Module 3

**Đặc tả** · [spec.md](spec.md)  
**Contract nháp** · [OpenAPI](contracts/diagnose.openapi.yaml)  
**Mục tiêu bàn giao** · Một dịch vụ AI độc lập với BE, đi từ fixture `IndexError` đến hướng dẫn ba cấp và RAG tri thức chung.

## Constitution Check

BE tiếp tục sở hữu phiên và định danh. Các quyết định thay đổi Contract 2 đi qua Clarify. Mỗi kết luận sử dụng bằng chứng có nguồn, khớp phạm vi và cập nhật mức trợ giúp theo từng request. Fixture, các ca suy giảm và đo chất lượng được truy vết trong task.

## 1. Kiến trúc và trách nhiệm

```mermaid
flowchart LR
    BE["Module 2"] --> API["API · FastAPI"]
    API --> APP["Application · DiagnoseCode"]
    APP --> DOMAIN["Domain · Evidence, LevelPolicy"]
    APP --> AST["Infrastructure · Python AST"]
    APP --> RAG["Infrastructure · ChromaDB"]
    APP --> LLM["Infrastructure · Ollama"]
    APP -->|Kết quả đã kiểm tra| API
    API -->|HTTP response| BE
```

| Tầng | Thành phần dự kiến | Trách nhiệm và điểm kiểm |
| --- | --- | --- |
| API | `app/api/diagnose.py`, `app/api/schemas.py` | Nhận `POST /internal/v1/ai/diagnose`, xác thực hợp đồng, gắn correlation ID, ánh xạ HTTP. Router gọi một use case và dùng schema output bốn trường. |
| Application | `app/application/diagnose.py` | Chuẩn hóa dữ liệu, gọi analyzer/retriever/generator, quản lý deadline tổng, xử lý fallback, kiểm tra output và map về contract. |
| Domain | `app/domain/evidence.py`, `app/domain/pedagogy.py` | Kiểu bằng chứng, phạm vi nguồn, quy tắc định vị lỗi và quy tắc riêng cho từng cấp. Thử nghiệm bằng đối tượng Python thuần. |
| Infrastructure | `app/infrastructure/python_ast.py`, `chroma.py`, `ollama.py` | Parse tĩnh, truy vấn vector và gọi model. Inject adapter tại chỗ khởi động service để Application chạy với stub khi test. |

Module 2 sở hữu danh tính, phiên, lịch sử, file gốc và metadata tài liệu. Module 3 sở hữu việc phân tích snippet, nguồn trích, embedding và chỉ mục vector. Luồng ingest/delete dùng use case riêng để lỗi hoặc tải lớn ở ingest ít ảnh hưởng diagnose.

## 2. Luồng diagnose

1. **API.** Validate input theo Contract 2. Giữ lỗi validation riêng với lỗi provider. Ưu tiên dữ liệu đã chuẩn hóa từ BE và lấy `request_id` để liên kết log.
2. **Bằng chứng.** Tạo `Evidence` có ID, nguồn, tệp và dòng nếu xác định được. `absolute_line = line_offset + snippet_line - 1`. Dùng AST và quy tắc cục bộ để xác nhận off-by-one đơn giản. Khi AST không đọc được, dùng log/diagnostics và đưa ra giả thuyết phù hợp với dữ liệu.
3. **RAG.** Dùng câu hỏi, tên lỗi, ngôn ngữ và symbol làm query. Tra collection chung. Khi mở rộng kho cá nhân, yêu cầu danh tính từ BE và áp bộ lọc `user_id` trước truy xuất. RAG thiếu hoặc lỗi thì giữ kết quả phân tích code và log.
4. **Sinh hướng dẫn.** Mỗi lượt thông thường gọi Ollama một lần. Output nội bộ gồm nội dung hướng dẫn, ID bằng chứng, ID nguồn và bản sửa tùy cấp. Tách quy tắc hệ thống khỏi code, log, lịch sử và văn bản RAG trong prompt.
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

Chọn Python 3.12, FastAPI/Pydantic, `ast`, Ollama local và ChromaDB theo SRS. Chọn code điều phối trực tiếp cho PoC để kiểm thử từng bước bằng stub. Giữ embedding sau adapter và chọn model sau khi có baseline trên máy demo. Giới hạn đồng thời riêng cho diagnose và ingest ở giai đoạn tài liệu.

## 5. Kiểm thử và điểm rà soát

- Dùng fixture BE và OpenAPI để kiểm tra format, giá trị thiếu, case sai payload và ánh xạ HTTP ngay khi chưa có model.
- Dùng stub retriever và generator để kiểm deadline, lọc nguồn, lọc history và fallback. Dùng Ollama/Chroma thật để kiểm chất lượng câu trả lời và đo độ trễ trên máy demo.
- Đối soát SRS và file BE thật qua bước Clarify trước khi chốt schema. Giữ trạng thái giả định của các trường bổ sung trong tài liệu đến khi hai nhóm thống nhất.
- Đánh giá sản phẩm theo [tasks.md](tasks.md). Các smoke test trên tài liệu và JSON chưa đo được chất lượng inference hay tính đúng của API chạy thật.
