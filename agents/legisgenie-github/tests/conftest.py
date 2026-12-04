"""Test setup: a stub aetherion_sdk and a fake GitHub API (no network, no real SDK needed)."""

from __future__ import annotations

import sys
import types

import httpx
import pytest

# ---- stub aetherion_sdk (only if the real SDK isn't installed) ---------------------------
try:
    import aetherion_sdk  # noqa: F401
except ImportError:
    sdk = types.ModuleType("aetherion_sdk")
    registry: dict = {}

    def tool():
        def deco(fn):
            registry[fn.__name__] = fn
            return fn

        return deco

    def agent():
        return lambda fn: fn

    class _Executor:
        async def execute(self, name, *args, **kwargs):
            return await registry[name](*args)

    sdk.tool, sdk.agent, sdk.toolExecutor, sdk._registry = tool, agent, _Executor(), registry
    sys.modules["aetherion_sdk"] = sdk


# ---- fake GitHub ------------------------------------------------------------------------
REPO = {
    "name": "api",
    "full_name": "acme/api",
    "default_branch": "main",
    "visibility": "private",
    "private": True,
    "archived": False,
    "fork": False,
    "has_issues": True,
    "security_and_analysis": {
        "secret_scanning": {"status": "enabled"},
        "secret_scanning_push_protection": {"status": "disabled"},
    },
}

FILES = {
    "README.md": "# API\n" + "Service docs. " * 60,
    ".github/workflows/ci.yml": "jobs:\n  test:\n    steps:\n      - run: pytest --cov\n      - uses: github/codeql-action/analyze@v3\n      - run: gitleaks detect\n",
    ".github/dependabot.yml": "version: 2\n",
    ".github/pull_request_template.md": "- [ ] Tests added\n- [ ] Security impact reviewed\n",
    "app/main.py": "from pydantic import BaseModel\nimport sentry_sdk\nimport bcrypt\nSECRET='abcd1234efgh5678'\nrequests.get(url, verify=False)\n",
    "app/settings.py": "SESSION_COOKIE_AGE = 1800\nAWS='AKIAABCDEFGHIJKLMNOP'\n",
    "Dockerfile": "FROM python:latest\nRUN pip install x\n",
    "alembic/versions/001_init.py": "def upgrade():\n    pass\n\ndef downgrade():\n    op.drop_table('x')\n",
    "data/prod_dump.sql": "INSERT INTO users VALUES ('real.person@gmail.com');\n",
    "CHANGELOG.md": "## 1.0\n",
    ".env": "DB_PASSWORD=supersecret\n",
}


def _pr(n, title, body="", approved=True, author="dev1"):
    return {
        "number": n,
        "title": title,
        "body": body,
        "merged_at": "2026-11-20T10:00:00Z",
        "html_url": f"https://github.com/acme/api/pull/{n}",
        "user": {"login": author},
        "merged_by": {"login": "dev2"},
        "head": {"ref": f"branch-{n}"},
        "_approved": approved,
    }


PRS = [
    _pr(1, "ABC-12 add endpoint"),
    _pr(2, "fix typo", approved=False),
    _pr(3, "hotfix: crash", "Fixes #9"),
]


SEEN_AUTH: list[str] = []  # Authorization headers received by the fake GitHub
NANGO = {"stale_first": False}  # when True, first token is rejected by GitHub (tests refresh)


