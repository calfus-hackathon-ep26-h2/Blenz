"""Connections: get a credential for one Nango connection.

Callers send their integration key and connection ID, and get back the token or credential
they need to call the provider. Nango's secret key stays on the backend.
"""
from fastapi import APIRouter, Depends, Path, Query, Security

from app.core.security import require_legisgenie_key
from app.routes.deps import get_nango
from app.schemas.credentials import CredentialResponse
from app.services.credentials import normalize_credentials
from app.services.nango import NangoClient

router = APIRouter(
    prefix="/connections",
    tags=["connections"],
    dependencies=[Security(require_legisgenie_key)],
)


@router.get(
    "/{integration}/{connection_id}/token",
    response_model=CredentialResponse,
    response_model_exclude_none=True,
    summary="Get the credential for one connection",
)
async def get_connection_token(
    integration: str = Path(..., min_length=1, description="Integration key, e.g. github, jira, confluence, aws"),
    connection_id: str = Path(..., min_length=1, description="Connection ID"),
    force_refresh: bool = Query(False, description="Force Nango to refresh the token now"),
    nango: NangoClient = Depends(get_nango),
) -> CredentialResponse:
    data = await nango.get_connection(integration, connection_id, force_refresh=force_refresh)
    normalized = normalize_credentials(data.get("credentials") or {})
    return CredentialResponse(integration=integration, connection_id=connection_id, **normalized)
