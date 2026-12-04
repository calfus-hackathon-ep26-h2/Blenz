"""LegisGenie Confluence compliance agent.

Reads every page in a Confluence space, checks that the 15 policy documents a SOC 2
auditor expects exist, are final (not drafts) and were reviewed in the last year, and
returns a score, a PASSED/FAILED status and the gaps with remediation.

Inputs (same four fields as every LegisGenie agent):
  backend_api_url  LegisGenie backend that returns the Confluence credentials from Nango (required)
  connection_id    Nango connection ID for Confluence                                    (required)
  integration      Nango integration key, e.g. "confluence-basic"                        (required)
  extras           everything else, as JSON (or key=value lines), e.g.
                   {"space_key": "GOAT", "as_of": "2026-12-04"}
                   keys: space_key (required), as_of, atlassian_url

Top-level keys (CLI/headless calls) are still accepted; extras override them.
The key "others" is accepted as an alias for "extras".
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any

from aetherion_sdk import agent, toolExecutor

FETCH_TIMEOUT = timedelta(minutes=3)
REQUIRED = ("backend_api_url", "connection_id", "integration")
CONNECTION_KEYS = ("backend_api_url", "connection_id", "integration", "atlassian_url")


def _parse_extras(raw: Any) -> dict[str, Any]:
    """Extras as a dict: accepts a dict, a JSON object string, or key=value / key: value lines."""
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    text = str(raw).strip()
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    out: dict[str, Any] = {}
    for line in text.replace(";", "\n").splitlines():
        for sep in ("=", ":"):
            if sep in line:
                key, value = line.split(sep, 1)
                out[key.strip().strip('"')] = value.strip().strip('"')
                break
    if not out:
        raise ValueError("extras must be a JSON object or key=value lines")
    return out


def _params(payload: dict[str, Any]) -> dict[str, Any]:
    """Merge top-level payload keys with the parsed 'extras' field (extras win)."""
    base = {k: v for k, v in payload.items() if k not in ("extras", "others")}
    return {**base, **_parse_extras(payload.get("extras") or payload.get("others"))}


# execute(tool_name, *args, start_to_close_timeout=...) -> tool result
Execute = Callable[..., Awaitable[Any]]


@agent()
async def legisgenie_confluence(payload: dict[str, Any]) -> dict[str, Any]:
    """Scan a Confluence space for missing, draft or stale SOC 2 policy documents."""
    return await run_assessment(payload, toolExecutor.execute)


async def run_assessment(payload: dict[str, Any], execute: Execute) -> dict[str, Any]:
    """Agent logic, kept separate from the @agent wrapper so it can be tested directly."""
    try:
        params = _params(payload)
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    missing = [k for k in REQUIRED if not str(params.get(k) or "").strip()]
    if missing:
        return {"status": "error", "message": f"Required field(s) missing: {', '.join(missing)}"}
    space_key = str(params.get("space_key") or params.get("input") or "").strip().upper()
    if not space_key:
        return {
            "status": "error",
            "message": 'space_key is required in extras, e.g. {"space_key": "GOAT"}',
        }
    connection = {k: str(params[k]).strip() for k in CONNECTION_KEYS if params.get(k)}

    pages = await execute(
        "fetch_confluence_pages", space_key, connection, start_to_close_timeout=FETCH_TIMEOUT
    )
    report = await execute("assess_confluence_soc2", space_key, pages, params.get("as_of") or None)
    report["connection"] = {
        "integration": connection["integration"],
        "connection_id": connection["connection_id"],
    }
    return report