def handler(request: httpx.Request) -> httpx.Response:
    if request.url.host == "legisgenie.test":
        return nango_handler(request)
    auth = request.headers.get("authorization", "")
    SEEN_AUTH.append(auth)
    if auth == "Bearer stale-token":
        return httpx.Response(401, json={"message": "Bad credentials"})
    p = request.url.path
    page = int(request.url.params.get("page", "1"))

    def js(data, status=200):
        return httpx.Response(status, json=data)

    if page > 1:
        return js([])
    if p == "/user":
        return js({"login": "acme"})
    if p == "/orgs/acme":
        return js({"login": "acme", "two_factor_requirement_enabled": True})
    if p == "/orgs/acme/repos":
        return js(
            [
                REPO,
                dict(REPO, name="site", full_name="acme/site", visibility="public", private=False),
            ]
        )
    if p == "/orgs/acme/members":
        if request.url.params.get("filter") == "2fa_disabled":
            return js([])
        role = request.url.params.get("role")
        return js(
            [{"login": "owner1"}]
            if role == "admin"
            else [{"login": "owner1"}, {"login": "dev1"}, {"login": "dev2"}]
        )
    if p == "/orgs/acme/outside_collaborators":
        return js([{"login": "contractor"}])
    if p == "/repos/acme/api":
        return js(REPO)
    if p == "/repos/acme/forked":
        return js(dict(REPO, name="forked", full_name="acme/forked", fork=True))
    if p == "/repos/acme/api/git/trees/main":
        return js({"tree": [{"path": k, "type": "blob", "size": len(v)} for k, v in FILES.items()]})
    if p.startswith("/repos/acme/api/contents/"):
        path = p.split("/contents/", 1)[1]
        return httpx.Response(200, content=FILES[path].encode()) if path in FILES else js({}, 404)
    if p == "/repos/acme/api/branches/main/protection":
        return js(
            {
                "required_pull_request_reviews": {
                    "required_approving_review_count": 1,
                    "dismiss_stale_reviews": True,
                },
                "enforce_admins": {"enabled": False},
                "required_status_checks": {"contexts": ["test"]},
                "allow_force_pushes": {"enabled": False},
                "allow_deletions": {"enabled": False},
            }
        )
    if p == "/repos/acme/api/rules/branches/main":
        return js([])
    if p == "/repos/acme/api/pulls":
        return js(PRS)
    if p.startswith("/repos/acme/api/pulls/") and p.endswith("/reviews"):
        n = int(p.split("/")[5])
        pr = next(x for x in PRS if x["number"] == n)
        return js([{"state": "APPROVED", "user": {"login": "reviewer"}}] if pr["_approved"] else [])
    if p == "/repos/acme/api/actions/runs":
        return js({"workflow_runs": [{"name": "ci", "conclusion": "success"}]})
    if p == "/repos/acme/api/environments":
        return js(
            {
                "environments": [
                    {"name": "staging", "protection_rules": []},
                    {
                        "name": "production",
                        "protection_rules": [
                            {
                                "type": "required_reviewers",
                                "reviewers": [{"reviewer": {"login": "lead"}}],
                            }
                        ],
                        "deployment_branch_policy": {"protected_branches": True},
                    },
                ]
            }
        )
    if p == "/repos/acme/api/releases":
        return js([{"tag_name": "v1.0", "published_at": "2026-11-25T00:00:00Z", "body": "notes"}])
    if p == "/repos/acme/api/vulnerability-alerts":
        return httpx.Response(204)
    if p == "/repos/acme/api/dependabot/alerts":
        return js(
            [
                {
                    "security_advisory": {"severity": "critical"},
                    "created_at": "2026-01-01T00:00:00Z",
                    "dependency": {"package": {"name": "lodash"}},
                    "html_url": "u",
                }
            ]
        )
    if p == "/repos/acme/api/code-scanning/alerts":
        return js([{"rule": {"security_severity_level": "high"}}])
    if p == "/repos/acme/api/secret-scanning/alerts":
        return js([])
    if p == "/repos/acme/api/issues":
        return js(
            [
                {
                    "number": 5,
                    "title": "old bug",
                    "created_at": "2026-01-01T00:00:00Z",
                    "html_url": "u",
                }
            ]
        )
    return js({"message": f"unhandled {p}"}, 404)


def nango_handler(request: httpx.Request) -> httpx.Response:
    if request.headers.get("x-legisgenie-api-key") != "test-key":
        return httpx.Response(401, json={"detail": "bad api key"})
    if request.url.path != "/connections/github-pat/conn-1/token":
        return httpx.Response(404, json={"detail": "unknown connection"})
    refresh = request.url.params.get("force_refresh") == "true"
    token = "stale-token" if NANGO["stale_first"] and not refresh else "nango-token"
    return httpx.Response(200, json={"type": "API_KEY", "token": token, "token_type": "Bearer"})


@pytest.fixture(autouse=True)
def fake_github(monkeypatch, tmp_path):
    from src.tools import credentials, github_client, repo_scanner

    monkeypatch.setenv("GITHUB_TOKEN", "test")
    monkeypatch.setenv("SOC2_REPORT_DIR", str(tmp_path))
    monkeypatch.setattr(github_client, "TEST_TRANSPORT", httpx.MockTransport(handler))
    monkeypatch.setenv("LEGISGENIE_API_URL", "http://legisgenie.test")
    monkeypatch.setenv("LEGISGENIE_API_KEY", "test-key")
    monkeypatch.delenv("NANGO_CONNECTION_ID", raising=False)
    repo_scanner._cache.clear()
    credentials.clear_cache()
    SEEN_AUTH.clear()
    NANGO["stale_first"] = False
    yield
