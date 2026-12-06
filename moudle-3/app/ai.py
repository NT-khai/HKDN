"""Gemini Developer API adapter for structured guidance."""

import asyncio
import os
from pathlib import Path

from dotenv import dotenv_values
from google import genai
from google.genai import errors, types
from httpx import HTTPError, TimeoutException
from pydantic import BaseModel, ConfigDict, ValidationError

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
DEFAULT_MODEL = "gemini-3.1-flash-lite"


class AIServiceError(RuntimeError):
    status_code = 502
    error_code = "AI_ENGINE_UNAVAILABLE"


class AIRequestTimeout(AIServiceError):
    status_code = 504
    error_code = "AI_TIMEOUT"


class HintDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    steps: list[str]


class FixDraft(HintDraft):
    suggested_code: str | None


async def request_guidance(
    input_data: str,
    instructions: str,
    *,
    step_count: int,
    allow_code: bool,
) -> HintDraft:
    config = {**dotenv_values(ENV_FILE, interpolate=False), **os.environ}
    api_key = (config.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        raise AIServiceError("Hãy đặt GEMINI_API_KEY trong moudle-3/.env.")

    model = (config.get("GEMINI_MODEL") or "").strip() or DEFAULT_MODEL
    try:
        timeout = float(config.get("AI_TIMEOUT_SECONDS") or "20")
    except ValueError:
        timeout = 0
    if not 0 < timeout <= 20:
        raise AIServiceError("AI_TIMEOUT_SECONDS phải lớn hơn 0 và tối đa 20.")

    draft_schema = FixDraft if allow_code else HintDraft
    response_schema = draft_schema.model_json_schema()
    response_schema["properties"]["steps"].update(minItems=step_count, maxItems=step_count)
    generation_config = types.GenerateContentConfig(
        system_instruction=instructions,
        response_mime_type="application/json",
        response_json_schema=response_schema,
        max_output_tokens=1800,
    )
    try:
        async with asyncio.timeout(timeout):
            with genai.Client(
                api_key=api_key,
                vertexai=False,
                http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)),
            ) as client:
                async with client.aio as async_client:
                    response = await async_client.models.generate_content(
                        model=model,
                        contents=input_data,
                        config=generation_config,
                    )
    except (TimeoutError, TimeoutException):
        raise AIRequestTimeout("Gemini phản hồi quá thời gian cho phép.") from None
    except errors.APIError as error:
        if error.code in (408, 504):
            raise AIRequestTimeout("Gemini phản hồi quá thời gian cho phép.") from None
        if error.code == 429:
            raise AIServiceError("Gemini đã chạm giới hạn sử dụng. Hãy kiểm tra quota trong Google AI Studio.") from None
        if error.code in (400, 401, 403, 404):
            raise AIServiceError("Gemini từ chối yêu cầu. Hãy kiểm tra API key, model và quyền của dự án.") from None
        raise AIServiceError("Không lấy được phản hồi từ Gemini.") from None
    except (HTTPError, ValueError):
        raise AIServiceError("Không lấy được phản hồi từ Gemini.") from None

    if not response.candidates or response.candidates[0].finish_reason != types.FinishReason.STOP:
        raise AIServiceError("Gemini chưa trả về hướng dẫn hoàn chỉnh.")

    try:
        return draft_schema.model_validate_json(response.text or "")
    except ValidationError:
        raise AIServiceError("Gemini trả về hướng dẫn sai cấu trúc.") from None
