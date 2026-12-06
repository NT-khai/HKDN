# Chạy thử ca PoC

Contract 2 nháp nằm ở [OpenAPI](contracts/diagnose.openapi.yaml). Các ca [IndexError](../../test-data/requests/index-error.level-2.json) và [asyncio](../../test-data/requests/async-order-mapping.level-2.json) nằm trong `test-data/requests/`. Khi tích hợp, lưu thêm các fixture Backend đã xác nhận vào thư mục này.

## Chạy JSON trực tiếp

Cài dependency và điền `GEMINI_API_KEY` trong `.env` theo [README](../../README.md). Chạy lệnh dưới đây từ `moudle-3` để dùng ca mặc định [`test-data/requests/repon.json`](../../test-data/requests/repon.json).

```powershell
.\.venv\Scripts\python.exe .\main.py
```

Khi Gemini trả kết quả hợp lệ, file mới nằm trong `output/<request_id>.json`. Với Level 2, trường `answer` chứa các bước **Dấu hiệu**, **Nguyên nhân**, **Cách xác nhận** theo [cấu hình quy trình](runtime-policy.json). Có thể chạy `main.py` kèm đường dẫn để thử fixture `IndexError`.

## Kiểm thử API Module 3

1. Chạy setup theo [README](../../README.md), rồi khởi động API từ `moudle-3`.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.api:app --host 127.0.0.1 --port 8001
```

2. Ở cửa sổ PowerShell thứ hai, cũng tại `moudle-3`, gửi JSON mẫu.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8001/internal/v1/health'
$body = [System.IO.File]::ReadAllBytes((Resolve-Path -LiteralPath '.\test-data\requests\repon.json').Path)
$result = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8001/internal/v1/ai/diagnose' -ContentType 'application/json; charset=utf-8' -Body $body
$result.answer
```

3. Kỳ vọng HTTP 200, tiếng Việt hiển thị đúng dấu, `level` khớp yêu cầu và `suggested_code` là `null` khi yêu cầu Level 2. Dùng `$result | ConvertTo-Json -Depth 5` để xem toàn bộ JSON. Để thử `IndexError`, dùng `test-data/requests/index-error.level-2.json`. Thử cả ba cấp với request ID riêng.
4. Gửi payload sai để kiểm `400 INVALID_PAYLOAD`. Khi thiếu key hoặc provider lỗi, API trả `502 AI_ENGINE_UNAVAILABLE`. Khi AI quá thời gian cho phép, API trả `504 AI_TIMEOUT`. Kiểm thử RAG và nối BE thật theo các task còn lại.
