"""Contract 2 request and response schema tests."""

import pytest
from pydantic import ValidationError

from app.schemas import AIDiagnoseRequest, AIDiagnoseResponse


def test_backend_contract_request_accepts_srs_payload() -> None:
	request = AIDiagnoseRequest.model_validate({
		"request_id": "550e8400-e29b-41d4-a716-446655440000",
		"session_id": "98a7b6c5-4d3e-41f0-a1b2-c3d4e5f60708",
		"user_id": "client-uuid-01",
		"use_user_docs": True,
		"message": "Hãy gợi ý cách sửa IndexError.",
		"code_snippet": "items = [1]\nprint(items[1])",
		"line_offset": 20,
		"language": "python",
		"hint_level": "Level 3",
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
	})

	assert request.user_id == "client-uuid-01"
	assert request.parsed_error.error_type == "IndexError"
	assert request.code_snippet == "items = [1]\nprint(items[1])"


def test_backend_contract_rejects_unknown_fields() -> None:
	with pytest.raises(ValidationError):
		AIDiagnoseRequest.model_validate({
			"request_id": "request-1",
			"user_id": "user-1",
			"code_snippet": "pass",
			"source_code": "should-not-be-an-alias",
		})


def test_ai_contract_response_uses_be_field_names() -> None:
	response = AIDiagnoseResponse.model_validate({
		"request_id": "request-1",
		"session_id": "session-1",
		"status": "success",
		"level": "Level 3",
		"answer": "Vòng lặp đang vượt quá chỉ số cuối của danh sách.",
		"suggested_code": "print('fixed')",
		"references": [{
			"title": "Sequence indexing",
			"source": "docs.python.org",
			"programming_language": "python",
			"snippet": "Indices range from zero to len(sequence)-1.",
		}],
		"error": None,
	})

	assert response.level == "Level 3"
	assert response.references[0].source == "docs.python.org"
