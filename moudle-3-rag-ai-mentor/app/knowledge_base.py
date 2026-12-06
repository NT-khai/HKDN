"""ChromaDB-backed, user-scoped knowledge retrieval."""

from pathlib import Path
from typing import Any

import chromadb

from . import config
from .llm_client import LLMClient


def split_text(text: str, size: int = 500, overlap: int = 80) -> list[str]:
	if size < 1 or overlap < 0 or overlap >= size:
		raise ValueError("size must be positive and overlap must be in [0, size)")
	text = text.strip()
	if not text:
		return []
	if len(text) <= size:
		return [text]

	chunks: list[str] = []
	start = 0
	while start < len(text):
		end = min(start + size, len(text))
		chunks.append(text[start:end])
		if end == len(text):
			break
		start = end - overlap
	return chunks


class KnowledgeBase:
	def __init__(self, llm: LLMClient, collection: Any = None) -> None:
		self.llm = llm
		if collection is not None:
			self.collection = collection
			return
		client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
		self.collection = client.get_or_create_collection(
			name=f"mentor_kb_{config.LLM_PROVIDER}",
			metadata={"hnsw:space": "cosine"},
		)

	def ingest(self, docs: list[dict[str, Any]]) -> int:
		ids: list[str] = []
		texts: list[str] = []
		metadatas: list[dict[str, Any]] = []
		for document in docs:
			for index, chunk in enumerate(split_text(document["content"])):
				ids.append(f"{document['user_id']}:{document['document_id']}:{index}")
				texts.append(chunk)
				metadatas.append({
					"user_id": document["user_id"],
					"document_id": document["document_id"],
					"title": document["title"],
					"source": document.get("source", document.get("file_name", document["document_id"])),
					"programming_language": document["programming_language"],
					"chunk_index": index,
				})

		if not ids:
			return 0
		self.collection.upsert(
			ids=ids,
			documents=texts,
			embeddings=self.llm.embed(texts),
			metadatas=metadatas,
		)
		return len(ids)

	def retrieve(
		self,
		query: str,
		user_id: str,
		language: str,
		use_user_docs: bool = True,
	) -> list[dict[str, Any]]:
		allowed_users = [{"user_id": "__shared__"}]
		if use_user_docs:
			allowed_users.append({"user_id": user_id})
		result = self.collection.query(
			query_embeddings=self.llm.embed([query]),
			n_results=config.TOP_K,
			where={"$and": [
				{"$or": allowed_users},
				{"programming_language": language},
			]},
			include=["documents", "metadatas", "distances"],
		)
		hits: list[dict[str, Any]] = []
		documents = result.get("documents") or [[]]
		metadatas = result.get("metadatas") or [[]]
		distances = result.get("distances") or [[]]
		for text, metadata, distance in zip(documents[0], metadatas[0], distances[0]):
			if distance <= config.MAX_DISTANCE:
				hits.append({
					"text": text,
					"document_id": metadata["document_id"],
					"title": metadata["title"],
					"source": metadata.get("source", metadata["document_id"]),
					"programming_language": metadata["programming_language"],
					"distance": round(float(distance), 3),
				})
		return hits
