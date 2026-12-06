"""ASGI middleware enforcing the SRS maximum request-body size."""

import json
from typing import Any

ASGIApp = Any


class RequestBodyLimitMiddleware:
	def __init__(self, app: ASGIApp, max_bytes: int = 100 * 1024) -> None:
		self.app = app
		self.max_bytes = max_bytes

	async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
		if scope["type"] != "http":
			await self.app(scope, receive, send)
			return

		body = bytearray()
		while True:
			message = await receive()
			if message["type"] == "http.disconnect":
				return
			chunk = message.get("body", b"")
			if len(body) + len(chunk) > self.max_bytes:
				payload = json.dumps({"detail": "Request body exceeds the 100 KB limit."}).encode()
				await send({
					"type": "http.response.start",
					"status": 413,
					"headers": [
						(b"content-type", b"application/json"),
						(b"content-length", str(len(payload)).encode()),
					],
				})
				await send({"type": "http.response.body", "body": payload})
				return
			body.extend(chunk)
			if not message.get("more_body", False):
				break

		body_bytes = bytes(body)
		replayed = False

		async def replay_receive() -> dict[str, Any]:
			nonlocal replayed
			if not replayed:
				replayed = True
				return {"type": "http.request", "body": body_bytes, "more_body": False}
			return await receive()

		await self.app(scope, replay_receive, send)