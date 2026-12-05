"""Tools: fetch Confluence pages and score them against SOC 2.

Credentials never live in this code or in workflow history. The fetch tool asks the
LegisGenie backend for the Nango connection's credentials, uses them, and returns
only page titles, labels and review dates.

The backend exposes:
    GET {LEGISGENIE_API_URL}/connections/{integration}/{connection_id}/token
    Header: X-LegisGenie-API-Key: <key>
    -> {"type": "BASIC", "credentials": {"username": "<email>", "password": "<api token>"}}

Environment variables (see .env.example); the agent form can override the first, third and fifth:
    LEGISGENIE_API_URL       Backend base URL (default http://localhost:8000)
    LEGISGENIE_API_KEY       API key sent as X-LegisGenie-API-Key
    NANGO_INTEGRATION        Integration key in Nango (default "confluence-basic")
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
DEFAULT_INTEGRATION = "confluence-basic"
SPACE_KEY = re.compile(r"^[A-Z][A-Z0-9_]{1,9}$")
LAST_REVIEWED = re.compile(r"Last reviewed:\s*(?:<[^>]+>\s*)*(\d{4}-\d{2}-\d{2})", re.IGNORECASE)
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
    if not SPACE_KEY.match(key):
        raise ValueError(f"Invalid Confluence space key: {key!r}")
    return key


async def _confluence_client(connection: dict[str, Any]) -> httpx.AsyncClient:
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
async def fetch_confluence_pages(
    space_key: str, connection: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    """Return the pages of a Confluence space with their labels and 'Last reviewed' date.

    `connection` may override backend_api_url, integration, connection_id and atlassian_url.
    """
    key = _check_key(space_key)
    pages: list[dict[str, Any]] = []
    async with await _confluence_client(connection or {}) as wiki:
        resp = await wiki.get("/wiki/api/v2/spaces", params={"keys": key})
        resp.raise_for_status()
        spaces = resp.json().get("results", [])
        if not spaces:
            return pages
        url: str | None = (
            f"/wiki/api/v2/spaces/{spaces[0]['id']}/pages?limit=100&body-format=storage"
        )
        while url:
            resp = await wiki.get(url)
            resp.raise_for_status()
            data = resp.json()
            for page in data.get("results", []):
                labels_resp = await wiki.get(f"/wiki/api/v2/pages/{page['id']}/labels")
                labels_resp.raise_for_status()
                body = ((page.get("body") or {}).get("storage") or {}).get("value", "")
                match = LAST_REVIEWED.search(body)
                pages.append(
                    {
                        "id": page["id"],
                        "title": page["title"],
                        "labels": [lbl["name"] for lbl in labels_resp.json().get("results", [])],
                        "last_reviewed": match.group(1) if match else None,
                    }
                )
            url = (data.get("_links") or {}).get("next")
    return pages


@tool()
async def assess_confluence_soc2(
    space_key: str, pages: list[dict[str, Any]], as_of: str | None = None
) -> dict[str, Any]:
    """Score Confluence policy documents against SOC 2 and list the gaps with remediation."""
    return assess(_check_key(space_key), pages, as_of)
