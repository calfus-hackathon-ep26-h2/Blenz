"""Small async GitHub REST client used by the SOC 2 tools.

Reads configuration from environment variables:
    GITHUB_TOKEN     Personal access token or GitHub App token (required).
                     Needs read access to repo contents, pull requests, issues,
                     administration (branch protection) and security events,
                     plus read:org for organisation checks.
    GITHUB_API_URL   API base URL (default https://api.github.com; set this for
                     GitHub Enterprise Server, e.g. https://ghe.example.com/api/v3).
"""

from __future__ import annotations

import asyncio
import os
import random
from typing import Any

import httpx

DEFAULT_API = "https://api.github.com"

# Tests can set this to an httpx.MockTransport.
TEST_TRANSPORT: httpx.AsyncBaseTransport | None = None


class GitHubError(Exception):
    def __init__(self, status: int, message: str, url: str = ""):
        super().__init__(f"GitHub API {status}: {message} ({url})")
        self.status = status
        self.url = url


class GitHubClient:
    def __init__(
        self, token: str | None = None, base_url: str | None = None, timeout: float = 30.0
    ):
        self.token = token or os.getenv("GITHUB_TOKEN", "")
        if not self.token:
            raise GitHubError(401, "GITHUB_TOKEN is not set")
        self.base_url = (base_url or os.getenv("GITHUB_API_URL") or DEFAULT_API).rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            transport=TEST_TRANSPORT,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "legisgenie-soc2-agent",
            },
        )

    async def __aenter__(self) -> GitHubClient:
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self._client.aclose()

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        accept: str | None = None,
        retries: int = 4,
    ) -> httpx.Response:
        headers = {"Accept": accept} if accept else None
        for attempt in range(retries + 1):
            resp = await self._client.request(method, path, params=params, headers=headers)
            rate_limited = resp.status_code == 429 or (
                resp.status_code == 403 and resp.headers.get("x-ratelimit-remaining") == "0"
            )
            if (rate_limited or resp.status_code >= 500) and attempt < retries:
                wait = float(resp.headers.get("retry-after", 2**attempt))
                await asyncio.sleep(min(wait, 60) + random.random())
                continue
            return resp
        return resp

    async def get(
        self,
        path: str,
        params: dict | None = None,
        *,
        allow_404: bool = False,
        accept: str | None = None,
    ) -> Any:
        """GET JSON. Returns None for 404 when allow_404 is True."""
        resp = await self.request("GET", path, params=params, accept=accept)
        if resp.status_code == 404 and allow_404:
            return None
        if resp.status_code == 204:
            return {}
        if resp.status_code >= 400:
            try:
                msg = resp.json().get("message", resp.text)
            except Exception:
                msg = resp.text
            raise GitHubError(resp.status_code, msg[:300], path)
        return resp.json()

    async def status(self, path: str) -> int:
        """Return only the HTTP status code (useful for 204/404 'is enabled' endpoints)."""
        return (await self.request("GET", path)).status_code

    async def paginate(
        self,
        path: str,
        params: dict | None = None,
        *,
        max_items: int = 1000,
        key: str | None = None,
    ) -> list[Any]:
        """Follow page numbers until results run out or max_items is reached."""
        params = dict(params or {})
        params.setdefault("per_page", 100)
        items: list[Any] = []
        page = 1
        while len(items) < max_items:
            params["page"] = page
            data = await self.get(path, params)
            batch = data.get(key, []) if key and isinstance(data, dict) else data
            if not batch:
                break
            items.extend(batch)
            if len(batch) < params["per_page"]:
                break
            page += 1
        return items[:max_items]

    async def get_text(
        self, owner: str, repo: str, path: str, ref: str | None = None
    ) -> str | None:
        """Raw file content as text, or None if missing/binary."""
        params = {"ref": ref} if ref else None
        resp = await self.request(
            "GET",
            f"/repos/{owner}/{repo}/contents/{path}",
            params=params,
            accept="application/vnd.github.raw+json",
        )
        if resp.status_code != 200:
            return None
        try:
            return resp.content.decode("utf-8")
        except UnicodeDecodeError:
            return None
