# Hướng dẫn hiểu, chạy và kiểm thử dự án AI Coding Mentor

Tài liệu này dành cho thành viên trong nhóm, người tích hợp Backend (BE) và người mới cần hiểu Module 3 AI & RAG Engine đang làm gì, nhận dữ liệu ở đâu, xử lý như thế nào và trả kết quả về đâu.

## 1. Tóm tắt dự án

Đây là **Module 3 — AI & RAG Engine**, một HTTP microservice viết bằng Python/FastAPI. Nó nhận một request JSON theo Contract 2 từ Module 2 Backend, đọc code và thông tin lỗi trong JSON, phân tích tĩnh code Python bằng AST, tìm tài liệu phù hợp trong ChromaDB, gọi Ollama hoặc OpenAI để tạo câu trả lời, rồi trả một response JSON về cho Backend.

Module 3 không tự mở VS Code, không tự tìm file trên máy người dùng, không tự phát hiện lỗi khi không có request, không thực thi code người dùng và không tự ghi đè file. Nó chỉ xử lý dữ liệu Backend gửi tới endpoint.

## 2. Phạm vi và ranh giới giữa các nhóm

### Module 2 — Backend Orchestrator

Theo SRS Backend v4.0, Backend chịu trách nhiệm giao tiếp với Client/VS Code, xác thực người dùng, quản lý session, dựng Contract 2 và gọi AI. Backend cần gửi `user_id` đã xác thực để Module 3 có thể giới hạn phạm vi tài liệu RAG.

### Module 3 — AI & RAG Engine trong workspace này

Module 3 triển khai endpoint nội bộ `POST /internal/v1/ai/diagnose`, phân tích dữ liệu JSON nhận được, truy xuất ChromaDB, gọi LLM và trả response theo Contract 2. Service xác thực kết nối Backend bằng header `X-Internal-API-Key`.

### Những phần không có trong workspace hiện tại

Repo này không chứa source code Module 2. Vì vậy các endpoint Backend như `POST /api/v1/debug/analyze`, session management, user-document CRUD và admin knowledge API không được triển khai hoặc kiểm chứng ở đây. Collection Postman trong repo chỉ kiểm thử endpoint Module 3 đang tồn tại; không được hiểu là đã kiểm thử toàn bộ hệ thống BE–AI.

## 3. Sơ đồ luồng xử lý

```mermaid
sequenceDiagram
    participant U as VS Code / Client
    participant BE as Module 2 Backend
    participant AI as Module 3 FastAPI :8001
    participant AST as Python AST Analyzer
    participant DB as ChromaDB
    participant LLM as Ollama hoặc OpenAI

    U->>BE: Gửi code, lỗi và yêu cầu người dùng
    BE->>BE: Xác thực user, tạo session/request context
    BE->>AI: POST Contract 2 JSON + X-Internal-API-Key
    AI->>AI: Kiểm tra API key, JSON và giới hạn 100 KB
    AI->>AST: Phân tích code_snippet nếu language là Python
    AST-->>AI: Syntax, hàm, biến, phép chia, truy cập chỉ số
    AI->>DB: Truy vấn theo user_id + language + tài liệu shared
    DB-->>AI: Các đoạn tài liệu phù hợp (references)
    AI->>LLM: Gửi dữ liệu request, AST và references
    LLM-->>AI: JSON gồm error_type, answer, suggested_code
    AI->>AI: Guardrail theo hint_level và ý định sửa
    AI-->>BE: Contract 2 response JSON
    BE-->>U: Hiển thị giải thích; xin xác nhận trước khi áp dụng code
```

## 4. Request đi vào service ở đâu?

Endpoint được khai báo tại [app/main.py](app/main.py):

```text
POST http://<AI_HOST>:8001/internal/v1/ai/diagnose
Header: X-Internal-API-Key: <shared-secret>
Content-Type: application/json
Body: JSON Contract 2 do Backend gửi
```

Trong code, FastAPI nhận body, kiểm tra header API key và chuyển JSON thành `AIDiagnoseRequest` trong [app/schemas.py](app/schemas.py). Payload lớn hơn 100 KB bị từ chối. Trường không thuộc schema cũng bị từ chối để phát hiện sai contract.

Các trường chính:

