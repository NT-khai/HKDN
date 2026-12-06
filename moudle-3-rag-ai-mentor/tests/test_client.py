"""HTTP contract tests for the internal Backend-to-AI API."""

from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.schemas import AIDiagnoseResponse

client = TestClient(app)

SRS_REQUEST = {
	"request_id": "550e8400-e29b-41d4-a716-446655440000",
	"session_id": "98a7b6c5-4d3e-41f0-a1b2-c3d4e5f60708",
	"user_id": "client-uuid-01",
	"use_user_docs": True,
	"message": "Hãy gợi ý nguyên nhân IndexError.",
	"code_snippet": "def sum_elements(arr):\n    return arr[len(arr)]",
	"line_offset": 20,
	"language": "python",
	"hint_level": "Level 2",
	"parsed_error": {
		"error_category": "RUNTIME",
		"error_type": "IndexError",
		"error_message": "list index out of range",
		"error_line": 22,
	},
	"raw_diagnostics": [],
	"terminal_log": "IndexError: list index out of range",
	"conversation_history": [],
	"execution_trace": None,
}


def test_internal_health_endpoint() -> None:
	response = client.get("/internal/v1/health")

	assert response.status_code == 200
	assert response.json() == {
		"status": "ok",
		"service": "module3-ai-rag-engine",
		"version": "2.0.0",
	}


def test_diagnose_requires_configured_backend_key(monkeypatch) -> None:
	monkeypatch.setattr(config, "AI_SERVICE_API_KEY", "")
	response = client.post("/internal/v1/ai/diagnose", json=SRS_REQUEST)

	assert response.status_code == 503


def test_diagnose_rejects_invalid_backend_key(monkeypatch) -> None:
	monkeypatch.setattr(config, "AI_SERVICE_API_KEY", "expected-secret")
	response = client.post(
		"/internal/v1/ai/diagnose",
		json=SRS_REQUEST,
		headers={"X-Internal-API-Key": "wrong-secret"},
	)

	assert response.status_code == 401


def test_diagnose_passes_backend_json_to_engine(monkeypatch) -> None:
	monkeypatch.setattr(config, "AI_SERVICE_API_KEY", "expected-secret")
	expected = AIDiagnoseResponse(
		request_id=SRS_REQUEST["request_id"],
		session_id=SRS_REQUEST["session_id"],
		level="Level 2",
		answer="Kiểm tra chỉ số cuối trong danh sách.",
	)

	class FakeEngine:
		def diagnose(self, payload):
			assert payload.model_dump(exclude_none=True)["code_snippet"] == SRS_REQUEST["code_snippet"]
			assert payload.user_id == "client-uuid-01"
			assert payload.parsed_error.error_type == "IndexError"
			return expected

	monkeypatch.setattr("app.main.get_engine", lambda: FakeEngine())
	response = client.post(
		"/internal/v1/ai/diagnose",
		json=SRS_REQUEST,
		headers={"X-Internal-API-Key": "expected-secret"},
	)

	assert response.status_code == 200
	assert response.json()["request_id"] == SRS_REQUEST["request_id"]
	assert response.json()["level"] == "Level 2"
	assert response.json()["suggested_code"] is None
	assert set(response.json()) == {
		"request_id", "session_id", "status", "level", "answer",
		"suggested_code", "references", "error",
	}


def test_diagnose_rejects_payload_over_100_kb(monkeypatch) -> None:
	monkeypatch.setattr(config, "AI_SERVICE_API_KEY", "expected-secret")
	response = client.post(
		"/internal/v1/ai/diagnose",
		content=b"{" + b" " * (100 * 1024) + b"}",
		headers={
			"Content-Type": "application/json",
			"X-Internal-API-Key": "expected-secret",
		},
	)

	assert response.status_code == 413
