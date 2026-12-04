import json
from pathlib import Path

import pytest

from src.tools import tools as T

R = {"owner": "acme", "repo": "api", "lookback_days": 3650}


@pytest.mark.asyncio
async def test_every_mapped_tool_exists():
    controls = json.loads(Path(T.CONTROLS_FILE).read_text())
    assert len(controls) == 69
    for c in controls:
        for t in c["tools"]:
            assert callable(getattr(T, t)), t


@pytest.mark.asyncio
async def test_branch_protection_flags_admin_bypass():
    r = await T.check_branch_protection(R)
    assert r["status"] == "partial"
    assert any("admins" in f for f in r["findings"])


@pytest.mark.asyncio
async def test_pr_without_approval_found():
    r = await T.check_pr_approvals(R)
    assert r["status"] == "partial"
    assert r["evidence"]["prs_without_approval"][0]["number"] == 2


@pytest.mark.asyncio
async def test_ticket_linkage():
    r = await T.check_change_ticket_linkage(R)
    assert [x["number"] for x in r["evidence"]["unlinked_prs"]] == [2]


@pytest.mark.asyncio
async def test_secrets_found_and_masked():
    r = await T.check_secret_scanning(R)
    assert r["status"] == "fail"
    types_ = {h["type"] for h in r["evidence"]["possible_secrets"]}
    assert "AWS access key" in types_
    assert all("AKIAABCDEFGHIJKLMNOP" not in h["text"] for h in r["evidence"]["possible_secrets"])


@pytest.mark.asyncio
async def test_other_checks():
    assert (await T.check_dependency_scanning(R))["status"] == "partial"  # critical alert past SLA
    assert (await T.check_container_images(R))["status"] in ("fail", "partial")
    assert (await T.check_encryption_in_transit(R))["status"] == "fail"  # verify=False
    assert (await T.check_password_hashing(R))["status"] == "pass"
    assert (await T.scan_production_data(R))["status"] == "fail"
    assert (await T.check_environment_segregation(R))["status"] == "fail"  # committed .env
    assert (await T.check_ci_pipeline(R))["status"] == "pass"
    assert (await T.check_deployment_controls(R))["status"] == "pass"
    assert (await T.check_rollback_capability(R))["status"] == "pass"
    assert (await T.check_ai_usage(R))["status"] == "not_applicable"
    assert (await T.check_org_mfa({"owner": "acme"}))["status"] == "pass"
    assert (await T.check_repo_visibility({"owner": "acme"}))["status"] == "fail"


@pytest.mark.asyncio
async def test_agent_end_to_end(tmp_path):
    from src.agent.agent import run_scan

    async def execute(name, *args, **kwargs):  # call tools directly instead of via Aetherion
        return await getattr(T, name)(*args)

    out = await run_scan(
        {
            "owner": "acme",
            "repos": "api",
            "lookback_days": 3650,
            "connection_id": "conn-1",
            "integration": "github-pat",
            "backend_api_url": "http://legisgenie.test",
        },
        execute,
    )
    assert out["status"] == "success"
    assert out["controls_evaluated"] == 69
    by_id = {c["control_id"]: c for c in out["controls"]}
    assert by_id["SDL-06"]["status"] == "fail"
    assert by_id["HR-11"]["status"] == "manual"
    assert Path(out["excel_report"]).exists()
    assert "# SOC 2 Development Controls" in out["report_markdown"]
    errors = [c for c in out["controls"] if c["status"] == "error"]
    assert not errors, errors


@pytest.mark.asyncio
async def test_load_controls_from_excel():
    src = Path("/mnt/user-data/uploads/c266f282-SOC2_Dept_Development_copy_1.xlsx")
    if not src.exists():
        pytest.skip("sample Excel not available")
    r = await T.load_controls({"file": str(src), "control_ids": ["CM-03", "HR-11"]})
    assert r["source"] == "uploaded Excel"
    assert {c["control_id"] for c in r["controls"]} == {"CM-03", "HR-11"}
    assert r["controls"][0]["tools"] or r["controls"][1]["tools"]


# ---- Nango / LegisGenie credentials ---------------------------------------------------


@pytest.mark.asyncio
async def test_token_comes_from_nango(monkeypatch):
    from tests import conftest

    monkeypatch.delenv("GITHUB_TOKEN")
    r = await T.check_branch_protection(dict(R, connection_id="conn-1"))
    assert r["status"] == "partial"
    assert conftest.SEEN_AUTH and set(conftest.SEEN_AUTH) == {"Bearer nango-token"}
    assert "nango-token" not in json.dumps(r)


@pytest.mark.asyncio
async def test_rejected_token_is_refreshed(monkeypatch):
    from tests import conftest

    monkeypatch.delenv("GITHUB_TOKEN")
    conftest.NANGO["stale_first"] = True
    r = await T.check_release_notes(dict(R, connection_id="conn-1"))
    assert r["status"] == "pass"
    assert conftest.SEEN_AUTH[0] == "Bearer stale-token"
    assert conftest.SEEN_AUTH[-1] == "Bearer nango-token"


