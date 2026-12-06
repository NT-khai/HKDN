"""Pydantic request and response schemas."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

HintLevel = Literal["Level 1", "Level 2", "Level 3"]


class ParsedErrorSchema(BaseModel):
	model_config = ConfigDict(extra="forbid")

	error_category: str | None = "RUNTIME"
	error_type: str = ""
	error_message: str = ""
	error_line: int | None = Field(default=None, ge=1)


class DiagnosticItemSchema(BaseModel):
	model_config = ConfigDict(extra="forbid")

	message: str = ""
	severity: str = "Error"
	file: str = ""
	start_line: int | None = Field(default=None, ge=1)
	start_column: int | None = Field(default=None, ge=1)
	end_line: int | None = Field(default=None, ge=1)
	end_column: int | None = Field(default=None, ge=1)
	source: str = ""


class AIDiagnoseRequest(BaseModel):
	"""Backend-to-AI payload defined by SRS Contract 2."""

	model_config = ConfigDict(extra="forbid")

	request_id: str = Field(min_length=1, max_length=100)
	session_id: str | None = Field(default=None, max_length=100)
	user_id: str = Field(min_length=1, max_length=100)
	use_user_docs: bool = True
	message: str = Field(default="", max_length=4000)
	code_snippet: str = Field(min_length=1, max_length=20000)
	line_offset: int = Field(default=0, ge=0, le=1_000_000)
	language: str = Field(default="python", min_length=1, max_length=40)
	hint_level: HintLevel = "Level 1"
	parsed_error: ParsedErrorSchema | None = None
	raw_diagnostics: list[DiagnosticItemSchema] = Field(default_factory=list, max_length=100)
	terminal_log: str | None = Field(default=None, max_length=20000)
	conversation_history: list[dict[str, Any]] = Field(default_factory=list, max_length=30)
	execution_trace: dict[str, Any] | None = None


class ReferenceItem(BaseModel):
	title: str
	source: str
	programming_language: str
	snippet: str


class AIDiagnoseResponse(BaseModel):
	"""AI-to-Backend response defined by SRS Contract 2."""

	request_id: str
	session_id: str | None = None
	status: Literal["success", "error"] = "success"
	level: HintLevel
	answer: str
	suggested_code: str | None = None
	references: list[ReferenceItem] = Field(default_factory=list)
	error: str | None = None


class DiagnosisForContract(BaseModel):
	"""LLM output before contract-level guardrails are applied."""

	error_type: str = "Unknown"
	answer: str
	suggested_code: str | None = None
