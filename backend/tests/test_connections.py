import httpx

from tests.conftest import API_KEY, NANGO_SECRET

URL = "/connections/github/conn-1/token"


def nango_returning(credentials: dict):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"credentials": credentials})
    return handler


def test_missing_key_is_rejected(make_client):
    with make_client(nango_returning({})) as client:
        assert client.get(URL).status_code == 401


def test_wrong_key_is_rejected(make_client):
    with make_client(nango_returning({})) as client:
        r = client.get(URL, headers={"X-LegisGenie-API-Key": "nope"})
        assert r.status_code == 401


def test_non_ascii_key_is_rejected_not_crashed(make_client):
    with make_client(nango_returning({})) as client:
        r = client.get(URL, headers={"X-LegisGenie-API-Key": "ключ".encode("utf-8")})
        assert r.status_code == 401


def test_unconfigured_backend_refuses_everything(make_client):
    with make_client(nango_returning({}), api_key="") as client:
        r = client.get(URL, headers={"X-LegisGenie-API-Key": ""})
        assert r.status_code == 503


def test_oauth_connection_returns_token_and_never_refresh_token(make_client, auth_headers):
    creds = {"type": "OAUTH2", "access_token": "at-1", "refresh_token": "rt-secret", "expires_at": "2030-01-01T00:00:00Z"}
    with make_client(nango_returning(creds)) as client:
        r = client.get(URL, headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["token"] == "at-1"
    assert body["token_type"] == "Bearer"
    assert body["expires_at"] == "2030-01-01T00:00:00Z"
    assert body["integration"] == "github" and body["connection_id"] == "conn-1"
    assert "rt-secret" not in r.text


def test_api_key_connection_returns_token(make_client, auth_headers):
    with make_client(nango_returning({"type": "API_KEY", "apiKey": "ghp_x"})) as client:
        r = client.get(URL, headers=auth_headers)
    assert r.json()["token"] == "ghp_x"


def test_other_credential_types_return_fields(make_client, auth_headers):
    creds = {"type": "BASIC", "username": "u", "password": "p"}
    with make_client(nango_returning(creds)) as client:
        r = client.get(URL, headers=auth_headers)
    body = r.json()
    assert "token" not in body
    assert body["credentials"] == {"username": "u", "password": "p"}


def test_unknown_connection_is_404(make_client, auth_headers):
    def handler(request):
        return httpx.Response(404, json={"error": "not found"})
    with make_client(handler) as client:
        r = client.get(URL, headers=auth_headers)
    assert r.status_code == 404
    assert "conn-1" in r.json()["detail"]


def test_nango_is_called_with_secret_and_integration(make_client, auth_headers):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers["authorization"]
        seen["path"] = request.url.path
        seen["params"] = dict(request.url.params)
        return httpx.Response(200, json={"credentials": {"type": "API_KEY", "apiKey": "k"}})

    with make_client(handler) as client:
        client.get(URL + "?force_refresh=true", headers=auth_headers)
    assert seen["auth"] == f"Bearer {NANGO_SECRET}"
    assert seen["path"] == "/connection/conn-1"
    assert seen["params"] == {"provider_config_key": "github", "force_refresh": "true"}


def test_nango_unreachable_is_502(make_client, auth_headers):
    def handler(request):
        raise httpx.ConnectError("down")
    with make_client(handler) as client:
        r = client.get(URL, headers=auth_headers)
    assert r.status_code == 502
