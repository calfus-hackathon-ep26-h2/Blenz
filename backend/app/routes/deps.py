from collections.abc import AsyncIterator

from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import PRINCIPAL_KEY, Principal
from app.services.nango import NangoClient

MANAGER_ROLES = frozenset({"admin", "compliance_manager"})


def get_nango(request: Request) -> NangoClient:
    """Per-request Nango client, sharing the app-wide HTTP connection pool."""
    settings = request.app.state.settings
    return NangoClient(
        http=request.app.state.http,
        base_url=settings.nango_base_url,
        secret_key=settings.nango_secret_key,
    )


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    factory = request.app.state.session_factory
    if factory is None:
        raise HTTPException(status_code=503, detail="DATABASE_URL is not configured on the backend")
    async with factory() as session:
        yield session


def current_principal(request: Request) -> Principal:
    return request.scope[PRINCIPAL_KEY]


def require_manager(principal: Principal = Depends(current_principal)) -> Principal:
    if principal.kind == "service" or principal.role in MANAGER_ROLES:
        return principal
    raise HTTPException(status_code=403, detail="Your role cannot change connectors")
