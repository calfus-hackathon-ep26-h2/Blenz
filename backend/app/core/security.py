"""Authentication for callers of this API (the LegisGenie agents)."""
import hmac
from typing import Optional

from fastapi import HTTPException, Request, Security
from fastapi.security import APIKeyHeader

HEADER_NAME = "X-LegisGenie-API-Key"

# Declared so Swagger UI shows an "Authorize" button.
api_key_header = APIKeyHeader(name=HEADER_NAME, auto_error=False)


async def require_legisgenie_key(
    request: Request,
    api_key: Optional[str] = Security(api_key_header),
) -> None:
    expected = request.app.state.settings.legisgenie_api_key
    if not expected:
        raise HTTPException(status_code=503, detail="LEGISGENIE_API_KEY is not configured on the backend")
    # compare bytes: compare_digest raises on non-ASCII str input
    if not hmac.compare_digest((api_key or "").encode(), expected.encode()):
        raise HTTPException(status_code=401, detail=f"Invalid or missing {HEADER_NAME}")
