"""Request authentication, run once as middleware before any route.

Two kinds of caller:
- service: the LegisGenie agents send X-LegisGenie-API-Key (LEGISGENIE_API_KEY).
- user: the web app sends Authorization: Bearer <token> from POST /auth/login.

Every path needs a caller unless it is in PUBLIC_PATHS, so a new route is closed by default.
"""
import base64
import hmac
import json
import time
from dataclasses import dataclass
from hashlib import sha256
from typing import Optional

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import Settings

HEADER_NAME = "X-LegisGenie-API-Key"
PRINCIPAL_KEY = "legisgenie.principal"
PUBLIC_PATHS = frozenset({"/auth/login", "/docs", "/docs/oauth2-redirect", "/openapi.json", "/redoc"})
SERVICE_ONLY_PREFIXES = ("/connections",)


@dataclass(frozen=True)
class Principal:
    kind: str  # "service" or "user"
    user_id: Optional[int] = None
    role: Optional[str] = None


def create_token(secret: str, user_id: int, role: str, ttl_minutes: int) -> str:
    payload = _b64(json.dumps({"sub": user_id, "role": role, "exp": int(time.time()) + ttl_minutes * 60}).encode())
    return f"{payload}.{_sign(secret, payload)}"


def read_token(secret: str, token: str) -> Optional[Principal]:
    if not secret or "." not in token:
        return None
    payload, signature = token.split(".", 1)
    if not hmac.compare_digest(signature.encode(), _sign(secret, payload).encode()):
        return None
    try:
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if claims["exp"] < time.time():
            return None
        return Principal(kind="user", user_id=int(claims["sub"]), role=str(claims["role"]))
    except (ValueError, TypeError, KeyError, AttributeError):
        return None


class AuthMiddleware:
    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app = app
        self.settings = settings

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] == "OPTIONS" or scope["path"] in PUBLIC_PATHS:
            await self.app(scope, receive, send)
            return
        principal, status, detail = self._authenticate(scope)
        if principal is None:
            await JSONResponse({"detail": detail}, status_code=status)(scope, receive, send)
            return
        scope[PRINCIPAL_KEY] = principal
        await self.app(scope, receive, send)

    def _authenticate(self, scope: Scope) -> tuple[Optional[Principal], int, str]:
        api_key = _header(scope, b"x-legisgenie-api-key")
        if api_key is not None:
            expected = self.settings.legisgenie_api_key.encode()
            if not expected:
                return None, 503, "LEGISGENIE_API_KEY is not configured on the backend"
            if not hmac.compare_digest(api_key, expected):
                return None, 401, f"Invalid {HEADER_NAME}"
            principal = Principal(kind="service")
        else:
            authorization = (_header(scope, b"authorization") or b"").decode("latin-1")
            principal = read_token(self.settings.session_secret, authorization[7:]) if authorization.startswith("Bearer ") else None
            if principal is None:
                return None, 401, "Not signed in"
        if scope["path"].startswith(SERVICE_ONLY_PREFIXES) and principal.kind != "service":
            return None, 403, "Only LegisGenie agents can call this endpoint"
        return principal, 200, ""


def _header(scope: Scope, name: bytes) -> Optional[bytes]:
    for key, value in scope["headers"]:
        if key.lower() == name:
            return value
    return None


def _sign(secret: str, body: str) -> str:
    return _b64(hmac.new(secret.encode(), body.encode(), sha256).digest())


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()
