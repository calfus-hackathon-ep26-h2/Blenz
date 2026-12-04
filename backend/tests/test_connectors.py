import json

import httpx

from tests.conftest import NANGO_SECRET


def test_connect_session_returns_token_and_sends_integration(make_client, auth_headers):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.read())
        return httpx.Response(200, json={"data": {"token": "sess-123", "expires_at": "later"}})

    with make_client(handler) as client:
        resp = client.post(
            "/connectors/sessions",
            json={"module_id": "it", "integration": "github"},
            headers=auth_headers,
        )

    assert resp.status_code == 200
    assert resp.json() == {"token": "sess-123"}
    assert seen["path"] == "/connect/sessions"
    assert seen["auth"] == f"Bearer {NANGO_SECRET}"
    assert seen["body"]["allowed_integrations"] == ["github"]
    assert seen["body"]["end_user"] == {"id": "legisgenie-it"}


def test_connect_session_requires_key(make_client):
    with make_client(lambda r: httpx.Response(200, json={})) as client:
        resp = client.post("/connectors/sessions", json={"module_id": "it", "integration": "github"})
    assert resp.status_code == 401


def test_connectors_list_is_503_without_database(make_client, auth_headers):
    with make_client(lambda r: httpx.Response(200, json={})) as client:
        resp = client.get("/connectors", params={"module_id": "it"}, headers=auth_headers)
    assert resp.status_code == 503


def test_connect_session_rejects_bad_integration_name(make_client, auth_headers):
    with make_client(lambda r: httpx.Response(200, json={})) as client:
        resp = client.post(
            "/connectors/sessions",
            json={"module_id": "it", "integration": "GitHub!"},
            headers=auth_headers,
        )
    assert resp.status_code == 422
