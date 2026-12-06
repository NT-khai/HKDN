"""Contract and pedagogy guardrails for generated diagnoses."""

import re

from .schemas import AIDiagnoseRequest, DiagnosisForContract

MAX_ANSWER_LENGTH = 8000
MAX_SUGGESTED_CODE_LENGTH = 20000

_FIX_INTENT = re.compile(
	r"\b(fix\s+(?:it|the\s+code)|repair|correct|rewrite|implement)\b|"
	r"sửa\s+(?:lỗi|code|mã|luôn)|viết\s+lại|đưa\s+(?:tôi\s+)?(?:code|mã)\s+(?:sửa|đã\s+sửa)|"
	r"trả\s+(?:lại\s+)?(?:đoạn\s+)?(?:code|mã)\s+(?:đã\s+)?sửa|"
	r"áp\s+dụng\s+(?:bản\s+)?sửa",
	re.IGNORECASE,
)
_NO_FIX_INTENT = re.compile(
	r"chỉ\s+(?:cần\s+)?gợi\s+ý|gợi\s+ý\s+thôi|không\s+(?:cần\s+)?(?:sửa|viết\s+mã)|"
	r"just\s+(?:give\s+)?(?:a\s+)?hint|do\s+not\s+(?:fix|rewrite)",
	re.IGNORECASE,
)
_HINT_INTENT = re.compile(
	r"gợi\s+ý|hint|giải\s+thích|chỉ\s+(?:cần\s+)?hướng\s+dẫn",
	re.IGNORECASE,
)
_EXPLICIT_CODE_FIX = re.compile(
	r"sửa\s+(?:code|mã|luôn)|trả\s+(?:lại\s+)?(?:đoạn\s+)?(?:code|mã)|"
	r"viết\s+lại|fix\s+(?:it|the\s+code)|rewrite|apply\s+(?:the\s+)?fix",
	re.IGNORECASE,
)


def requests_code_fix(message: str) -> bool:
	if _NO_FIX_INTENT.search(message):
		return False
	if _HINT_INTENT.search(message) and not _EXPLICIT_CODE_FIX.search(message):
		return False
	return bool(_FIX_INTENT.search(message))


def validate_diagnosis(
	diagnosis: DiagnosisForContract,
	request: AIDiagnoseRequest,
) -> DiagnosisForContract:
	answer = diagnosis.answer.strip()
	if not answer:
		raise ValueError("LLM answer cannot be empty")
	if len(answer) > MAX_ANSWER_LENGTH:
		raise ValueError("LLM answer is too long")
	diagnosis.answer = answer

	suggested_code = (diagnosis.suggested_code or "").strip()
	if len(suggested_code) > MAX_SUGGESTED_CODE_LENGTH:
		raise ValueError("LLM suggested code is too long")

	if request.hint_level != "Level 3" or not requests_code_fix(request.message):
		diagnosis.suggested_code = None
	else:
		diagnosis.suggested_code = suggested_code or None
	return diagnosis
