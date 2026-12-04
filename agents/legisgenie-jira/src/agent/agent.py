"""LegisGenie Jira compliance agent.

Reads every issue in a Jira project, checks the evidence against SOC 2 controls
(access reviews, offboarding, vulnerability and pen test remediation, training,
change records, data subject requests), and returns a score, a PASSED/FAILED status
and the gaps with remediation.

Inputs (same four fields as every LegisGenie agent):
  backend_api_url  LegisGenie backend that returns the Jira credentials from Nango  (required)
  connection_id    Nango connection ID for Jira                                     (required)
  integration      Nango integration key, e.g. "jira"                               (required)
  extras           everything else, as JSON (or key=value lines), e.g.
                   {"project_key": "GOAT", "as_of": "2026-12-04"}
                   keys: project_key (required), as_of, atlassian_url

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
async def legisgenie_jira(payload: dict[str, Any]) -> dict[str, Any]:
    """Scan a Jira project for SOC 2 evidence gaps."""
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
    project_key = str(params.get("project_key") or params.get("input") or "").strip().upper()
    if not project_key:
        return {
            "status": "error",
            "message": 'project_key is required in extras, e.g. {"project_key": "GOAT"}',
        }
    connection = {k: str(params[k]).strip() for k in CONNECTION_KEYS if params.get(k)}

    issues = await execute(
        "fetch_jira_issues", project_key, connection, start_to_close_timeout=FETCH_TIMEOUT
    )
    report = await execute("assess_jira_soc2", project_key, issues, params.get("as_of") or None)
    report["connection"] = {
        "integration": connection["integration"],
        "connection_id": connection["connection_id"],
    }
    return report
