"""Application configuration loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "llama3.1")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
OPENAI_EMBED_MODEL = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")

_persist_dir = Path(os.getenv("CHROMA_PERSIST_DIR", "./chroma_db_store"))
CHROMA_PERSIST_DIR = str(
	_persist_dir if _persist_dir.is_absolute() else PROJECT_ROOT / _persist_dir
)
TOP_K = int(os.getenv("RAG_TOP_K", "3"))
MAX_DISTANCE = float(os.getenv("RAG_MAX_DISTANCE", "0.7"))
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "120"))

AI_SERVICE_API_KEY = os.getenv("AI_SERVICE_API_KEY", "").strip()
