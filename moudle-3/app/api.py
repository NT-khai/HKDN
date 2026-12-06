"""Internal HTTP entry point for Module 2."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import TypeAdapter, ValidationError

from app.ai import AIServiceError
from app.diagnosis import diagnose
from app.schemas import DiagnoseRequest, DiagnoseResponse, ErrorDetails, ErrorResponse, RequestId

class UTF8JSONResponse(JSONResponse):
    def init_headers(self, headers=None):
        super().init_headers(headers)
        # Windows PowerShell 5.1 needs an explicit charset to decode JSON.
        self.headers["content-type"] = "application/json; charset=utf-8"


app = FastAPI(
    title="Module 3 — AI & RAG Engine",
    version="0.1.0",
    default_response_class=UTF8JSONResponse,
)
request_id_adapter = TypeAdapter(RequestId)


@app.get("/internal/v1/health")
def health():
    return {"status": "ok", "service": "module3-ai-rag-engine"}


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, error: RequestValidationError):
    request_id = None
    if isinstance(error.body, dict):
        try:
            request_id = request_id_adapter.validate_python(error.body.get("request_id"))
        except ValidationError:
            pass

    issue = error.errors()[0]
    field = ".".join(map(str, issue["loc"][1:])) or "request"
    response = ErrorResponse(
        request_id=request_id,
        error=ErrorDetails(code="INVALID_PAYLOAD", message=f"Dữ liệu không hợp lệ tại {field}."),
    )
    return UTF8JSONResponse(status_code=400, content=response.model_dump())


@app.post(
    "/internal/v1/ai/diagnose",
    response_model=DiagnoseResponse,
    responses={status: {"model": ErrorResponse} for status in (400, 502, 504, "4XX")},
)
async def diagnose_code(payload: DiagnoseRequest):
    try:
        return await diagnose(payload)
    except AIServiceError as error:
        response = ErrorResponse(
            request_id=payload.request_id,
            error=ErrorDetails(code=error.error_code, message=str(error)),
        )
        return UTF8JSONResponse(status_code=error.status_code, content=response.model_dump())
