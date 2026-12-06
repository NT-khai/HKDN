# Module 3

## 1. Clone và setup

Chạy trong PowerShell với Git và Python 3.12.

```powershell
git clone https://github.com/NT-khai/HKDN.git
cd HKDN\moudle-3
python -m venv .venv
.\.venv\Scripts\Activate.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

Nếu PowerShell chặn kích hoạt, chạy `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` rồi chạy lại dòng `Activate.ps1`.

## 2. Cấu hình Gemini

Tạo key trong [Google AI Studio](https://aistudio.google.com/api-keys) rồi điền vào dòng `GEMINI_API_KEY=` trong `.env`.

```powershell
if (!(Test-Path -LiteralPath .\.env)) { Copy-Item .\.env.example .\.env }
notepad .\.env
```

## 3. Chạy `main.py` và đọc kết quả

Từ `moudle-3`, chạy ca mặc định bằng `.\.venv\Scripts\python.exe .\main.py` hoặc chọn một JSON trong [`test-data/requests/`](test-data/requests/).

```powershell
$inputFile = ".\test-data\requests\type-and-logic-errors.level-3.json"
$outputFile = .\.venv\Scripts\python.exe .\main.py $inputFile

if ($LASTEXITCODE -eq 0) {
    $outputFile
    $result = Get-Content -LiteralPath $outputFile -Raw -Encoding UTF8 | ConvertFrom-Json
    $result.answer
    $result.suggested_code
}
```

Kết quả nằm trong `output/<request_id>.json`. Mở lại file này để xem kết quả đã lưu.

## 4. Chạy FastAPI và gửi HTTP

**PowerShell 1** · Từ `moudle-3`, bật API và giữ cửa sổ mở.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.api:app --host 127.0.0.1 --port 8001 --log-level info
```

**PowerShell 2** · Từ `moudle-3`, gửi JSON mẫu.

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8001/internal/v1/health"

$inputFile = ".\test-data\requests\async-order-mapping.level-2.json"
$body = [System.IO.File]::ReadAllBytes((Resolve-Path -LiteralPath $inputFile).Path)

$result = Invoke-RestMethod `
    -Uri "http://127.0.0.1:8001/internal/v1/ai/diagnose" `
    -Method Post `
    -ContentType "application/json; charset=utf-8" `
    -Body $body

$result.answer
$result.suggested_code
```

Ca `asyncio` dùng Level 2 nên `suggested_code` là `null`. Để thử bản sửa ở Level 3, đổi `$inputFile` thành `".\test-data\requests\type-and-logic-errors.level-3.json"` rồi chạy lại khối lệnh. Dùng `$result | ConvertTo-Json -Depth 5` để xem toàn bộ phản hồi.

## 5. Xem log và lỗi khi gọi Gemini

- **`main.py`** · Xem dòng `Lỗi:` trong PowerShell nếu chạy thất bại.
- **HTTP** · Xem mã trạng thái trong cửa sổ Uvicorn. Xem chi tiết lỗi từ request thất bại bằng `$Error[0].ErrorDetails.Message` ngay trong cửa sổ gửi request.
- **`400`** · Kiểm tra JSON đầu vào. **`502`** · Đọc thông báo để kiểm tra key, model, quota hoặc phản hồi Gemini. **`504`** · Gemini phản hồi quá thời gian chờ.
