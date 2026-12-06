"""Ollama and OpenAI client integrations."""

from typing import Any

import requests

from . import config


class LLMClient:
	def __init__(self) -> None:
		self.provider = config.LLM_PROVIDER
		self._openai: Any = None
		if self.provider == "openai":
			if not config.OPENAI_API_KEY:
				raise ValueError("OPENAI_API_KEY chưa được cấu hình")
			from openai import OpenAI

			self._openai = OpenAI(api_key=config.OPENAI_API_KEY)
		elif self.provider != "ollama":
			raise ValueError(f"LLM_PROVIDER không hợp lệ: {self.provider}")

	def embed(self, texts: list[str]) -> list[list[float]]:
		if not texts:
			return []
		if self.provider == "ollama":
			response = requests.post(
				f"{config.OLLAMA_BASE_URL}/api/embed",
				json={"model": config.OLLAMA_EMBED_MODEL, "input": texts},
				timeout=config.LLM_TIMEOUT,
			)
			response.raise_for_status()
			embeddings = response.json().get("embeddings")
			if not isinstance(embeddings, list) or len(embeddings) != len(texts):
				raise ValueError("Ollama trả về embeddings không hợp lệ")
			return embeddings

		result = self._openai.embeddings.create(
			model=config.OPENAI_EMBED_MODEL,
			input=texts,
		)
		return [item.embedding for item in result.data]

	def chat_json(self, system_prompt: str, user_prompt: str) -> str:
		messages = [
			{"role": "system", "content": system_prompt},
			{"role": "user", "content": user_prompt},
		]
		if self.provider == "ollama":
			response = requests.post(
				f"{config.OLLAMA_BASE_URL}/api/chat",
				json={
					"model": config.OLLAMA_CHAT_MODEL,
					"messages": messages,
					"format": "json",
					"stream": False,
					"options": {"temperature": 0.2},
				},
				timeout=config.LLM_TIMEOUT,
			)
			response.raise_for_status()
			content = response.json().get("message", {}).get("content")
		else:
			result = self._openai.chat.completions.create(
				model=config.OPENAI_CHAT_MODEL,
				response_format={"type": "json_object"},
				temperature=0.2,
				messages=messages,
			)
			content = result.choices[0].message.content

		if not isinstance(content, str) or not content.strip():
			raise ValueError("LLM trả về nội dung rỗng")
		return content
