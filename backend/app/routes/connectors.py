"""Connectors: Nango connections the user added for one module.

The browser asks for a connect session, opens Nango's Connect UI with it, then registers
the connection it got back. Nango holds the credentials; this table only links them to a module.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import Principal
from app.models.connector import Connector
from app.routes.deps import get_nango, get_session, require_manager
from app.schemas.connectors import (
    MODULE_ID,
    CatalogPage,
    ConnectorCreate,
    ConnectorOut,
    ConnectSessionRequest,
    ConnectSessionResponse,
)
from app.services.catalog import build_items, filter_items, integration_labels
from app.services.nango import NangoClient, NangoError

router = APIRouter(prefix="/connectors", tags=["connectors"])


@router.get("", response_model=list[ConnectorOut], summary="List the connectors of one module")
async def list_connectors(
    request: Request,
    module_id: str = Query(..., min_length=1, max_length=32, pattern=MODULE_ID),
    session: AsyncSession = Depends(get_session),
    nango: NangoClient = Depends(get_nango),
) -> list[ConnectorOut]:
    result = await session.scalars(
        select(Connector).where(Connector.module_id == module_id).order_by(Connector.created_at)
    )
    labels = await _labels(request, nango)
    out = []
    for connector in result:
        item = ConnectorOut.model_validate(connector)
        out.append(item.model_copy(update=labels.get(connector.integration, {})))
    return out


@router.get("/catalog", response_model=CatalogPage, summary="Browse every platform Nango supports")
async def browse_catalog(
    request: Request,
    q: str = Query("", max_length=80),
    category: str = Query("", max_length=40),
    offset: int = Query(0, ge=0),
    limit: int = Query(48, ge=1, le=100),
    ready_only: bool = Query(True, description="Only platforms that already have an integration in Nango"),
    nango: NangoClient = Depends(get_nango),
) -> CatalogPage:
    providers, integrations = await request.app.state.catalog.get(nango)
    items = build_items(providers, integrations)
    page, total = filter_items(items, q, category, offset, limit, ready_only=ready_only)
    categories = sorted({c for item in items for c in item.categories})
    return CatalogPage(items=page, total=total, categories=categories)


@router.post("/sessions", response_model=ConnectSessionResponse, summary="Start a Nango Connect session")
async def create_connect_session(
    body: ConnectSessionRequest,
    nango: NangoClient = Depends(get_nango),
) -> ConnectSessionResponse:
    token = await nango.create_connect_session(
        end_user_id=f"legisgenie-{body.module_id}",
        integration=body.integration,
    )
    return ConnectSessionResponse(token=token)


@router.post("", response_model=ConnectorOut, status_code=201, summary="Register a connection after Connect succeeds")
async def register_connector(
    body: ConnectorCreate,
    _: Principal = Depends(require_manager),
    session: AsyncSession = Depends(get_session),
    nango: NangoClient = Depends(get_nango),
) -> Connector:
    await nango.get_connection(body.integration, body.connection_id)
    connector = Connector(**body.model_dump())
    session.add(connector)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="This connection is already registered")
    await session.refresh(connector)
    return connector


@router.delete("/{connector_id}", status_code=204, summary="Disconnect and remove a connector")
async def delete_connector(
    connector_id: uuid.UUID,
    _: Principal = Depends(require_manager),
    session: AsyncSession = Depends(get_session),
    nango: NangoClient = Depends(get_nango),
) -> Response:
    connector = await session.get(Connector, connector_id)
    if connector is None:
        raise HTTPException(status_code=404, detail="Connector not found")
    await nango.delete_connection(connector.integration, connector.connection_id)
    await session.delete(connector)
    await session.commit()
    return Response(status_code=204)


async def _labels(request: Request, nango: NangoClient) -> dict[str, dict]:
    """Display names and logos for connectors. If Nango is down the list still loads, unlabelled."""
    try:
        providers, integrations = await request.app.state.catalog.get(nango)
    except NangoError:
        return {}
    return integration_labels(providers, integrations)