| Trường | Ai cung cấp / mục đích |
| --- | --- |
| `request_id`, `session_id` | Backend tạo để nối request và session trong log/response. |
| `user_id` | Backend gửi sau khi xác thực người dùng; dùng để cô lập truy xuất tài liệu riêng. |
| `use_user_docs` | Cho biết có được truy xuất tài liệu riêng của user hay chỉ tài liệu dùng chung. |
| `message` | Yêu cầu người dùng, ví dụ chỉ gợi ý hay yêu cầu trả code sửa. |
| `code_snippet` | Đoạn code thực tế Backend lấy từ Client và gửi vào AI. |
| `line_offset` | Số dòng trước đoạn code để quy đổi dòng cục bộ sang dòng trong file. |
| `language`, `hint_level` | Ngôn ngữ và mức sư phạm mà Backend/Client chọn. |
| `parsed_error`, `raw_diagnostics`, `terminal_log` | Lỗi và diagnostics mà Client/Backend thu thập được. |
| `execution_trace` | Trạng thái biến/trace nếu phía Client hoặc Backend có dữ liệu. |
| `conversation_history` | Một phần hội thoại trước để giữ ngữ cảnh. |

### JSON nào là dữ liệu thật, JSON nào là file mẫu?

- Khi tích hợp thật, **Backend POST JSON trực tiếp qua HTTP** tới endpoint trên. Module 3 không đọc request đó từ file.
- [data/contract_request.example.json](data/contract_request.example.json) là file mẫu được tạo trong repo để thử Contract 2. Nó không phải dữ liệu tự động lấy từ Backend.
- [scripts/send_contract_request.py](scripts/send_contract_request.py) là HTTP client tiện ích: đọc JSON từ đường dẫn được truyền vào và POST JSON ấy lên service. Khi dùng file mẫu thì đó là dữ liệu test; khi Backend chạy thật thì Backend phải tự gửi payload của nó.
- [postman/AI_Coding_Mentor_Module3.postman_collection.json](postman/AI_Coding_Mentor_Module3.postman_collection.json) chứa một số body mẫu để chạy thử trong Postman. Body Postman cũng không tự lấy dữ liệu từ Backend.

Muốn xác nhận BE đang tích hợp thật, cần chạy Module 2 và kiểm tra log/network của BE cho thấy nó gọi đúng URL, gửi đủ Contract 2 và dùng shared key đúng. Chỉ chạy file JSON mẫu chưa chứng minh Backend đã kết nối.

## 5. AI xử lý request như thế nào?

Luồng chính được điều phối trong [app/rag_engine.py](app/rag_engine.py).

### Bước 1: Phân tích cú pháp tĩnh AST

Nếu `language` là `python` hoặc `py`, [app/code_analyzer.py](app/code_analyzer.py) gọi `ast.parse` trên chính `code_snippet` trong request. Nó không chạy code. Hiện tại analyzer trích xuất tên hàm, tên biến, lỗi cú pháp và một số thao tác có rủi ro như phép chia hoặc truy cập chỉ số list.

Ví dụ `range(len(arr) + 1)` cộng với `arr[i]` được đưa vào LLM như dấu hiệu cần kiểm tra. AST không thể tự biết list lúc chạy rỗng hay giá trị `i` tại thời điểm crash; điều đó cần `parsed_error`, `terminal_log` hoặc `execution_trace` do Backend gửi. AST hiện chỉ triển khai cho Python; ngôn ngữ khác không được phân tích AST trong phiên bản này.

`line_offset` được cộng vào dòng của thao tác tìm thấy để giúp lời giải thích liên hệ với dòng trong file gốc. Backend cần thống nhất ý nghĩa offset: trong code hiện tại, `line_offset` là số dòng cần cộng vào số dòng cục bộ.

### Bước 2: Tạo truy vấn RAG

Engine ghép nội dung `message`, `parsed_error`, `terminal_log`, `code_snippet` và kết quả thao tác rủi ro thành câu truy vấn. `execution_trace`, diagnostics và lịch sử hội thoại được đưa vào ngữ cảnh LLM; chúng cũng không được thực thi.

### Bước 3: Tìm tài liệu trong ChromaDB

[app/knowledge_base.py](app/knowledge_base.py) tạo embedding cho truy vấn bằng embedding model đã cấu hình rồi hỏi ChromaDB tại `CHROMA_PERSIST_DIR`.

Bộ lọc luôn giới hạn theo `programming_language`. Nếu `use_user_docs` là `true`, bộ lọc lấy tài liệu có `user_id` bằng user trong request **hoặc** `user_id` bằng `__shared__`. Nếu `false`, chỉ lấy tài liệu `__shared__`. Do vậy tài liệu có `user_id` của người khác không được truy xuất.

