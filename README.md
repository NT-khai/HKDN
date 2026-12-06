# AI Coding Mentor — Module 3

PoC đọc JSON lỗi Python và tạo hướng dẫn Level 2 cho `KeyError` và ca vòng lặp `IndexError` trong file mẫu.

## 1. Clone repo

Mở PowerShell trên máy đã có Git và Python 3.12. Lần setup đầu tiên cần mạng.

```powershell
git clone https://github.com/NT-khai/HKDN.git
cd HKDN
```

## 2. Tạo `.venv`

```powershell
python --version
python -m venv .venv
```

Nếu `python` trỏ đến phiên bản khác, chạy `py -3.12 -m venv .venv` khi máy có Python Launcher.

## 3. Kích hoạt `.venv`

```powershell
.\.venv\Scripts\Activate.ps1
```

Khi kích hoạt thành công, PowerShell hiện `(.venv)`. Nếu PowerShell chặn script, chạy `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` rồi kích hoạt lại. Thiết lập này chỉ áp dụng cho phiên PowerShell hiện tại.

## 4. Setup Spec Kit

Chạy lệnh sau để cài Specify CLI vào `.venv`.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

## 5. Chạy PoC

Khi setup báo `Ready`, chạy lệnh sau với file mẫu [repon.json](repon.json) có sẵn trong repo.

```powershell
python .\main.py
```

`main.py` tự đọc `repon.json` và lưu kết quả vào `output/<request_id>.json`. Mở file trong thư mục `output` để xem hướng dẫn.

## Dùng Spec Kit

Repo đã khởi tạo Spec Kit. Mở `HKDN` trong VS Code và gõ `$speckit-analyze` trong chat **Codex** để thử rà tài liệu. [Lệnh và prompt Spec Kit](doc/MODULE_3_AI_RAG.md#lệnh-và-prompt-cho-poc-module-3)
