from contextlib import contextmanager
from typing import Callable, Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

API_KEY = "test-legisgenie-key"
SESSION_SECRET = "test-session-secret"
NANGO_SECRET = "test-nango-secret"


@contextmanager
def build_client(handler: Callable[[httpx.Request], httpx.Response], api_key: str = API_KEY) -> Iterator[TestClient]:
    """TestClient whose Nango calls are answered by `handler` instead of a real server."""
    settings = Settings(
        _env_file=None,
        nango_host="http://nango.test",
        nango_secret_key=NANGO_SECRET,
        legisgenie_api_key=api_key,
        session_secret=SESSION_SECRET,
    )
    app = create_app(settings=settings, nango_transport=httpx.MockTransport(handler))
    with TestClient(app) as client:
        yield client


@pytest.fixture
def make_client():
    return build_client


@pytest.fixture
def auth_headers() -> dict:
    return {"X-LegisGenie-API-Key": API_KEY}
