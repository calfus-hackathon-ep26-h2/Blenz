"""SOC 2 Git compliance agent.

Scans the Git repositories of an organisation (or user) against the Development
department's SOC 2 controls (SOC2_Dept_Development.xlsx) and produces a per-control
report with findings and the manual evidence still needed.

Trigger form has four fields:
  backend_api_url  LegisGenie backend that returns the GitHub token from Nango   (required)
  connection_id    Nango connection ID for GitHub                                  (required)
  integration      Nango integration key, e.g. "github-pat"                        (required)
  extras           everything else, as JSON (or key=value lines), e.g.
                   {"owner": "Hari2352428", "repos": "pharmalink-api", "lookback_days": 90,
                    "control_ids": "CM-03"}
Top-level keys (CLI/headless calls) are still accepted; extras override them.
The key "others" is accepted as an alias for "extras".

Flow:
  1. load_controls       – control list (bundled or uploaded Excel), optional filter
  2. list_repositories   – repos to scan
  3. org-level tools     – once per owner (access review, 2FA, public repos)
  4. repo-level tools    – every mapped check for every repo (bounded concurrency)
  5. build_compliance_report – per-control status, Markdown and Excel report
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any

from aetherion_sdk import agent, toolExecutor

ORG_TOOLS = {"review_org_access", "check_org_mfa", "check_repo_visibility"}
MAX_PARALLEL_CHECKS = 10
CHECK_TIMEOUT = timedelta(minutes=10)


def _as_list(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [v.strip() for v in str(value).replace("\n", ",").split(",") if v.strip()]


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
    merged = {**base, **_parse_extras(payload.get("extras") or payload.get("others"))}
    for flag in ("include_archived", "include_forks"):
        if isinstance(merged.get(flag), str):
            merged[flag] = merged[flag].strip().lower() in ("1", "true", "yes", "y")
    return merged


# execute(tool_name, argument, start_to_close_timeout=...) -> tool result
Execute = Callable[..., Awaitable[Any]]


@agent()
async def legisgenie_github(payload: dict[str, Any]) -> dict:
    """Scan Git repositories for SOC 2 Development control issues."""
    return await run_scan(payload, toolExecutor.execute)


async def run_scan(payload: dict[str, Any], execute: Execute) -> dict:
    """Agent logic, kept separate from the @agent wrapper so it can be tested directly."""
    try:
        payload = _params(payload)
    except ValueError as e:
        return {"status": "error", "message": str(e)}
    # Optional: when empty, the owner is the account that owns the GitHub token.
    required = ("backend_api_url", "connection_id", "integration")
    missing = [k for k in required if not str(payload.get(k) or "").strip()]
    if missing:
        return {"status": "error", "message": f"Required field(s) missing: {', '.join(missing)}"}
    owner = str(payload.get("owner") or payload.get("input") or "").strip()
    lookback_days = int(payload.get("lookback_days") or 90)

    # 1. Controls
    controls_res = await execute(
        "load_controls",
        {"file": payload.get("controls_file"), "control_ids": _as_list(payload.get("control_ids"))},
    )
    controls = controls_res["controls"]
    tools_needed = sorted({t for c in controls for t in c.get("tools", [])})

    # Nango connection used by every tool to get the GitHub token (no token passes through here).
    creds = {
        k: str(payload[k]).strip()
        for k in ("backend_api_url", "connection_id", "integration")
        if payload.get(k)
    }

    # 2. Repositories
    repos_res = await execute(
        "list_repositories",
        {
            "owner": owner,
            "repos": _as_list(payload.get("repos")),
            "include_archived": bool(payload.get("include_archived")),
            "include_forks": bool(payload.get("include_forks")),
            **creds,
        },
        start_to_close_timeout=timedelta(minutes=5),
    )
    if repos_res.get("error"):
        return {"status": "error", "message": repos_res["error"]}
    owner = repos_res.get("owner") or owner
    repos = [r["name"] for r in repos_res["repositories"]]
    if not repos:
        return {"status": "error", "owner": owner, "message": "No repositories found to scan."}

    # 3 + 4. Run checks with bounded concurrency
    sem = asyncio.Semaphore(MAX_PARALLEL_CHECKS)
    options = {
        k: payload[k]
        for k in (
            "min_approvals",
            "max_prs",
            "ticket_pattern",
            "bug_label",
            "allowed_public_repos",
            "max_admins",
        )
        if payload.get(k)
    }

    async def run(tool_name: str, repo: str | None) -> dict:
        args = {"owner": owner, "lookback_days": lookback_days, **creds, **options}
        if repo:
            args["repo"] = repo
        async with sem:
            try:
                return await execute(tool_name, args, start_to_close_timeout=CHECK_TIMEOUT)
            except Exception as e:  # tool crashed or timed out – keep going
                return {
                    "check": tool_name,
                    "control_ids": [],
                    "repo": f"{owner}/{repo}" if repo else owner,
                    "status": "error",
                    "summary": f"tool failed: {e!r}"[:300],
                    "findings": [],
                    "evidence": {},
                }

    jobs = [run(t, None) for t in tools_needed if t in ORG_TOOLS]
    jobs += [run(t, r) for r in repos for t in tools_needed if t not in ORG_TOOLS]
    results = await asyncio.gather(*jobs)

    # Tools that failed before returning control IDs: attach IDs from the mapping.
    for r in results:
        if not r.get("control_ids"):
            r["control_ids"] = [
                c["control_id"] for c in controls if r.get("check") in c.get("tools", [])
            ]

    # 5. Report
    report = await execute(
        "build_compliance_report",
        {"controls": controls, "results": results, "owner": owner, "lookback_days": lookback_days},
        start_to_close_timeout=timedelta(minutes=5),
    )

    return {
        "status": "success",
        "owner": owner,
        "repositories_scanned": repos,
        "controls_source": controls_res["source"],
        "controls_evaluated": len(controls),
        "summary": report["summary"],
        "excel_report": report["excel_report"],
        "report_markdown": report["report_markdown"],
        "controls": report["controls"],
    }