Nguồn tài liệu ban đầu là [data/knowledge_data.json](data/knowledge_data.json). [scripts/ingest.py](scripts/ingest.py) chia nội dung thành chunks, tạo embedding và upsert vào ChromaDB. `chroma_db_store/` là database được tạo trên ổ D; nó không phải model LLM và không phải code người dùng.

RAG là cách tìm các đoạn tri thức liên quan để đưa vào ngữ cảnh. RAG không huấn luyện lại model và không tự biến mọi file trong repo thành tri thức. Muốn thêm tri thức, phải thêm tài liệu hợp lệ vào nguồn ingest rồi chạy ingest.

### Bước 4: LLM lập chẩn đoán

[app/llm_client.py](app/llm_client.py) gửi prompt và nội dung request/RAG tới model:

- `LLM_PROVIDER=ollama`: gửi HTTP tới Ollama, model chat và embedding được chọn trong `.env`.
- `LLM_PROVIDER=openai`: gọi OpenAI API; cần `OPENAI_API_KEY` hợp lệ.

LLM được yêu cầu trả JSON nội bộ gồm `error_type`, `answer`, `suggested_code`. Nó dựa trên nội dung Backend gửi, kết quả AST và references được truy xuất. LLM có thể suy luận sai; hệ thống hiện chưa tự chạy test trên code sửa để xác minh tính đúng đắn.

### Bước 5: Guardrail và response

[app/guardrails.py](app/guardrails.py) kiểm tra nội dung phản hồi và quyết định có giữ `suggested_code` không:

- Level 1 và Level 2: luôn xóa code sửa hoàn chỉnh.
- Level 3: chỉ giữ code khi message được nhận diện là yêu cầu sửa rõ ràng.
- Nếu chỉ yêu cầu gợi ý/giải thích, code sửa bị xóa.

Hiện việc nhận diện ý định dựa trên một số cụm từ trong message. Để tích hợp ổn định hơn giữa hai nhóm, nên cân nhắc bổ sung trường boolean tường minh như `wants_code_fix` vào Contract 2 ở cả BE và AI thay vì chỉ dựa vào cách diễn đạt tự nhiên.

AI trả response JSON về cho caller; caller thường là Backend. Response có `request_id`, `session_id`, `status`, `level`, `answer`, `suggested_code`, `references`, `error`. `suggested_code` là **đề xuất**. Module 3 không ghi nội dung này vào file; Backend/Client cần hiển thị và xin xác nhận trước khi áp dụng.

## 6. Các file quan trọng

| File | Vai trò |
| --- | --- |
| [app/main.py](app/main.py) | FastAPI app, health endpoint và Contract 2 endpoint. |
| [app/schemas.py](app/schemas.py) | Kiểm tra cấu trúc request/response. |
| [app/internal_auth.py](app/internal_auth.py) | Kiểm tra shared API key Backend gửi. |
| [app/request_limits.py](app/request_limits.py) | Giới hạn body request 100 KB. |
| [app/rag_engine.py](app/rag_engine.py) | Điều phối AST, RAG, prompt, LLM và response. |
| [app/code_analyzer.py](app/code_analyzer.py) | Phân tích tĩnh Python AST; không thực thi code. |
| [app/knowledge_base.py](app/knowledge_base.py) | Chunk, ingest và truy vấn Chroma có filter user. |
| [app/llm_client.py](app/llm_client.py) | Adapter gọi Ollama hoặc OpenAI. |
| [app/guardrails.py](app/guardrails.py) | Giới hạn code sửa theo level và ý định. |
| [data/knowledge_data.json](data/knowledge_data.json) | Tài liệu tri thức seed để ingest/test. |
| [data/contract_request.example.json](data/contract_request.example.json) | JSON mẫu Contract 2; chỉ là fixture kiểm thử. |
| [scripts/ingest.py](scripts/ingest.py) | Nạp tài liệu vào ChromaDB. |
| [scripts/send_contract_request.py](scripts/send_contract_request.py) | POST file JSON tới service qua HTTP. |
| [scripts/test_contract_request.py](scripts/test_contract_request.py) | Test HTTP trong process, dùng engine/RAG thật theo cấu hình. |
| [postman/AI_Coding_Mentor_Module3.postman_collection.json](postman/AI_Coding_Mentor_Module3.postman_collection.json) | Collection kiểm thử endpoints Module 3. |
| `.env` | Cấu hình riêng trên máy; không commit. Dùng `.env.example` làm mẫu. |

