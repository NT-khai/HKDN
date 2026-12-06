# Chạy thử ca PoC

Contract 2 nháp nằm ở [OpenAPI](contracts/diagnose.openapi.yaml). Fixture [IndexError](contracts/index-error.level-2.json) lấy từ ví dụ trong tài liệu Module 3. Thay fixture bằng bản BE xác nhận khi tích hợp, giữ riêng các ca hồi quy.

## Chạy JSON trực tiếp

Đặt JSON đầu vào trong [`repon.json`](../../repon.json) ở thư mục gốc repo. Chạy lệnh dưới đây để đọc file đó.

```powershell
.\.venv\Scripts\python.exe .\main.py
```

Kết quả nằm trong `output/<request_id>.json`. Luồng trực tiếp hỗ trợ Python Level 2 cho `KeyError` và ca vòng lặp `IndexError` trong fixture. Có thể chạy `main.py` kèm đường dẫn file để thử fixture `IndexError` mà không cần sửa `repon.json`.

## Kiểm thử sau khi có service Module 3

1. Khởi động service Module 3 theo task setup. Cấu hình endpoint model và một tài liệu tri thức chung. BE hoặc Postman có thể gọi HTTP nội bộ.
2. Ở thư mục gốc repo, gửi fixture Level 2 sau khi service lắng nghe cổng 8001.

```powershell
$body = Get-Content -Raw -Encoding UTF8 -LiteralPath 'specs/001-module-3-diagnose/contracts/index-error.level-2.json'
Invoke-RestMethod -Method Post -Uri 'http://localhost:8001/internal/v1/ai/diagnose' -ContentType 'application/json; charset=utf-8' -Body ([System.Text.Encoding]::UTF8.GetBytes($body))
```

3. Kỳ vọng HTTP 200, `level` đúng Level 2, `answer` giải thích điều kiện ở dòng 22 và truy cập ở dòng 23. `suggested_code` là `null`.
4. Gửi lại cùng ca ở Level 1 và Level 3 với request ID riêng. Kiểm mức gợi mở và bản sửa. Chạy thêm ca có history Level 3 rồi hạ cấp, ca thiếu ngữ cảnh, ca có nguồn RAG và ca retrieval lỗi.
5. Dùng fixture lỗi để kiểm `400`, `502` và `504`. Đo độ trễ trên máy demo rồi xác nhận ánh xạ khi nối BE thật.
