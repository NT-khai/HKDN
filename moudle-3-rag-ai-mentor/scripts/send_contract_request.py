"""Send a Backend Contract 2 JSON file to the running AI microservice."""

import argparse
import json
import os
from pathlib import Path
import sys

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")
if str(PROJECT_ROOT) not in sys.path:
	sys.path.insert(0, str(PROJECT_ROOT))


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("request_json", type=Path, help="Path to the JSON body sent by Backend")
	parser.add_argument(
		"--url",
		default=os.getenv("AI_SERVICE_URL", "http://127.0.0.1:8001/internal/v1/ai/diagnose"),
	)
	args = parser.parse_args()
	api_key = os.getenv("AI_SERVICE_API_KEY", "")
	if not api_key:
		raise SystemExit("Set AI_SERVICE_API_KEY to the same secret configured for the AI service.")

	with args.request_json.open(encoding="utf-8") as request_file:
		payload = json.load(request_file)
	response = requests.post(
		args.url,
		json=payload,
		headers={"X-Internal-API-Key": api_key},
		timeout=180,
	)
	print(f"HTTP {response.status_code}")
	try:
		print(json.dumps(response.json(), ensure_ascii=False, indent=2))
	except requests.exceptions.JSONDecodeError:
		print(response.text)
	response.raise_for_status()