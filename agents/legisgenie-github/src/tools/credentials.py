"""GitHub credentials from the LegisGenie backend (which reads them from Nango).

The backend exposes:
    GET {LEGISGENIE_API_URL}/connections/{integration}/{connection_id}/token?force_refresh=false
    Header: X-LegisGenie-API-Key: <key>
    -> {"type": "API_KEY", "token": "ghp_...", "token_type": "Bearer", ...}

Environment variables:
    LEGISGENIE_API_URL       Backend base URL (default http://localhost:8000); the agent's
                             "backend_api_url" field overrides it per run
    LEGISGENIE_API_KEY       API key sent as X-LegisGenie-API-Key (required for Nango)
    NANGO_INTEGRATION        Integration key in Nango (default "github-pat")
    NANGO_CONNECTION_ID      Default connection ID, used when the agent payload has none
    GITHUB_TOKEN             Optional fallback for local testing when no connection is configured

Tokens are cached in memory per worker for a short time and are never returned in tool results.
"""

from __future__ import annotations

import os
import time
from datetime import datetime

import httpx

from . import github_client

DEFAULT_API_URL = "http://localhost:8000"
DEFAULT_INTEGRATION = "github-pat"
CACHE_SECONDS = 300

_cache: dict[tuple[str, str, str], tuple[float, str]] = {}


class CredentialError(Exception):
    pass


def connection_from(payload: dict) -> tuple[str, str]:
    """(integration, connection_id) from the payload, falling back to environment defaults."""
    integration = (
        payload.get("integration") or os.getenv("NANGO_INTEGRATION") or DEFAULT_INTEGRATION
    ).strip()
    connection_id = (payload.get("connection_id") or os.getenv("NANGO_CONNECTION_ID") or "").strip()
    return integration, connection_id


def _expiry(data: dict) -> float:
    """Cache expiry: the token's own expiry (minus a minute) if given, else CACHE_SECONDS."""
    default = time.time() + CACHE_SECONDS
    raw = data.get("expires_at") or data.get("expiresAt")
    if not raw:
        return default
    try:
        ts = datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp()
        return min(default, ts - 60)
    except ValueError:
        return default


async def fetch_token(
    integration: str,
    connection_id: str,
    *,
    force_refresh: bool = False,
    base_url: str | None = None,
) -> str:
    """Ask the LegisGenie backend for the current token of a Nango connection."""
    base = (base_url or os.getenv("LEGISGENIE_API_URL") or DEFAULT_API_URL).rstrip("/")
    key = (base, integration, connection_id)
    hit = _cache.get(key)
    if hit and not force_refresh and hit[0] > time.time():
        return hit[1]

    api_key = os.getenv("LEGISGENIE_API_KEY", "")
    if not api_key:
        raise CredentialError("LEGISGENIE_API_KEY is not set")
    url = f"{base}/connections/{integration}/{connection_id}/token"

    async with httpx.AsyncClient(timeout=20, transport=github_client.TEST_TRANSPORT) as client:
        resp = await client.get(
            url,
            params={"force_refresh": str(force_refresh).lower()},
            headers={"X-LegisGenie-API-Key": api_key, "accept": "application/json"},
        )
    if resp.status_code != 200:
        # Never include the response body: it might contain credentials.
        raise CredentialError(
            f"Token request for {integration}/{connection_id} failed with HTTP {resp.status_code}"
        )
    data = resp.json()
    token = data.get("token") or data.get("access_token")
    if not token:
        raise CredentialError(f"No token in response for {integration}/{connection_id}")
    _cache[key] = (_expiry(data), token)
    return token


async def github_token(payload: dict, *, force_refresh: bool = False) -> tuple[str, str]:
    """Return (token, source). Uses Nango when a connection is configured, else GITHUB_TOKEN."""
    integration, connection_id = connection_from(payload)
    if connection_id:
        token = await fetch_token(
            integration,
            connection_id,
            force_refresh=force_refresh,
            base_url=(payload.get("backend_api_url") or "").strip() or None,
        )
        return token, "nango"
    token = os.getenv("GITHUB_TOKEN", "")
    if token:
        return token, "env"
    raise CredentialError(
        "No GitHub credentials: set connection_id (or NANGO_CONNECTION_ID) for Nango, "
        "or GITHUB_TOKEN for local testing"
    )


def clear_cache() -> None:
    _cache.clear()
