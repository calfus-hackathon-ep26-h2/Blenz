from fastapi import Request

from app.services.nango import NangoClient


def get_nango(request: Request) -> NangoClient:
    """Per-request Nango client, sharing the app-wide HTTP connection pool."""
    settings = request.app.state.settings
    return NangoClient(
        http=request.app.state.http,
        base_url=settings.nango_base_url,
        secret_key=settings.nango_secret_key,
    )