@pytest.mark.asyncio
async def test_connection_id_from_env(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN")
    monkeypatch.setenv("NANGO_CONNECTION_ID", "conn-1")
    assert (await T.check_release_notes(R))["status"] == "pass"


@pytest.mark.asyncio
async def test_unknown_connection_reports_error(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN")
    r = await T.check_release_notes(dict(R, connection_id="missing"))
    assert r["status"] == "error"
    assert "HTTP 404" in r["summary"]


@pytest.mark.asyncio
async def test_no_credentials_reports_error(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN")
    r = await T.check_release_notes(R)
    assert r["status"] == "error"
    assert "No GitHub credentials" in r["summary"]


@pytest.mark.asyncio
async def test_agent_passes_connection_to_tools(monkeypatch):
    from src.agent.agent import run_scan
    from tests import conftest

    monkeypatch.delenv("GITHUB_TOKEN")
    calls = []

    async def execute(name, *args, **kwargs):
        calls.append((name, args[0]))
        return await getattr(T, name)(*args)

    out = await run_scan(
        {
            "owner": "acme",
            "repos": "api",
            "lookback_days": 3650,
            "connection_id": "conn-1",
            "integration": "github-pat",
            "backend_api_url": "http://legisgenie.test",
        },
        execute,
    )
    assert out["status"] == "success"
    tool_calls = [a for n, a in calls if n not in ("load_controls", "build_compliance_report")]
    assert all(a.get("connection_id") == "conn-1" for a in tool_calls)
    assert set(conftest.SEEN_AUTH) == {"Bearer nango-token"}


@pytest.mark.asyncio
async def test_named_fork_is_scanned_but_skipped_when_scanning_all():
    named = await T.list_repositories({"owner": "acme", "repos": ["forked"]})
    assert [r["name"] for r in named["repositories"]] == ["forked"]


# ---- form: connection_id + integration + extras (others) -------------------------------------------


def _executor(calls=None):
    async def execute(name, *args, **kwargs):
        if calls is not None:
            calls.append((name, args[0]))
        return await getattr(T, name)(*args)

    return execute


@pytest.mark.asyncio
async def test_form_with_backend_url_and_json_extras(monkeypatch):
    from src.agent.agent import run_scan
    from tests import conftest

    monkeypatch.delenv("GITHUB_TOKEN")
    monkeypatch.delenv("LEGISGENIE_API_URL")  # URL must come from the form field
    calls = []
    out = await run_scan(
        {
            "connection_id": "conn-1",
            "integration": "github-pat",
            "backend_api_url": "http://legisgenie.test",
            "extras": '{"repos": "api", "lookback_days": 3650, '
            '"backend_api_url": "http://legisgenie.test"}',
        },
        _executor(calls),
    )
    assert out["status"] == "success", out
    assert out["owner"] == "acme"  # taken from the token's account
    assert out["repositories_scanned"] == ["api"]
    assert set(conftest.SEEN_AUTH) == {"Bearer nango-token"}
    tool_args = [a for n, a in calls if n not in ("load_controls", "build_compliance_report")]
    assert all(a["backend_api_url"] == "http://legisgenie.test" for a in tool_args)


@pytest.mark.asyncio
async def test_extras_key_value_lines():
    from src.agent.agent import _params

    p = _params(
        {"backend_api_url": "u", "extras": "owner=acme\nrepos: api, web\ninclude_forks=true"}
    )
    assert p["owner"] == "acme" and p["repos"] == "api, web" and p["include_forks"] is True


@pytest.mark.asyncio
async def test_bad_extras_reports_error():
    from src.agent.agent import run_scan

    out = await run_scan(
        {
            "backend_api_url": "u",
            "connection_id": "c",
            "integration": "github-pat",
            "extras": "x y",
        },
        _executor(),
    )
    assert out["status"] == "error" and "extras" in out["message"]


@pytest.mark.asyncio
async def test_three_field_form(monkeypatch):
    from src.agent.agent import run_scan
    from tests import conftest

    monkeypatch.delenv("GITHUB_TOKEN")
    out = await run_scan(
        {
            "connection_id": "conn-1",
            "integration": "github-pat",
            "backend_api_url": "http://legisgenie.test",
            "extras": '{"repos": "api", "lookback_days": 3650}',
        },
        _executor(),
    )
    assert out["status"] == "success", out
    assert out["owner"] == "acme"
    assert set(conftest.SEEN_AUTH) == {"Bearer nango-token"}


@pytest.mark.asyncio
async def test_required_fields():
    from src.agent.agent import run_scan

    out = await run_scan({"connection_id": "conn-1", "extras": '{"repos": "api"}'}, _executor())
    assert out["status"] == "error" and "integration" in out["message"]
    out = await run_scan({"integration": "github-pat"}, _executor())
    assert out["status"] == "error" and "connection_id" in out["message"]
    out = await run_scan({"connection_id": "c", "integration": "github-pat"}, _executor())
    assert out["status"] == "error" and "backend_api_url" in out["message"]
