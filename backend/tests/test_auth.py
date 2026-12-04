import httpx

from app.core.auth import Principal, create_token, read_token
from app.core.passwords import hash_password, verify_password
from tests.conftest import SESSION_SECRET

CONNECTORS = "/connectors"


def user_headers(role: str, user_id: int = 7, ttl_minutes: int = 5) -> dict:
    token = create_token(SESSION_SECRET, user_id, role, ttl_minutes)
    return {"Authorization": f"Bearer {token}"}


def no_calls(request: httpx.Request) -> httpx.Response:
    raise AssertionError("Nango should not be called")


def test_every_protected_route_needs_a_caller(make_client):
    with make_client(no_calls) as client:
        assert client.get(CONNECTORS, params={"module_id": "it"}).status_code == 401
        assert client.get("/connections/github/c1/token").status_code == 401


def test_garbage_or_tampered_token_is_rejected(make_client):
    good = create_token(SESSION_SECRET, 1, "admin", 5)
    tampered = good[:-2] + ("AA" if not good.endswith("AA") else "BB")
    with make_client(no_calls) as client:
        for header in ("Bearer nonsense", f"Bearer {tampered}", "Basic abc"):
            r = client.get(CONNECTORS, params={"module_id": "it"}, headers={"Authorization": header})
            assert r.status_code == 401, header


def test_user_token_passes_auth_and_reaches_route(make_client):
    with make_client(no_calls) as client:
        r = client.get(CONNECTORS, params={"module_id": "it"}, headers=user_headers("auditor"))
    assert r.status_code == 503  # auth passed; no DATABASE_URL in tests


def test_agents_endpoint_refuses_user_tokens(make_client):
    with make_client(no_calls) as client:
        r = client.get("/connections/github/c1/token", headers=user_headers("admin"))
    assert r.status_code == 403


def test_auditor_cannot_register_a_connector(make_client):
    body = {"module_id": "it", "integration": "github", "connection_id": "c1", "name": "x"}
    with make_client(no_calls) as client:
        r = client.post(CONNECTORS, json=body, headers=user_headers("auditor"))
    assert r.status_code == 403


def test_preflight_passes_without_auth(make_client):
    with make_client(no_calls) as client:
        r = client.options(
            CONNECTORS,
            headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
        )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_login_needs_a_database(make_client):
    with make_client(no_calls) as client:
        r = client.post("/auth/login", json={"email": "a@b.co", "password": "x"})
    assert r.status_code == 503


def test_token_roundtrip_and_expiry():
    principal = read_token(SESSION_SECRET, create_token(SESSION_SECRET, 42, "compliance_manager", 5))
    assert principal == Principal(kind="user", user_id=42, role="compliance_manager")
    assert read_token(SESSION_SECRET, create_token(SESSION_SECRET, 42, "admin", -1)) is None
    assert read_token("other-secret", create_token(SESSION_SECRET, 42, "admin", 5)) is None


def test_password_hash_roundtrip():
    stored = hash_password("correct horse")
    assert verify_password("correct horse", stored)
    assert not verify_password("wrong", stored)
    assert not verify_password("x", "not-a-hash")
