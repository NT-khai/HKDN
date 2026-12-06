"""Exercise the real Contract 2 HTTP endpoint using a supplied JSON request file."""

import argparse
import json
from pathlib import Path
import secrets
import sys

from dotenv import load_dotenv
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")
if str(PROJECT_ROOT) not in sys.path:
	sys.path.insert(0, str(PROJECT_ROOT))

from app import config
from app.main import app


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument(
		"request_json",
		type=Path,
		nargs="?",
		default=PROJECT_ROOT / "data" / "contract_request.example.json",
	)
	args = parser.parse_args()
	with args.request_json.open(encoding="utf-8") as request_file:
		payload = json.load(request_file)

	# This temporary key only authenticates the in-process test client.
	config.AI_SERVICE_API_KEY = secrets.token_urlsafe(32)
	with TestClient(app) as client:
		response = client.post(
			"/internal/v1/ai/diagnose",
			json=payload,
			headers={"X-Internal-API-Key": config.AI_SERVICE_API_KEY},
		)
	print(f"HTTP {response.status_code}")
	print(json.dumps(response.json(), ensure_ascii=False, indent=2))
	response.raise_for_status()
	if response.json().get("status") != "success":
		raise SystemExit("The AI service returned an error status; inspect the JSON response.")


if __name__ == "__main__":
	main()