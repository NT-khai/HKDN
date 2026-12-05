# AI Coding Mentor — Module 3

Module 3 nhận yêu cầu từ Backend và tạo hướng dẫn gỡ lỗi theo ba cấp.

## 1. Thiết lập trên Windows x64

Mở PowerShell ở thư mục gốc repo và chạy lệnh dưới đây. Lần đầu cần mạng. Script tự tạo `.tools` và `.venv`, cài Python và Spec Kit, kể cả khi máy chưa có Python trên PATH.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

## 2. Chạy PoC

Khi setup báo `Ready`, giữ [JSON mẫu](repon.json) để thử lần đầu rồi chạy từ thư mục gốc repo.

```powershell
.\.venv\Scripts\python.exe .\main.py
```

`main.py` đọc `repon.json` và lưu kết quả tại `output/<request_id>.json`. PoC hiện trả hướng dẫn mẫu cho ca `IndexError` Level 2.

## Dùng Spec Kit

Kiểm tra cài đặt bằng `.\.venv\Scripts\specify.exe check`. Để rà đặc tả, kế hoạch và task PoC, mở repo trong VS Code rồi gõ `$speckit-analyze` trong chat **Codex**.

- [Kiến trúc Module 3 và quy trình Spec Kit](doc/MODULE_3_AI_RAG.md)
- [Hướng dẫn test PoC](specs/001-module-3-diagnose/quickstart.md) và [task triển khai](specs/001-module-3-diagnose/tasks.md)
