# AI Coding Mentor — Module 3

PoC hiện đọc JSON lỗi và tạo hướng dẫn mẫu cho ca Python `IndexError` ở Level 2.

## 1. Clone repo

Trên Windows x64, mở PowerShell ở thư mục em muốn tải dự án về. Máy cần có Git và kết nối mạng cho lần cài đầu tiên.

```powershell
git clone https://github.com/NT-khai/HKDN.git
cd HKDN
```

## 2. Setup

Chạy lệnh sau trong thư mục `HKDN`. Script tự chuẩn bị Python, `.venv` và Spec Kit, kể cả khi Python chưa có trên `PATH`.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

## 3. Chạy PoC

Khi setup báo `Ready`, chạy lệnh sau với file mẫu [repon.json](repon.json) có sẵn trong repo.

```powershell
.\.venv\Scripts\python.exe .\main.py
```

`main.py` tự đọc `repon.json` và lưu kết quả vào `output/<request_id>.json`. Mở file trong thư mục `output` để xem hướng dẫn.

## Dùng Spec Kit

Repo đã khởi tạo Spec Kit. Mở `HKDN` trong VS Code và gõ `$speckit-analyze` trong chat **Codex** để thử rà tài liệu. [Lệnh và prompt Spec Kit](doc/MODULE_3_AI_RAG.md#lệnh-và-prompt-cho-poc-module-3)
