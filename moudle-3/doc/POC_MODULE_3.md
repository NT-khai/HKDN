# PoC Module 3 — Hướng dẫn gỡ lỗi bằng Gemini

**Mục tiêu.** Kiểm chứng Module 3 có thể nhận JSON lỗi theo cấu trúc Backend, phân tích bằng Gemini và trả hướng dẫn theo cấp gợi ý.

## Luồng demo

```text
JSON mẫu Backend → main.py hoặc HTTP → Module 3 → Gemini → JSON hướng dẫn
```

Module 3 đọc quy tắc từ `runtime-policy.json` trong đặc tả Spec Kit. Level 1 gợi mở để người học tự tìm lỗi. Level 2 giải thích nguyên nhân và cách xác nhận. Level 3 có thể đề xuất bản sửa và cách kiểm chứng.

## Kết quả đã quan sát

Với [ca thống kê đơn hàng ở Level 3](../test-data/requests/type-and-logic-errors.level-3.json), Gemini phát hiện hai vấn đề trong cùng một request:

- `TypeError` ở dòng 34 do cộng chuỗi `amount` vào biến số nguyên `total`.
- Hàm đếm tất cả đơn hàng, dù yêu cầu chỉ đếm đơn có trạng thái `paid`.

Gemini đề xuất chuyển `amount` sang số nguyên và chỉ tăng biến đếm với đơn `paid`. Với dữ liệu mẫu, kết quả mong đợi là `total = 150` và `paid_count = 2`.

## Chạy lại

Từ thư mục `moudle-3`, sau khi cấu hình `GEMINI_API_KEY`:

```powershell
.\.venv\Scripts\python.exe .\main.py .\test-data\requests\type-and-logic-errors.level-3.json
```

`main.py` lưu JSON vào `output/<request_id>.json`. Để demo qua HTTP, gửi cùng file đến `POST /internal/v1/ai/diagnose` theo [README](../README.md). Kết quả chạy trên xác nhận luồng PoC riêng của Module 3. Việc kết nối Backend và Extension cần kiểm thử riêng.
