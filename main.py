"""Read a PoC diagnosis request and save its guidance JSON under output/."""

import argparse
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


def save_response(request_file):
    request = json.loads(request_file.read_text(encoding="utf-8-sig"))
    if not isinstance(request, dict):
        raise ValueError("File đầu vào phải chứa một JSON object.")

    request_id = validate_uuid(request.get("request_id"), "request_id")
    session_id = validate_uuid(request.get("session_id"), "session_id")
    fixture = json.loads(FIXTURE_REQUEST.read_text(encoding="utf-8"))
    fixture.update(request_id=request_id, session_id=session_id)
    if request != fixture:
        raise ValueError("PoC hiện xử lý ca IndexError Level 2 trong file mẫu.")

    response = json.loads(EXPECTED_RESPONSE.read_text(encoding="utf-8"))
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
