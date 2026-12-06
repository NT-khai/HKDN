"""Tests for static analysis, retrieval boundaries, and output validation."""

import pytest

from app.code_analyzer import CodeAnalyzer
from app.guardrails import validate_diagnosis
from app.knowledge_base import KnowledgeBase, split_text
from app.schemas import AIDiagnoseRequest, DiagnosisForContract


def test_static_analyzer_finds_risky_operations_without_execution() -> None:
	result = CodeAnalyzer.analyze_source_code("average = total / len(values)\nfirst = values[0]")

	assert result["valid_syntax"] is True
	assert [(item["kind"], item["line"]) for item in result["risky_operations"]] == [
		("division", 1),
		("indexing", 2),
	]


def test_static_analyzer_reports_syntax_error() -> None:
	result = CodeAnalyzer.analyze_source_code("if True print('no')")

	assert result["valid_syntax"] is False
	assert result["syntax_error_line"] == 1


def test_split_text_handles_empty_and_overlap() -> None:
	assert split_text("  ") == []
	chunks = split_text("abcdefghij", size=6, overlap=2)
	assert chunks == ["abcdef", "efghij"]


def test_split_text_rejects_invalid_overlap() -> None:
	with pytest.raises(ValueError):
		split_text("text", size=4, overlap=4)


def test_retrieval_scopes_query_to_requesting_user() -> None:
	class FakeLLM:
		def embed(self, texts: list[str]) -> list[list[float]]:
			return [[0.1, 0.2] for _ in texts]

	class FakeCollection:
		where = None

		def query(self, **kwargs: object) -> dict[str, object]:
			self.where = kwargs["where"]
			return {
				"documents": [["private chunk"]],
				"metadatas": [[{
					"document_id": "DOC_1",
					"title": "Private",
					"source": "private.md",
					"programming_language": "python",
				}]],
				"distances": [[0.2]],
			}

	collection = FakeCollection()
	hits = KnowledgeBase(FakeLLM(), collection=collection).retrieve(
		"question", user_id="USR_A", language="python"
	)

	assert collection.where == {"$and": [
		{"$or": [{"user_id": "__shared__"}, {"user_id": "USR_A"}]},
		{"programming_language": "python"},
	]}
	assert hits[0]["document_id"] == "DOC_1"
	assert hits[0]["source"] == "private.md"


def test_retrieval_can_exclude_user_documents() -> None:
	class FakeLLM:
		def embed(self, texts: list[str]) -> list[list[float]]:
			return [[0.1, 0.2] for _ in texts]

	class FakeCollection:
		where = None

		def query(self, **kwargs: object) -> dict[str, object]:
			self.where = kwargs["where"]
			return {"documents": [[]], "metadatas": [[]], "distances": [[]]}

	collection = FakeCollection()
	KnowledgeBase(FakeLLM(), collection=collection).retrieve(
		"question", user_id="USR_A", language="python", use_user_docs=False
	)

	assert collection.where == {"$and": [
		{"$or": [{"user_id": "__shared__"}]},
		{"programming_language": "python"},
	]}


def test_guardrail_rejects_empty_required_output() -> None:
	diagnosis = DiagnosisForContract(answer=" ")
	request = AIDiagnoseRequest(
		request_id="req-1",
		user_id="user-1",
		code_snippet="pass",
	)

	with pytest.raises(ValueError, match="answer"):
		validate_diagnosis(diagnosis, request)


def test_guardrail_only_returns_code_for_level_three_fix_request() -> None:
	request = AIDiagnoseRequest(
		request_id="req-fix",
		user_id="user-1",
		message="Sửa lỗi này giúp tôi",
		code_snippet="print(items[1])",
		hint_level="Level 3",
	)
	diagnosis = DiagnosisForContract(answer="Đổi chỉ số truy cập.", suggested_code="print(items[0])")

	assert validate_diagnosis(diagnosis, request).suggested_code == "print(items[0])"


def test_guardrail_hides_code_for_hint_only_request() -> None:
	request = AIDiagnoseRequest(
		request_id="req-hint",
		user_id="user-1",
		message="Chỉ gợi ý thôi, không sửa code",
		code_snippet="print(items[1])",
		hint_level="Level 3",
	)
	diagnosis = DiagnosisForContract(answer="Hãy kiểm tra giới hạn chỉ số.", suggested_code="print(items[0])")

	assert validate_diagnosis(diagnosis, request).suggested_code is None


def test_guardrail_hides_code_below_level_three() -> None:
	request = AIDiagnoseRequest(
		request_id="req-level-two",
		user_id="user-1",
		message="Sửa lỗi này giúp tôi",
		code_snippet="print(items[1])",
		hint_level="Level 2",
	)
	diagnosis = DiagnosisForContract(answer="Kiểm tra chỉ số.", suggested_code="print(items[0])")

	assert validate_diagnosis(diagnosis, request).suggested_code is None
