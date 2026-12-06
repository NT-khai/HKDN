"""Ensure the checked-in Postman collection remains valid and targets real routes."""

import json
from pathlib import Path


def flatten_items(items: list[dict]) -> list[dict]:
	flattened = []
	for item in items:
		if "request" in item:
			flattened.append(item)
		else:
			flattened.extend(flatten_items(item.get("item", [])))
	return flattened


def test_postman_collection_targets_implemented_module_three_routes() -> None:
	collection_path = Path(__file__).resolve().parents[1] / "postman" / "AI_Coding_Mentor_Module3.postman_collection.json"
	collection = json.loads(collection_path.read_text(encoding="utf-8"))

	assert collection["info"]["schema"].endswith("collection/v2.1.0/collection.json")
	requests = flatten_items(collection["item"])
	urls = [item["request"]["url"] for item in requests]

	assert "{{aiEngineUrl}}/internal/v1/health" in urls
	assert urls.count("{{aiEngineUrl}}/internal/v1/ai/diagnose") == 4
	assert all(item["request"]["method"] in {"GET", "POST"} for item in requests)