## 7. Chuẩn bị môi trường trên Windows

Tất cả lệnh dưới đây giả định workspace ở `D:\RAG_AI_MENTOR` và môi trường Python nằm ở `D:\RAG_AI_MENTOR\.venv`.

### Kiểm tra Python và dependencies

Mở CMD:

```cmd
cd /d D:\RAG_AI_MENTOR
.venv\Scripts\python.exe --version
.venv\Scripts\python.exe -m pip check
```

Cài dependencies vào môi trường ảo ở ổ D nếu cần:

```cmd
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Không dùng `pip` toàn hệ thống nếu muốn tránh cài nhầm sang Python khác. Nếu cần tải model Ollama, model được Ollama quản lý riêng; cài đặt/chuyển thư mục model phụ thuộc cấu hình Ollama trên máy.

### Chuẩn bị LLM

Kiểm tra Ollama và model:

```cmd
ollama list
```

`.env` cần tối thiểu cấu hình provider, Ollama URL, tên model chat/embedding, đường dẫn Chroma và `AI_SERVICE_API_KEY`. Tham khảo `.env.example`. Nếu dùng OpenAI thì cấu hình provider là `openai` và có API key hợp lệ. Không đưa API key vào file JSON hoặc Postman export được chia sẻ.

### Tạo shared key local

Module 2 và Module 3 phải dùng cùng giá trị `AI_SERVICE_API_KEY`. Tạo giá trị ngẫu nhiên trên máy:

```cmd
.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
```

Lưu giá trị vào `.env` trên ổ D và cấu hình cùng secret ở Backend. Không commit `.env`. Với production, giữ endpoint trong private network, dùng TLS giữa service và xoay key định kỳ.

## 8. Chạy service và gửi request qua HTTP

### Bước 1: Nạp tri thức vào ChromaDB

Chỉ cần làm lần đầu hoặc sau khi thay đổi `knowledge_data.json`:

```cmd
cd /d D:\RAG_AI_MENTOR
.venv\Scripts\python.exe scripts\ingest.py
```

Script gọi embedding model và upsert chunks vào `chroma_db_store`. Nó không gửi code snippet của request vào vector database.

### Bước 2: Khởi chạy Module 3

Mở CMD thứ nhất:

```cmd
cd /d D:\RAG_AI_MENTOR
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Giữ cửa sổ này mở. `127.0.0.1` chỉ cho máy local truy cập. Khi BE ở máy khác/container, cần bind/network/proxy phù hợp và không mở service công khai trực tiếp.

Kiểm tra health trên browser hoặc Postman:

```text
GET http://127.0.0.1:8001/internal/v1/health
```

Xem schema tương tác:

```text
http://127.0.0.1:8001/docs
```

### Bước 3: Gửi Contract 2 JSON mẫu qua HTTP

Mở CMD thứ hai. `send_contract_request.py` đọc secret từ `.env`, đọc JSON từ file và POST tới server đang chạy:

```cmd
cd /d D:\RAG_AI_MENTOR
.venv\Scripts\python.exe scripts\send_contract_request.py data\contract_request.example.json
```

Kết quả mong đợi là `HTTP 200`, `status: success`, `level: Level 3`, có nội dung `answer`, `suggested_code` và references. Đây là HTTP tới server local thật, nhưng body vẫn là file mẫu trong repo, chưa phải body do Module 2 gửi.

Để gửi payload khác, tạo JSON theo Contract 2 rồi truyền đường dẫn file:

```cmd
.venv\Scripts\python.exe scripts\send_contract_request.py D:\duong-dan\request-tu-backend.json
```

Không thêm trường không có trong schema; ví dụ phải dùng `code_snippet`, không dùng tên cũ `source_code` hoặc `code`.

## 9. Kiểm thử bằng Postman

1. Chạy server ở port 8001 như mục trên.
2. Trong Postman chọn **Import** và mở `postman/AI_Coding_Mentor_Module3.postman_collection.json`.
3. Đặt biến collection `aiEngineUrl` thành `http://127.0.0.1:8001`.
4. Đặt `internalApiKey` bằng giá trị `AI_SERVICE_API_KEY` trong `.env`.
5. Chạy `AI Engine health` trước.
6. Chạy request Level 1, Level 2, Level 3 rồi kiểm tra response trong tab **Body** và assertion trong tab **Test Results**.
7. Chạy request sai key; kết quả mong đợi là HTTP 401.

