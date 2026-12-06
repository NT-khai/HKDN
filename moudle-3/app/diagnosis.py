"""Apply the product's guidance policy to model-generated answers."""

from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, ValidationError

from app.ai import AIServiceError, FixDraft, request_guidance
from app.schemas import DiagnoseRequest, DiagnoseResponse, HintLevel

POLICY_FILE = Path(__file__).resolve().parents[1] / "specs" / "001-module-3-diagnose" / "runtime-policy.json"
NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class GuidanceStep(BaseModel):
    title: NonEmptyText
    instruction: NonEmptyText


class LevelPolicy(BaseModel):
    instructions: NonEmptyText
    steps: Annotated[list[GuidanceStep], Field(min_length=1)]


class RuntimePolicy(BaseModel):
    instructions: Annotated[list[NonEmptyText], Field(min_length=1)]
    levels: dict[HintLevel, LevelPolicy]


async def diagnose(request: DiagnoseRequest) -> DiagnoseResponse:
    level = request.hint_level
    try:
        policy = RuntimePolicy.model_validate_json(POLICY_FILE.read_text(encoding="utf-8-sig"))
        level_policy = policy.levels[level]
    except (OSError, UnicodeError, ValidationError, KeyError):
        raise AIServiceError("Không đọc được cấu hình hướng dẫn của Module 3.") from None

    excluded = {"request_id", "session_id", "user_id", "use_user_docs"}
    allow_code = level == "Level 3"
    if not allow_code:
        excluded.add("conversation_history")

    input_data = request.model_dump_json(exclude=excluded, exclude_none=True)
    steps = level_policy.steps
    instructions = "\n".join([
        *policy.instructions,
        f"Mức yêu cầu là {level}. {level_policy.instructions}",
        *(f"{number}. {step.title} — {step.instruction}" for number, step in enumerate(steps, 1)),
    ])
    draft = await request_guidance(input_data, instructions, step_count=len(steps), allow_code=allow_code)

    contents = [content.strip() for content in draft.steps]
    if len(contents) != len(steps) or not all(contents):
        raise AIServiceError("Gemini chưa trả đủ nội dung cho các bước hướng dẫn.")

    answer = "\n\n".join(
        f"{number}. {step.title}\n{content}"
        for number, (step, content) in enumerate(zip(steps, contents, strict=True), 1)
    )
    if not allow_code and any(mark in answer for mark in ("```", "~~~")):
        raise AIServiceError("Phản hồi AI không đúng ràng buộc của cấp hướng dẫn.")

    return DiagnoseResponse(
        level=level,
        answer=answer,
        suggested_code=draft.suggested_code if isinstance(draft, FixDraft) else None,
        references=[],
    )
