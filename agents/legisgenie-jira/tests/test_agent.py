"""Agent inputs: the four standard fields, with the project key inside extras."""

import asyncio

from src.agent.agent import _parse_extras, run_assessment

FORM = {
    "backend_api_url": "https://example.ngrok-free.dev",
    "connection_id": "conn-123",
    "integration": "jira",
}


def fake_execute(calls):
    async def execute(name, *args, **kwargs):
        calls.append((name, args))
        if name == "fetch_jira_issues":
            return [{"key": "GOAT-1"}]
        return {"score": 19.0, "status": "FAILED", "findings": []}

    return execute


def run(payload, calls=None):
    return asyncio.run(run_assessment(payload, fake_execute([] if calls is None else calls)))


def test_extras_json_supplies_project_and_date():
    calls = []
    report = run({**FORM, "extras": '{"project_key": "goat", "as_of": "2026-12-04"}'}, calls)
    assert report["status"] == "FAILED"
    fetch, assess = calls
    assert fetch == (
        "fetch_jira_issues",
        ("GOAT", {"backend_api_url": FORM["backend_api_url"], "connection_id": "conn-123",
                  "integration": "jira"}),
    )  # fmt: skip
    assert assess[1][0] == "GOAT" and assess[1][2] == "2026-12-04"
    assert report["connection"] == {"integration": "jira", "connection_id": "conn-123"}


def test_extras_key_value_lines_are_accepted():
    assert _parse_extras("project_key=GOAT\nas_of: 2026-12-04") == {
        "project_key": "GOAT",
        "as_of": "2026-12-04",
    }


def test_missing_required_field_is_reported():
    report = run({"backend_api_url": "x", "extras": '{"project_key": "GOAT"}'})
    assert report["status"] == "error"
    assert "connection_id" in report["message"] and "integration" in report["message"]


def test_missing_project_key_is_reported():
    report = run(dict(FORM))
    assert report["status"] == "error"
    assert "project_key" in report["message"]


def test_bad_extras_is_reported():
    report = run({**FORM, "extras": "not json at all"})
    assert report["status"] == "error"