Collection hiện chỉ kiểm tra API Module 3. Nó không kiểm tra `baseUrl:8000`, Contract 1 hay endpoints session/document/admin của Module 2 vì các API đó không có source trong repo này.

## 10. Chạy test tự động

```cmd
cd /d D:\RAG_AI_MENTOR
.venv\Scripts\python.exe -m pytest -q
```

Test tự động kiểm tra schema Contract 2, endpoint, API key, giới hạn payload, filter user/shared, guardrail và luồng engine bằng mock ở một số lớp. Bài gửi JSON mẫu bằng `send_contract_request.py` mới gọi LLM/Chroma thật; kết quả có thể khác nhau theo model và dữ liệu trong `.env`.

## 11. Đọc response và chẩn đoán sự cố

| Kết quả | Cách hiểu |
| --- | --- |
| HTTP 200 + `status: success` | Request được xử lý qua retrieval/LLM thành công. |
| HTTP 200 + `status: error` | Engine trả fallback vì LLM hoặc Chroma lỗi; xem log server để biết lý do. Đây không phải chẩn đoán LLM thành công. |
| HTTP 401 | `X-Internal-API-Key` thiếu hoặc không khớp. |
| HTTP 503 | Chưa cấu hình `AI_SERVICE_API_KEY` cho service. |
| HTTP 413 | Body lớn hơn 100 KB. |
| HTTP 422 | JSON sai schema, thiếu trường bắt buộc, hint level sai hoặc có trường lạ. |
| HTTP 502 | Lỗi không xử lý được ở endpoint; xem log cửa sổ Uvicorn. |
| `references` rỗng | Không tìm được tài liệu phù hợp trong phạm vi `user_id`/language hoặc score vượt ngưỡng. Kiểm tra đã ingest chưa và metadata user có khớp không. |
| `suggested_code` là null | Hành vi đúng với Level 1/2, hoặc message không được nhận diện là yêu cầu sửa rõ ràng. |

`status: success` chỉ nói quá trình tạo response thành công; nó không chứng minh code đã chạy đúng sau khi sửa. Dự án hiện chưa có sandbox thực thi code hay tự động chạy test cho code sửa.

## 12. Phạm vi hiện tại và việc chưa làm

- Có API nội bộ Contract 2 cho Module 3; không có Backend Module 2 trong workspace để xác minh tích hợp thật end-to-end.
- AST chỉ phân tích Python. Các ngôn ngữ khác hiện không được AST analyzer kiểm tra.
- Không có user account/session storage ở Module 3; `session_id` được nhận và trả lại để Backend quản lý.
- Không có API upload/delete tài liệu người dùng hoặc admin; ingest hiện là script tin cậy đọc JSON.
- Dữ liệu seed trong JSON là tài liệu mẫu do nhóm tạo. Muốn dữ liệu riêng thật, quy trình ingest cần nhận metadata/tài liệu đã được Backend phân quyền và gắn đúng `user_id`.
- Phân loại ý định sửa đang dùng từ khóa trong message; nên bổ sung boolean tường minh trong contract nếu hai nhóm muốn hành vi không phụ thuộc cách viết câu.
- Code sửa là nội dung do LLM đề xuất, chưa được execute/test tự động và không được ghi lên file người dùng.
- API key chung chỉ là xác thực service cơ bản; triển khai thật vẫn cần private networking, TLS, quản lý/rotate secret và rate limiting.

## 13. Cách trình bày ngắn gọn với nhóm

“Module 2 xác thực người dùng và gửi Contract 2 JSON đến endpoint nội bộ của Module 3. AI nhận code và diagnostics trong request, phân tích Python AST mà không thực thi code, truy xuất tài liệu Chroma theo user và ngôn ngữ, gửi toàn bộ ngữ cảnh cho Ollama/OpenAI rồi trả `answer`, `suggested_code` và `references` theo contract. Guardrail chỉ cho trả code đề xuất khi Level 3 và người dùng yêu cầu sửa. Module 3 không tự lấy code từ máy, không tự lưu code vào Chroma và không tự ghi đè file. File JSON trong repo là payload mẫu để kiểm thử; dữ liệu thật đến qua HTTP từ Backend.”
