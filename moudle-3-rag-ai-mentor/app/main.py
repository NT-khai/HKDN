"""Module 3 AI & RAG Engine internal HTTP service."""

import logging
from fastapi import Depends, FastAPI, HTTPException

from .internal_auth import require_backend_api_key
from .rag_engine import RAGEngine
from .request_limits import RequestBodyLimitMiddleware
from .schemas import AIDiagnoseRequest, AIDiagnoseResponse

logger = logging.getLogger(__name__)
app = FastAPI(
	title="Module 3: AI & RAG Engine Microservice",
	version="2.0.0",
	description="Internal AI Engine service implementing Backend Contract 2.",
)
app.add_middleware(RequestBodyLimitMiddleware, max_bytes=100 * 1024)
_engine: RAGEngine | None = None


def get_engine() -> RAGEngine:
	global _engine
	if _engine is None:
		_engine = RAGEngine()
	return _engine


@app.get("/internal/v1/health")
def health() -> dict[str, str]:
	return {"status": "ok", "service": "module3-ai-rag-engine", "version": "2.0.0"}


@app.post(
	"/internal/v1/ai/diagnose",
	response_model=AIDiagnoseResponse,
	dependencies=[Depends(require_backend_api_key)],
)
def diagnose(payload: AIDiagnoseRequest) -> AIDiagnoseResponse:
	try:
		return get_engine().diagnose(payload)
	except Exception as exc:
		logger.exception("Contract 2 request processing failed")
		raise HTTPException(status_code=502, detail="AI Engine could not process the request.") from exc
