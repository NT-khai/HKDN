"""Verify Contract 2 fields flow through retrieval, prompting, and response guards."""

import json

from app.rag_engine import RAGEngine
from app.schemas import AIDiagnoseRequest


class FakeKnowledgeBase:
	def __init__(self) -> None:
		self.arguments = None

	def retrieve(self, query, user_id, language, use_user_docs=True):
		self.arguments = (query, user_id, language, use_user_docs)
		return [{
			"document_id": "DOC_INDEX_01",
			"title": "List indexing",
			"source": "docs.python.org/3/library/stdtypes.html",
			"programming_language": "python",
			"text": "List indices run from zero to len(list)-1.",
			"distance": 0.1,
		}]


class FakeLLM:
	def __init__(self, response: dict[str, str | None]) -> None:
		self.response = response
		self.prompt = ""

	def chat_json(self, system_prompt: str, user_prompt: str) -> str:
		self.prompt = user_prompt
		return json.dumps(self.response)


def test_contract_json_drives_rag_diagnosis_and_response() -> None:
	request = AIDiagnoseRequest(
		request_id="req-contract-engine",
		session_id="session-contract-engine",
		user_id="backend-user-42",
		use_user_docs=False,
		message="Gợi ý vì sao bị IndexError",
		code_snippet="items = [1]\nprint(items[len(items)])",
		line_offset=10,
		language="python",
		hint_level="Level 2",
		parsed_error={
			"error_category": "RUNTIME",
			"error_type": "IndexError",
			"error_message": "list index out of range",
			"error_line": 12,
		},
		raw_diagnostics=[{"message": "Index outside sequence", "start_line": 12}],
		terminal_log="IndexError: list index out of range",
		conversation_history=[{"role": "user", "content": "Previous context"}],
		execution_trace={"last_index": 1, "length": 1},
	)
	kb = FakeKnowledgeBase()
	llm = FakeLLM({
		"error_type": "IndexError",
		"answer": "The expression accesses index 1 when the only valid index is 0.",
		"suggested_code": "print(items[-1])",
	})

	response = RAGEngine(llm=llm, knowledge_base=kb).diagnose(request)

	assert kb.arguments[1:] == ("backend-user-42", "python", False)
	assert "list index out of range" in kb.arguments[0]
	assert "Previous context" in llm.prompt
	assert '"last_index": 1' in llm.prompt
	assert response.request_id == request.request_id
	assert response.session_id == request.session_id
	assert response.suggested_code is None
	assert response.references[0].source == "docs.python.org/3/library/stdtypes.html"
	assert response.status == "success"


def test_level_three_explicit_fix_returns_suggested_code() -> None:
	request = AIDiagnoseRequest(
		request_id="req-fix",
		user_id="backend-user-42",
		message="Sửa lỗi IndexError và trả code đã sửa giúp tôi",
		code_snippet="items = [1]\nprint(items[len(items)])",
		hint_level="Level 3",
		parsed_error={"error_type": "IndexError", "error_message": "list index out of range"},
	)
	llm = FakeLLM({
		"error_type": "IndexError",
		"answer": "Chỉ số bằng độ dài danh sách nằm ngoài phạm vi hợp lệ.",
		"suggested_code": "items = [1]\nprint(items[-1])",
	})

	response = RAGEngine(llm=llm, knowledge_base=FakeKnowledgeBase()).diagnose(request)

	assert response.suggested_code == "items = [1]\nprint(items[-1])"
	assert response.level == "Level 3"