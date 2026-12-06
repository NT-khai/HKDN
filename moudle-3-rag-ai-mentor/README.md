# Module 3: AI & RAG Engine

This FastAPI microservice implements SRS AI v2.0 and Backend SRS v4.0 Contract 2. Backend sends JSON to `POST /internal/v1/ai/diagnose`; the service analyzes the request's actual `code_snippet`, parsed error, diagnostics, terminal log, trace, conversation context, and RAG references. It does not depend on a hardcoded code snippet and never executes or writes user code to disk.

## Contract 2

The request uses `request_id`, `session_id`, `user_id`, `use_user_docs`, `message`, `code_snippet`, `line_offset`, `language`, `hint_level`, `parsed_error`, `raw_diagnostics`, `terminal_log`, `conversation_history`, and `execution_trace`.

The response uses `request_id`, `session_id`, `status`, `level`, `answer`, `suggested_code`, `references`, and `error`. `suggested_code` is populated only when the user explicitly requests a code fix and `hint_level` is `Level 3`. Level 1/2 or hint-only requests never return a complete code fix. The service returns proposed code; Backend/VS Code must show it and ask for confirmation before applying it.

Python is currently the only language analyzed with AST. Other language values still reach the LLM and RAG, but the service will not claim Python AST analysis was performed.

## Backend Authentication

Module 2 authenticates the end user and sends the verified `user_id`. Module 3 authenticates the Backend service with `X-Internal-API-Key`; configure the same long random value in both services. Keep this endpoint on a private network, use TLS outside localhost, and never expose the shared key to the VS Code client. Missing key configuration returns `503`; a wrong key returns `401`.

Copy `.env.example` to `.env` and configure `AI_SERVICE_API_KEY`, LLM provider/model settings, and OpenAI credentials if used. Keep `.env` out of source control.

## Run Locally on Windows

In CMD at `D:\RAG_AI_MENTOR`, set a temporary local key and start Module 3:

```cmd
set AI_SERVICE_API_KEY=local-test-key-change-before-deployment
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Ingest trusted knowledge from a second CMD:

```cmd
.venv\Scripts\python.exe scripts\ingest.py
```

Each document's `user_id` must match the value Backend sends. Use `__shared__` only for approved documents available to all users. With `use_user_docs: true`, retrieval includes that user's documents and shared documents; with false, it searches shared documents only.

## Send Backend JSON

In a third CMD, set the same local key and send the example Contract 2 JSON (or use a JSON file emitted by Backend):

```cmd
set AI_SERVICE_API_KEY=local-test-key-change-before-deployment
.venv\Scripts\python.exe scripts\send_contract_request.py data\contract_request.example.json
```

The script POSTs the supplied JSON file to `http://127.0.0.1:8001/internal/v1/ai/diagnose` and prints the response. In the actual integration, Module 2 sends its request JSON to this same endpoint; Module 3 does not manufacture its input code.

Health: `GET http://127.0.0.1:8001/internal/v1/health`. Interactive schema: `http://127.0.0.1:8001/docs`.

## Postman

Import `postman/AI_Coding_Mentor_Module3.postman_collection.json` in Postman. Set the collection variable `aiEngineUrl` to the AI service base URL and `internalApiKey` to the same value as `AI_SERVICE_API_KEY`. Run the health request first, then the three pedagogy-level requests and wrong-key check. The collection covers only endpoints implemented by this Module 3 repository; Backend Contract 1, session, user-document, and admin endpoints require the separate Module 2 service and are not represented as working requests here.

## Data and Limits

Request bodies are limited to 100 KB. Submitted code is analyzed in memory and is not stored in ChromaDB. Retrieval is filtered by user ID and language, with `__shared__` for common knowledge. Ingestion remains a trusted administrative operation. For production, use private networking/TLS, rotate the shared key, restrict Chroma/Ollama access, and apply gateway rate limits.