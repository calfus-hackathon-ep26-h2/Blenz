from app.core.auth import create_token
from tests.conftest import SESSION_SECRET


def user_headers(role: str) -> dict:
    return {"Authorization": f"Bearer {create_token(SESSION_SECRET, 3, role, 5)}"}


def test_projects_need_a_caller(make_client):
    import httpx

    with make_client(lambda r: httpx.Response(200, json={})) as client:
        assert client.get("/projects", params={"module_id": "it"}).status_code == 401
        assert client.post("/projects", json={"module_id": "it", "name": "x"}).status_code == 401


def test_auditor_cannot_create_or_delete_projects(make_client):
    import httpx

    with make_client(lambda r: httpx.Response(200, json={})) as client:
        r = client.post("/projects", json={"module_id": "it", "name": "x"}, headers=user_headers("auditor"))
        assert r.status_code == 403
        r = client.delete("/projects/00000000-0000-0000-0000-000000000000", headers=user_headers("auditor"))
        assert r.status_code == 403


def test_project_name_is_required(make_client, auth_headers):
    import httpx

    with make_client(lambda r: httpx.Response(200, json={})) as client:
        r = client.post("/projects", json={"module_id": "it", "name": ""}, headers=auth_headers)
    assert r.status_code == 422
