"""Tools: fetch Jira issues and score them against SOC 2.

Credentials never live in this code or in workflow history. The fetch tool asks the
LegisGenie backend for the Nango connection's credentials, uses them, and returns
only the issue data.

The backend exposes:
    GET {LEGISGENIE_API_URL}/connections/{integration}/{connection_id}/token
    Header: X-LegisGenie-API-Key: <key>
    -> {"type": "BASIC", "credentials": {"username": "<email>", "password": "<api token>"}}

Environment variables (see .env.example); the agent form can override the first, third and fifth:
    LEGISGENIE_API_URL       Backend base URL (default http://localhost:8000)
    LEGISGENIE_API_KEY       API key sent as X-LegisGenie-API-Key
    NANGO_INTEGRATION        Integration key in Nango (default "jira")
    NANGO_CONNECTION_ID      Nango connection holding the Atlassian email + API token
    ATLASSIAN_BASE_URL       e.g. https://<site>.atlassian.net
"""

from __future__ import annotations

import os
import re
from typing import Any

import httpx
from aetherion_sdk import tool

from .compliance import assess

DEFAULT_API_URL = "http://localhost:8000"
DEFAULT_INTEGRATION = "jira"
PROJECT_KEY = re.compile(r"^[A-Z][A-Z0-9_]{1,9}$")
JIRA_FIELDS = "summary,issuetype,status,priority,created,resolutiondate,duedate,labels"
TIMEOUT = httpx.Timeout(30.0)


class CredentialError(Exception):
    pass


def _setting(override: str | None, env: str, default: str | None = None) -> str:
    value = (override or "").strip() or os.getenv(env, "") or (default or "")
    if not value:
        raise CredentialError(f"{env} is not set (and no value was given in the agent form)")
    return value.rstrip("/")


def _check_key(key: str) -> str:
    key = (key or "").strip().upper()
    if not PROJECT_KEY.match(key):
        raise ValueError(f"Invalid Jira project key: {key!r}")
    return key


async def _jira_client(connection: dict[str, Any]) -> httpx.AsyncClient:
    """Get Basic-auth credentials from the LegisGenie backend and return a ready client."""
    base = _setting(connection.get("backend_api_url"), "LEGISGENIE_API_URL", DEFAULT_API_URL)
    integration = _setting(connection.get("integration"), "NANGO_INTEGRATION", DEFAULT_INTEGRATION)
    connection_id = _setting(connection.get("connection_id"), "NANGO_CONNECTION_ID")
    async with httpx.AsyncClient(timeout=TIMEOUT) as backend:
        resp = await backend.get(
            f"{base}/connections/{integration}/{connection_id}/token",
            headers={
                "X-LegisGenie-API-Key": _setting(None, "LEGISGENIE_API_KEY"),
                "accept": "application/json",
                "ngrok-skip-browser-warning": "1",
            },
        )
    if resp.status_code != 200:
        # Never include the response body: it might contain credentials.
        raise CredentialError(
            f"Token request for {integration}/{connection_id} failed with HTTP {resp.status_code}"
        )
    creds = resp.json().get("credentials") or {}
    if not creds.get("username") or not creds.get("password"):
        raise CredentialError(f"{integration} is not a Basic-auth (email + API token) connection")
    return httpx.AsyncClient(
        base_url=_setting(connection.get("atlassian_url"), "ATLASSIAN_BASE_URL"),
        auth=(creds["username"], creds["password"]),
        headers={"Accept": "application/json"},
        timeout=TIMEOUT,
    )


@tool()
async def fetch_jira_issues(
    project_key: str, connection: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    """Return every issue in a Jira project with the fields the SOC 2 checks need.

    `connection` may override backend_api_url, integration, connection_id and atlassian_url.
    """
    key = _check_key(project_key)
    issues: list[dict[str, Any]] = []
    async with await _jira_client(connection or {}) as jira:
        token = None
        while True:
            params = {
                "jql": f"project = {key} ORDER BY key ASC",
                "fields": JIRA_FIELDS,
                "maxResults": 100,
            }
            if token:
                params["nextPageToken"] = token
            resp = await jira.get("/rest/api/3/search/jql", params=params)
            resp.raise_for_status()
            data = resp.json()
            for item in data.get("issues", []):
                f = item["fields"]
                issues.append(
                    {
                        "key": item["key"],
                        "summary": f.get("summary"),
                        "type": (f.get("issuetype") or {}).get("name"),
                        "status": (f.get("status") or {}).get("name"),
                        "priority": (f.get("priority") or {}).get("name"),
                        "created": f.get("created"),
                        "resolved": f.get("resolutiondate"),
                        "due": f.get("duedate"),
                        "labels": f.get("labels") or [],
                    }
                )
            token = data.get("nextPageToken")
            if not token or data.get("isLast"):
                return issues


@tool()
async def assess_jira_soc2(
    project_key: str, issues: list[dict[str, Any]], as_of: str | None = None
) -> dict[str, Any]:
    """Score Jira evidence against SOC 2 controls and list the gaps with remediation."""
    return assess(_check_key(project_key), issues, as_of)
