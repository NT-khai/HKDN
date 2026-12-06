"""Authenticate trusted Backend-to-AI service requests."""

import hmac
from typing import Annotated

from fastapi import Header, HTTPException, status

from . import config


def require_backend_api_key(
	api_key: Annotated[str | None, Header(alias="X-Internal-API-Key")] = None,
) -> None:
	configured_key = config.AI_SERVICE_API_KEY
	if not configured_key:
		raise HTTPException(
			status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
			detail="Backend-to-AI authentication is not configured.",
		)
	if not api_key or not hmac.compare_digest(api_key, configured_key):
		raise HTTPException(
			status_code=status.HTTP_401_UNAUTHORIZED,
			detail="A valid internal API key is required.",
		)