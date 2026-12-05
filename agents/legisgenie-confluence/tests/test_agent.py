"""Agent inputs: the four standard fields, with the project key inside extras."""

import asyncio

from src.agent.agent import _parse_extras, run_assessment

FORM = {
    "backend_api_url": "https://example.ngrok-free.dev",
    "connection_id": "conn-123",
    "integration": "confluence-basic",
}


def fake_execute(calls):
    async def execute(name, *args, **kwargs):
        calls.append((name, args))
        if name == "fetch_confluence_pages":
            return [{"key": "Architecture"}]
        return {"score": 0.0, "status": "FAILED", "findings": []}

    return execute


def run(payload, calls=None):
    return asyncio.run(run_assessment(payload, fake_execute([] if calls is None else calls)))


def test_extras_json_supplies_project_and_date():
    calls = []
    report = run({**FORM, "extras": '{"space_key": "goat", "as_of": "2026-12-04"}'}, calls)
    assert report["status"] == "FAILED"
    fetch, assess = calls
    assert fetch == (
        "fetch_confluence_pages",
        ("GOAT", {"backend_api_url": FORM["backend_api_url"], "connection_id": "conn-123",
                  "integration": "confluence-basic"}),
    )  # fmt: skip
    assert assess[1][0] == "GOAT" and assess[1][2] == "2026-12-04"
    assert report["connection"] == {"integration": "confluence-basic", "connection_id": "conn-123"}


def test_extras_key_value_lines_are_accepted():
    assert _parse_extras("space_key=GOAT\nas_of: 2026-12-04") == {
        "space_key": "GOAT",
        "as_of": "2026-12-04",
    }


def test_missing_required_field_is_reported():
    report = run({"backend_api_url": "x", "extras": '{"space_key": "GOAT"}'})
    assert report["status"] == "error"
    assert "connection_id" in report["message"] and "integration" in report["message"]


def test_missing_space_key_is_reported():
    report = run(dict(FORM))
    assert report["status"] == "error"
    assert "space_key" in report["message"]


def test_bad_extras_is_reported():
    report = run({**FORM, "extras": "not json at all"})
    assert report["status"] == "error"
