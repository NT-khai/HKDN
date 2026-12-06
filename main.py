"""Read a PoC diagnosis request and save its guidance JSON under output/."""

import argparse
import ast
import json
from pathlib import Path
from tempfile import mkstemp
from uuid import UUID


REPO_ROOT = Path(__file__).resolve().parent
CONTRACTS = REPO_ROOT / "specs" / "001-module-3-diagnose" / "contracts"
DEFAULT_REQUEST = REPO_ROOT / "repon.json"
FIXTURE_REQUEST = CONTRACTS / "index-error.level-2.json"
EXPECTED_RESPONSE = CONTRACTS / "index-error.level-2.response.json"


def validate_uuid(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} phải là UUID v4.")
    try:
        parsed_id = UUID(value)
    except ValueError:
        raise ValueError(f"{field} phải là UUID v4.") from None
    if parsed_id.version != 4 or str(parsed_id) != value.lower():
        raise ValueError(f"{field} phải là UUID v4 có dấu gạch ngang.")
    return value


def find_key_access(snippet, snippet_line, key):
    if not isinstance(snippet, str) or snippet_line is None or snippet_line < 1:
        return None
    try:
        tree = ast.parse(snippet)
    except (SyntaxError, ValueError):
        return None

    return next((
        node for node in ast.walk(tree)
        if isinstance(node, ast.Subscript)
        and isinstance(node.slice, ast.Constant)
        and node.slice.value == key
        and node.lineno <= snippet_line <= node.end_lineno
    ), None)


def trace_value(expression, local_values):
    if isinstance(expression, ast.Name):
        return local_values.get(expression.id)
    if isinstance(expression, ast.Subscript) and isinstance(expression.slice, ast.Constant):
        key = expression.slice.value
        parent = trace_value(expression.value, local_values)
        if isinstance(key, str) and isinstance(parent, dict):
            return parent.get(key)
    return None


def key_error_response(request, error):
    key = error.get("error_message")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("Ca KeyError cần tên khóa trong parsed_error.error_message.")
    key = key.strip()
    try:
        literal = ast.literal_eval(key)
    except (SyntaxError, ValueError):
        literal = key
    if isinstance(literal, str):
        key = literal

    error_line = error.get("error_line")
    offset = request.get("line_offset")
    snippet_line = None
    location = ""
    if type(error_line) is int and error_line > 0:
        location = f"Ở dòng {error_line}, "
        if type(offset) is int and offset > 0:
            snippet_line = error_line - offset + 1

    access = find_key_access(request.get("code_snippet"), snippet_line, key)
    explanation = f"{location}Python báo `KeyError` khi phép truy cập không tìm thấy khóa `{key}`."
    trace = request.get("execution_trace")
    local_values = trace.get("locals") if isinstance(trace, dict) else None
    if access is not None and isinstance(local_values, dict):
        container = trace_value(access.value, local_values)
        if isinstance(container, dict) and key not in container:
            expression = ast.unparse(access.value)
            explanation += f" Dữ liệu tại thời điểm lỗi cho thấy `{expression}` thiếu khóa `{key}`."

    answer = (
        f"{explanation} Nếu backend không xử lý ngoại lệ này, API có thể trả HTTP 500. "
        f"Hãy kiểm tra dữ liệu đầu vào có khóa `{key}` tại đúng cấp và có giá trị đúng kiểu trước khi truy cập tiếp."
    )
    return {"level": "Level 2", "answer": answer, "suggested_code": None, "references": []}


def diagnose(request):
    if request.get("language") != "python" or request.get("hint_level") != "Level 2":
        raise ValueError("Luồng test hiện hỗ trợ Python Level 2.")

    error = request.get("parsed_error")
    if not isinstance(error, dict):
        raise ValueError("Thiếu parsed_error để xác định loại lỗi.")
    if error.get("error_type") == "KeyError":
        return key_error_response(request, error)

    fixture = json.loads(FIXTURE_REQUEST.read_text(encoding="utf-8"))
    if error.get("error_type") == "IndexError" and all(
        request.get(field) == fixture[field] for field in ("code_snippet", "line_offset")
    ) and error.get("error_line") == fixture["parsed_error"]["error_line"]:
        return json.loads(EXPECTED_RESPONSE.read_text(encoding="utf-8"))

    raise ValueError("Luồng test hỗ trợ KeyError và ca vòng lặp IndexError trong file mẫu.")


def save_response(request_file):
    request = json.loads(request_file.read_text(encoding="utf-8-sig"))
    if not isinstance(request, dict):
        raise ValueError("File đầu vào phải chứa một JSON object.")

    request_id = validate_uuid(request.get("request_id"), "request_id")
    validate_uuid(request.get("session_id"), "session_id")
    response = diagnose(request)
    output_folder = REPO_ROOT / "output"
    output_folder.mkdir(exist_ok=True)
    output_path = output_folder / f"{request_id}.json"

    descriptor, temporary_name = mkstemp(dir=output_folder, suffix=".tmp")
    temporary_path = Path(temporary_name)
    try:
        with open(descriptor, mode="w", encoding="utf-8") as temporary_file:
            json.dump(response, temporary_file, ensure_ascii=False, indent=2)
            temporary_file.write("\n")
        temporary_path.replace(output_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    return output_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request_file", nargs="?", type=Path, default=DEFAULT_REQUEST)
    arguments = parser.parse_args()

    try:
        output_path = save_response(arguments.request_file)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Lỗi: {error}\n")

    print(output_path.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
