"""FastAPI application factory.

Run:  uvicorn app.main:app   (or: python -m app)

To add a route:
  1. create app/routes/<name>.py with `router = APIRouter(...)`
  2. import it below and add `app.include_router(<name>.router)` in the ROUTERS section
     (it is protected by AuthMiddleware unless its path is in PUBLIC_PATHS)
"""
from contextlib import asynccontextmanager
from typing import Optional

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.auth import HEADER_NAME, AuthMiddleware
from app.core.config import Settings, get_settings
from app.db import create_engine, create_session_factory, create_tables
from app.routes import auth, connections, connectors, projects
from app.services.catalog import CatalogCache
from app.services.nango import NangoError
from app.services.users import ensure_initial_admin


async def nango_error_handler(request: Request, exc: NangoError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


def create_app(
    settings: Optional[Settings] = None,
    nango_transport: Optional[httpx.AsyncBaseTransport] = None,
) -> FastAPI:
    """Build the app. `settings` and `nango_transport` are injectable for tests."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = create_engine(settings.async_database_url) if settings.database_url else None
        app.state.session_factory = None
        if engine is not None:
            await create_tables(engine)
            app.state.session_factory = create_session_factory(engine)
            await ensure_initial_admin(app.state.session_factory, settings)
        try:
            # One shared HTTP client (connection pool) for the whole process.
            async with httpx.AsyncClient(timeout=settings.nango_timeout_seconds, transport=nango_transport) as http:
                app.state.http = http
                yield
        finally:
            if engine is not None:
                await engine.dispose()

    app = FastAPI(
        title="LegisGenie backend",
        description=(
            "Connections to Nango and the connectors table. Agents authenticate with X-LegisGenie-API-Key; "
            "the web app signs in at /auth/login and sends Authorization: Bearer."
        ),
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.catalog = CatalogCache()

    # Added first so it runs inside CORS: preflight OPTIONS requests pass, and 401s still get CORS headers.
    app.add_middleware(AuthMiddleware, settings=settings)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "Authorization", HEADER_NAME],
    )
    app.add_exception_handler(NangoError, nango_error_handler)

    # ---- ROUTERS: one line per route module
    app.include_router(auth.router)
    app.include_router(connections.router)
    app.include_router(connectors.router)
    app.include_router(projects.router)

    return app


app = create_app()
