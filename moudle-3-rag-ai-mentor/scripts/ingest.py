"""Load data/knowledge_data.json into the configured Chroma collection."""

import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
	sys.path.insert(0, str(PROJECT_ROOT))

from app.knowledge_base import KnowledgeBase
from app.llm_client import LLMClient


def main() -> None:
	data_path = PROJECT_ROOT / "data" / "knowledge_data.json"
	with data_path.open(encoding="utf-8") as data_file:
		documents = json.load(data_file)
	if not isinstance(documents, list):
		raise ValueError("knowledge_data.json must contain a JSON array")
	count = KnowledgeBase(LLMClient()).ingest(documents)
	print(f"Đã ingest {count} knowledge chunks từ {len(documents)} tài liệu.")


if __name__ == "__main__":
	main()
