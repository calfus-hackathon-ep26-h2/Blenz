"""FastAPI application factory.

Run:  uvicorn app.main:app   (or: python -m app)

To add a route:
  1. create app/routes/<name>.py with `router = APIRouter(...)`
  2. import it below and add `app.include_router(<name>.router)` in the ROUTERS section
"""
from contextlib import asynccontextmanager
from typing import Optional

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings, get_settings
from app.routes import connections
from app.services.nango import NangoError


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
        # Startup: one shared HTTP client (connection pool) for the whole process.
        async with httpx.AsyncClient(timeout=settings.nango_timeout_seconds, transport=nango_transport) as http:
            app.state.http = http
            # Add startup work here (before yield), shutdown work after it.
            yield

    app = FastAPI(
        title="LegisGenie backend",
        description="Returns credentials for Nango connections. Authenticate with X-LegisGenie-API-Key.",
        lifespan=lifespan,
    )
    app.state.settings = settings

    # ---- error handlers
    app.add_exception_handler(NangoError, nango_error_handler)

    # ---- ROUTERS: one line per route module
    app.include_router(connections.router)

    return app


app = create_app()
