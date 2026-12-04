"""SOC 2 (Development department) evidence tools.

One tool per check. Each repo-level tool takes a payload like
    {"owner": "my-org", "repo": "my-repo", "lookback_days": 90}
and each org-level tool takes {"owner": "my-org"}.
Every tool also accepts "backend_api_url", "connection_id" and "integration" (default "github-pat"):
the GitHub token is then fetched from Nango through the LegisGenie backend (see credentials.py).
Without a connection ID, GITHUB_TOKEN from the environment is used (local testing).

Every tool returns the standard result from repo_scanner.result():
    {check, control_ids, repo, status, summary, findings, evidence}
with status one of: pass | fail | partial | not_applicable | error | manual.
The control IDs come from SOC2_Dept_Development (Controls sheet); see controls.json.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from aetherion_sdk import tool

from .credentials import CredentialError, github_token
from .github_client import GitHubClient, GitHubError
from .repo_scanner import (
    RepoSnapshot,
    get_snapshot,
    read_files,
    result,
    search_code,
    status_from,
)

CONTROLS_FILE = Path(__file__).with_name("controls.json")
TICKET_RX = re.compile(r"\b[A-Z][A-Z0-9]{1,9}-\d+\b|(?<![\w/])#\d+\b")


# --------------------------------------------------------------------------- helpers


def _since(payload: dict) -> datetime:
    days = int(payload.get("lookback_days") or 90)
    return datetime.now(timezone.utc) - timedelta(days=days)


def _parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


async def _with_github(payload: dict, work: Callable[[GitHubClient], Awaitable[Any]]) -> Any:
    """Run work(gh) with a client authenticated from Nango (or GITHUB_TOKEN).

    If GitHub rejects a Nango token with 401, ask Nango for a refreshed token and retry once.
    """
    token, source = await github_token(payload)
    try:
        async with GitHubClient(token=token) as gh:
            return await work(gh)
    except GitHubError as e:
        if e.status != 401 or source != "nango":
            raise
    token, _ = await github_token(payload, force_refresh=True)
    async with GitHubClient(token=token) as gh:
        return await work(gh)


async def _repo_check(
    payload: dict,
    check: str,
    controls: list[str],
    fn: Callable[[GitHubClient, RepoSnapshot, dict], Awaitable[dict]],
) -> dict:
    """Run a repo-level check with a shared client, snapshot and error handling."""
    owner, repo = payload.get("owner"), payload.get("repo")
    if not owner or not repo:
        return result(check, controls, "error", summary="payload needs 'owner' and 'repo'")

    async def work(gh: GitHubClient) -> dict:
        snap = await get_snapshot(gh, owner, repo)
        return await fn(gh, snap, payload)

    try:
        return await _with_github(payload, work)
    except CredentialError as e:
        return result(check, controls, "error", repo=f"{owner}/{repo}", summary=str(e))
    except GitHubError as e:
        status = "manual" if e.status in (401, 403) else "error"
        hint = (
            " (token lacks permission – collect this evidence manually or widen token scope)"
            if e.status in (401, 403)
            else ""
        )
        return result(check, controls, status, repo=f"{owner}/{repo}", summary=str(e) + hint)
    except Exception as e:  # noqa: BLE001 – never fail the whole workflow on one check
        return result(check, controls, "error", repo=f"{owner}/{repo}", summary=repr(e)[:300])


async def _org_check(
    payload: dict,
    check: str,
    controls: list[str],
    fn: Callable[[GitHubClient, str, dict], Awaitable[dict]],
) -> dict:
    owner = payload.get("owner")
    if not owner:
        return result(check, controls, "error", summary="payload needs 'owner'")
    try:
        return await _with_github(payload, lambda gh: fn(gh, owner, payload))
    except CredentialError as e:
        return result(check, controls, "error", repo=owner, summary=str(e))
    except GitHubError as e:
        status = "manual" if e.status in (401, 403, 404) else "error"
        return result(check, controls, status, repo=owner, summary=str(e))
    except Exception as e:  # noqa: BLE001
        return result(check, controls, "error", repo=owner, summary=repr(e)[:300])


async def _is_org(gh: GitHubClient, owner: str) -> bool:
    return await gh.get(f"/orgs/{owner}", allow_404=True) is not None


async def _workflow_texts(gh: GitHubClient, snap: RepoSnapshot) -> dict[str, str]:
    paths = snap.find(
        ".github/workflows/*.yml",
        ".github/workflows/*.yaml",
        ".gitlab-ci.yml",
        "jenkinsfile",
        "azure-pipelines.yml",
        "bitbucket-pipelines.yml",
        ".circleci/config.yml",
    )
    return await read_files(gh, snap, paths)


async def _merged_prs(
    gh: GitHubClient, snap: RepoSnapshot, payload: dict, max_prs: int = 100
) -> list[dict]:
    since = _since(payload)
    prs = await gh.paginate(
        f"/repos/{snap.owner}/{snap.repo}/pulls",
        {"state": "closed", "sort": "updated", "direction": "desc", "base": snap.default_branch},
        max_items=max_prs * 2,
    )
    out = []
    for pr in prs:
        merged = _parse_ts(pr.get("merged_at"))
        if merged and merged >= since:
            out.append(pr)
    return out[:max_prs]


# --------------------------------------------------------------------------- discovery


@tool()
async def list_repositories(payload: dict) -> dict:
    """List repositories for an org or user.

    Payload: {owner?, repos?: [..], include_archived?, include_forks?, backend_api_url?,
    connection_id?, integration?}. Without an owner, the token's own GitHub account is used.
    """
    owner = (payload.get("owner") or "").strip()
    wanted = [r.strip() for r in (payload.get("repos") or []) if r and r.strip()]

    async def work(gh: GitHubClient) -> tuple[str, list[dict]]:
        who = owner or (await gh.get("/user"))["login"]  # default: the token's own account
        if wanted:
            return who, [await gh.get(f"/repos/{who}/{r}") for r in wanted]
        if await _is_org(gh, who):
            return who, await gh.paginate(f"/orgs/{who}/repos", {"type": "all"})
        return who, await gh.paginate(f"/users/{who}/repos", {"type": "owner"})

    try:
        owner, repos = await _with_github(payload, work)
    except (GitHubError, CredentialError) as e:
        return {"owner": owner, "repositories": [], "error": str(e)}
    keep = []
    for r in repos:
        # Repos named explicitly are always scanned; filters apply only to "scan all".
        if not wanted and r.get("archived") and not payload.get("include_archived"):
            continue
        if not wanted and r.get("fork") and not payload.get("include_forks"):
            continue
        keep.append(
            {
                "name": r["name"],
                "full_name": r["full_name"],
                "default_branch": r.get("default_branch"),
                "visibility": r.get("visibility"),
                "archived": r.get("archived"),
                "language": r.get("language"),
                "pushed_at": r.get("pushed_at"),
            }
        )
    return {"owner": owner, "count": len(keep), "repositories": keep}


@tool()
async def load_controls(payload: dict) -> dict:
    """Load the SOC 2 control list.

    Payload: {file?: <uploaded Excel>, control_ids?: [..]}. Without a file the bundled
    controls.json (from SOC2_Dept_Development.xlsx) is used. The Excel must have the same
    layout: a 'Controls' sheet with headers in row 3 (Control ID, TSC Reference, Control Title…).
    """
    controls = json.loads(CONTROLS_FILE.read_text(encoding="utf-8"))
    by_id = {c["control_id"]: c for c in controls}
    source = "bundled controls.json"
    file = payload.get("file")
    if file:
        try:
            parsed = _parse_controls_excel(file)
            for c in parsed:  # keep tool mapping from the bundled file
                c["tools"] = by_id.get(c["control_id"], {}).get("tools", [])
                c["automation"] = "automated" if c["tools"] else "manual"
            controls, source = parsed, "uploaded Excel"
        except Exception as e:  # noqa: BLE001
            source = f"bundled controls.json (could not read uploaded file: {e!r})"
    ids = {i.strip() for i in (payload.get("control_ids") or []) if i and i.strip()}
    if ids:
        controls = [c for c in controls if c["control_id"] in ids]
    return {"source": source, "count": len(controls), "controls": controls}


def _parse_controls_excel(file: Any) -> list[dict]:
    import openpyxl

    if isinstance(file, list):
        file = file[0]
    if isinstance(file, dict):
        file = file.get("path") or file.get("content") or file.get("data")
    if isinstance(file, str) and os.path.exists(file):
        wb = openpyxl.load_workbook(file, data_only=True)
    else:
        raw = file if isinstance(file, bytes) else base64.b64decode(file)
        wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)
    ws = wb["Controls"] if "Controls" in wb.sheetnames else wb.worksheets[0]
    header_row, headers = None, {}
    for row in ws.iter_rows(min_row=1, max_row=10):
        vals = [str(c.value).strip() if c.value else "" for c in row]
        if "Control ID" in vals:
            header_row = row[0].row
            headers = {v: i for i, v in enumerate(vals) if v}
            break
    if header_row is None:
        raise ValueError("no 'Control ID' header found")

    def col(row: tuple, name: str) -> Any:
        i = headers.get(name)
        return row[i] if i is not None and i < len(row) else None

    out = []
    for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
        cid = col(row, "Control ID")
        if not cid:
            continue
        out.append(
            {
                "control_id": str(cid).strip(),
                "tsc": col(row, "TSC Reference"),
                "criterion": col(row, "AICPA Criterion Requirement (paraphrased)"),
                "domain": col(row, "Domain"),
                "title": col(row, "Control Title"),
                "description": col(row, "Control Description"),
                "role": col(row, "Role"),
                "primary_owner": col(row, "Primary Owner Dept(s)"),
                "evidence_required": col(row, "Evidence Required from this Department"),
                "frequency": col(row, "Frequency"),
                "sample_guidance": col(row, "Type 2 Sample Guidance"),
            }
        )
    return out


# --------------------------------------------------------------------------- org-level checks


@tool()
async def review_org_access(payload: dict) -> dict:
    """AC-07, SDL-08: export org owners/admins, members and outside collaborators for access review."""
    controls = ["AC-07", "SDL-08"]

    async def run(gh: GitHubClient, owner: str, p: dict) -> dict:
        if not await _is_org(gh, owner):
            return result(
                "review_org_access",
                controls,
                "not_applicable",
                repo=owner,
                summary="Owner is a user account, not an organisation.",
            )
        admins = await gh.paginate(f"/orgs/{owner}/members", {"role": "admin"})
        members = await gh.paginate(f"/orgs/{owner}/members", {"role": "all"})
        outside = await gh.paginate(f"/orgs/{owner}/outside_collaborators")
        findings = []
        max_admins = int(p.get("max_admins") or 3)
        if len(admins) > max_admins:
            findings.append(
                f"{len(admins)} organisation owners (more than {max_admins}) – confirm each is still required."
            )
        if outside:
            findings.append(
                f"{len(outside)} outside collaborators – confirm each has an approved, current need."
            )
        findings.append(
            "Attach quarterly reviewer sign-off and remediation of removed users (manual)."
        )
        return result(
            "review_org_access",
            controls,
            "partial" if len(findings) > 1 else "manual",
            repo=owner,
            summary=f"{len(members)} members, {len(admins)} owners, {len(outside)} outside collaborators exported for review.",
            findings=findings,
            evidence={
                "owners": [a["login"] for a in admins],
                "members": [m["login"] for m in members],
                "outside_collaborators": [o["login"] for o in outside],
                "exported_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    return await _org_check(payload, "review_org_access", controls, run)


@tool()
async def check_org_mfa(payload: dict) -> dict:
    """AC-03: organisation requires two-factor authentication; lists members without 2FA."""
    controls = ["AC-03"]

    async def run(gh: GitHubClient, owner: str, p: dict) -> dict:
        org = await gh.get(f"/orgs/{owner}", allow_404=True)
        if org is None:
            return result(
                "check_org_mfa",
                controls,
                "not_applicable",
                repo=owner,
                summary="Owner is a user account, not an organisation.",
            )
        required = org.get("two_factor_requirement_enabled")
        if required is None:
            return result(
                "check_org_mfa",
                controls,
                "manual",
                repo=owner,
                summary="2FA setting visible to org owners only – provide a screenshot of the setting.",
            )
        no_2fa = []
        try:
            no_2fa = [
                m["login"]
                for m in await gh.paginate(f"/orgs/{owner}/members", {"filter": "2fa_disabled"})
            ]
        except GitHubError:
            pass
        status = "pass" if required and not no_2fa else "fail"
        findings = [] if required else ["Organisation does not require 2FA."]
        if no_2fa:
            findings.append(f"Members without 2FA: {', '.join(no_2fa)}")
        return result(
            "check_org_mfa",
            controls,
            status,
            repo=owner,
            summary=f"2FA required: {required}",
            findings=findings,
            evidence={"two_factor_requirement_enabled": required, "members_without_2fa": no_2fa},
        )

    return await _org_check(payload, "check_org_mfa", controls, run)


@tool()
async def check_repo_visibility(payload: dict) -> dict:
    """SDL-08: flag public repositories that may be unintentionally exposed."""
    controls = ["SDL-08"]

    async def run(gh: GitHubClient, owner: str, p: dict) -> dict:
        path = f"/orgs/{owner}/repos" if await _is_org(gh, owner) else f"/users/{owner}/repos"
        repos = await gh.paginate(path, {"type": "all"})
        public = [
            r["full_name"] for r in repos if r.get("visibility") == "public" or not r.get("private")
        ]
        allowed = set(p.get("allowed_public_repos") or [])
        unexpected = [r for r in public if r not in allowed and r.split("/")[-1] not in allowed]
        return result(
            "check_repo_visibility",
            controls,
            "pass" if not unexpected else "fail",
            repo=owner,
            summary=f"{len(public)} public of {len(repos)} repositories.",
            findings=[f"Public repository – confirm intended: {r}" for r in unexpected],
            evidence={"public_repositories": public, "total": len(repos)},
        )

    return await _org_check(payload, "check_repo_visibility", controls, run)


# --------------------------------------------------------------------------- change management


async def _protection(gh: GitHubClient, snap: RepoSnapshot) -> dict:
    """Merge classic branch protection and repository rulesets for the default branch."""
    o, r, b = snap.owner, snap.repo, snap.default_branch
    classic = None
    try:
        classic = await gh.get(f"/repos/{o}/{r}/branches/{b}/protection", allow_404=True)
    except GitHubError as e:
        if e.status not in (403,):
            raise
    rules = await gh.get(f"/repos/{o}/{r}/rules/branches/{b}", allow_404=True) or []
    rule_types = {x.get("type"): x.get("parameters", {}) for x in rules}
    reviews = (classic or {}).get("required_pull_request_reviews") or {}
    pr_rule = rule_types.get("pull_request", {})
    status_checks = (classic or {}).get("required_status_checks") or {}
    return {
        "protected": bool(classic) or bool(rules),
        "classic_visible": classic is not None,
        "required_approvals": max(
            reviews.get("required_approving_review_count", 0),
            pr_rule.get("required_approving_review_count", 0),
        ),
        "dismiss_stale_reviews": reviews.get("dismiss_stale_reviews")
        or pr_rule.get("dismiss_stale_reviews_on_push", False),
        "require_code_owner_reviews": reviews.get("require_code_owner_reviews")
        or pr_rule.get("require_code_owner_review", False),
        "enforce_admins": ((classic or {}).get("enforce_admins") or {}).get("enabled", False),
        "required_status_checks": [c.get("context") for c in status_checks.get("checks", [])]
        or status_checks.get("contexts", [])
        or [
            c.get("context")
            for c in rule_types.get("required_status_checks", {}).get("required_status_checks", [])
        ],
        "allow_force_pushes": ((classic or {}).get("allow_force_pushes") or {}).get(
            "enabled", False
        )
        and "non_fast_forward" not in rule_types,
        "allow_deletions": ((classic or {}).get("allow_deletions") or {}).get("enabled", False)
        and "deletion" not in rule_types,
        "ruleset_rules": list(rule_types),
    }


@tool()
async def check_branch_protection(payload: dict) -> dict:
    """CM-03, CM-04, AC-12, GOV-10: default-branch protection, required reviews, admin enforcement."""
    controls = ["CM-04", "CM-03", "AC-12", "GOV-10"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        prot = await _protection(gh, snap)
        min_approvals = int(p.get("min_approvals") or 1)
        checks = {
            "default branch protected": prot["protected"],
            f"at least {min_approvals} approval(s) required": prot["required_approvals"]
            >= min_approvals,
            "stale approvals dismissed on new commits": bool(prot["dismiss_stale_reviews"]),
            "rules enforced for admins (segregation of duties)": bool(prot["enforce_admins"])
            or "pull_request" in prot["ruleset_rules"],
            "required status checks configured": bool(prot["required_status_checks"]),
            "force pushes blocked": not prot["allow_force_pushes"],
            "branch deletion blocked": not prot["allow_deletions"],
        }
        failed = [k for k, ok in checks.items() if not ok]
        return result(
            "check_branch_protection",
            controls,
            status_from(len(checks) - len(failed), len(checks)),
            repo=snap.full_name,
            summary=f"Branch '{snap.default_branch}': {len(checks) - len(failed)}/{len(checks)} protection checks met.",
            findings=[f"Not met: {f}" for f in failed]
            + (
                []
                if prot["classic_visible"]
                else ["Classic protection not readable with this token; rulesets used."]
            ),
            evidence={"branch": snap.default_branch, **prot},
        )

    return await _repo_check(payload, "check_branch_protection", controls, run)


@tool()
async def check_pr_approvals(payload: dict) -> dict:
    """CM-03, GOV-10: merged PRs in the lookback window with an independent approval (not the author)."""
    controls = ["CM-03", "GOV-10"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        prs = await _merged_prs(gh, snap, p, int(p.get("max_prs") or 100))
        no_approval = []
        for pr in prs:
            reviews = await gh.paginate(
                f"/repos/{snap.owner}/{snap.repo}/pulls/{pr['number']}/reviews"
            )
            author = (pr.get("user") or {}).get("login")
            approvers = {
                rv["user"]["login"]
                for rv in reviews
                if rv.get("state") == "APPROVED"
                and rv.get("user")
                and rv["user"]["login"] != author
            }
            if not approvers:
                no_approval.append(
                    {
                        "number": pr["number"],
                        "title": pr["title"],
                        "author": author,
                        "merged_by": (pr.get("merged_by") or {}).get("login"),
                        "merged_at": pr["merged_at"],
                        "url": pr["html_url"],
                    }
                )
        ok = len(prs) - len(no_approval)
        return result(
            "check_pr_approvals",
            controls,
            status_from(ok, len(prs)),
            repo=snap.full_name,
            summary=f"{ok}/{len(prs)} merged PRs had an independent approval.",
            findings=[
                f"PR #{x['number']} merged without independent approval: {x['url']}"
                for x in no_approval
            ],
            evidence={"merged_prs_reviewed": len(prs), "prs_without_approval": no_approval},
        )

    return await _repo_check(payload, "check_pr_approvals", controls, run)


@tool()
async def check_change_ticket_linkage(payload: dict) -> dict:
    """CM-02: merged PRs reference a ticket (Jira key like ABC-123 or a GitHub issue #123)."""
    controls = ["CM-02"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        prs = await _merged_prs(gh, snap, p, int(p.get("max_prs") or 100))
        rx = re.compile(p["ticket_pattern"]) if p.get("ticket_pattern") else TICKET_RX
        unlinked = []
        for pr in prs:
            text = " ".join(
                [pr.get("title") or "", pr.get("body") or "", (pr.get("head") or {}).get("ref", "")]
            )
            if not rx.search(text):
                unlinked.append(
                    {"number": pr["number"], "title": pr["title"], "url": pr["html_url"]}
                )
        ok = len(prs) - len(unlinked)
        return result(
            "check_change_ticket_linkage",
            controls,
            status_from(ok, len(prs)),
            repo=snap.full_name,
            summary=f"{ok}/{len(prs)} merged PRs reference a ticket.",
            findings=[
                f"PR #{x['number']} has no ticket reference: {x['url']}" for x in unlinked[:25]
            ],
            evidence={"population_size": len(prs), "unlinked_prs": unlinked},
        )

    return await _repo_check(payload, "check_change_ticket_linkage", controls, run)


@tool()
async def check_requirements_linkage(payload: dict) -> dict:
    """SDL-09: feature PRs link to requirements (ticket/epic) and repo has a requirements/spec area."""
    controls = ["SDL-09"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        prs = await _merged_prs(gh, snap, p, int(p.get("max_prs") or 50))
        features = [
            pr
            for pr in prs
            if re.search(
                r"\b(feat|feature)\b",
                (pr.get("title") or "") + (pr.get("head") or {}).get("ref", ""),
                re.I,
            )
        ] or prs
        linked = [
            pr
            for pr in features
            if TICKET_RX.search((pr.get("title") or "") + " " + (pr.get("body") or ""))
        ]
        specs = snap.find(
            "docs/*spec*",
            "docs/*prd*",
            "*requirements*.md",
            "docs/rfc*",
            "rfcs/*",
            "docs/adr/*",
            "adr/*",
        )
        findings = (
            []
            if specs
            else [
                "No specs / PRD / RFC documents found in repo – provide links from Jira/Confluence."
            ]
        )
        return result(
            "check_requirements_linkage",
            controls,
            status_from(len(linked), len(features)) if features else "manual",
            repo=snap.full_name,
            summary=f"{len(linked)}/{len(features)} feature PRs link to a ticket; {len(specs)} spec documents in repo.",
            findings=findings,
            evidence={"spec_documents": specs[:50]},
        )

    return await _repo_check(payload, "check_requirements_linkage", controls, run)


@tool()
async def check_ci_pipeline(payload: dict) -> dict:
    """CM-05: CI pipeline exists, runs tests, and is a required status check."""
    controls = ["CM-05"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        wf = await _workflow_texts(gh, snap)
        joined = "\n".join(wf.values()).lower()
        runs_tests = bool(
            re.search(
                r"pytest|npm (run )?test|yarn test|jest|mvn .*test|gradle.*test|go test|dotnet test|vitest|cypress|playwright",
                joined,
            )
        )
        coverage = bool(re.search(r"coverage|codecov|--cov", joined))
        prot = await _protection(gh, snap)
        runs = (
            await gh.get(
                f"/repos/{snap.owner}/{snap.repo}/actions/runs",
                {"per_page": 20, "branch": snap.default_branch},
                allow_404=True,
            )
            or {}
        )
        recent = runs.get("workflow_runs", [])
        failed_runs = [r for r in recent if r.get("conclusion") == "failure"]
        checks = {
            "CI pipeline configured": bool(wf),
            "pipeline runs automated tests": runs_tests,
            "tests are a required status check": bool(prot["required_status_checks"]),
        }
        failed = [k for k, v in checks.items() if not v]
        return result(
            "check_ci_pipeline",
            controls,
            status_from(len(checks) - len(failed), len(checks)),
            repo=snap.full_name,
            summary=f"{len(wf)} pipeline file(s); tests: {runs_tests}; coverage: {coverage}.",
            findings=[f"Not met: {f}" for f in failed]
            + (
                [f"{len(failed_runs)} of last {len(recent)} default-branch runs failed."]
                if failed_runs
                else []
            ),
            evidence={
                "pipeline_files": list(wf),
                "coverage_reported": coverage,
                "required_status_checks": prot["required_status_checks"],
                "recent_runs": [
                    {
                        "name": r.get("name"),
                        "conclusion": r.get("conclusion"),
                        "created_at": r.get("created_at"),
                        "url": r.get("html_url"),
                    }
                    for r in recent[:10]
                ],
            },
        )

    return await _repo_check(payload, "check_ci_pipeline", controls, run)


@tool()
async def check_staging_qa(payload: dict) -> dict:
    """CM-06: staging/QA environment and deployment before production; QA sign-off evidence."""
    controls = ["CM-06"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        envs = (
            await gh.get(f"/repos/{snap.owner}/{snap.repo}/environments", allow_404=True) or {}
        ).get("environments", [])
        names = [e["name"] for e in envs]
        wf = "\n".join((await _workflow_texts(gh, snap)).values()).lower()
        staging = any(re.search(r"stag|qa|uat|test|preprod", n, re.I) for n in names) or bool(
            re.search(r"\b(staging|uat|qa|preprod)\b", wf)
        )
        e2e = bool(re.search(r"cypress|playwright|selenium|e2e", wf)) or snap.has(
            "*e2e*", "cypress/*", "playwright.config.*"
        )
        findings = (
            []
            if staging
            else ["No staging / QA / UAT environment found in GitHub environments or pipelines."]
        )
        findings.append(
            "Attach QA test results and product/UAT sign-off for sampled releases (manual)."
        )
        return result(
            "check_staging_qa",
            controls,
            "partial" if staging else "fail",
            repo=snap.full_name,
            summary=f"Environments: {names or 'none'}; staging in pipeline: {staging}; e2e tests: {e2e}.",
            findings=findings,
            evidence={"environments": names, "e2e_tests_present": e2e},
        )

    return await _repo_check(payload, "check_staging_qa", controls, run)


@tool()
async def check_deployment_controls(payload: dict) -> dict:
    """CM-07: production deploys are automated and gated (environment reviewers / branch policies)."""
    controls = ["CM-07"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        envs = (
            await gh.get(f"/repos/{snap.owner}/{snap.repo}/environments", allow_404=True) or {}
        ).get("environments", [])
        prod = [e for e in envs if re.search(r"prod", e["name"], re.I)]
        if not prod:
            return result(
                "check_deployment_controls",
                controls,
                "manual",
                repo=snap.full_name,
                summary="No 'production' GitHub environment – deployment may be outside GitHub (ArgoCD, Jenkins…). Provide evidence that developers lack direct prod deploy rights.",
                evidence={"environments": [e["name"] for e in envs]},
            )
        details, findings = [], []
        for e in prod:
            rules = {r.get("type"): r for r in e.get("protection_rules", [])}
            reviewers = rules.get("required_reviewers", {}).get("reviewers", [])
            branch_policy = e.get("deployment_branch_policy")
            ok = bool(reviewers) or bool(branch_policy)
            if not reviewers:
                findings.append(f"Environment '{e['name']}' has no required reviewers.")
            if not branch_policy:
                findings.append(f"Environment '{e['name']}' can be deployed from any branch.")
            details.append(
                {
                    "name": e["name"],
                    "required_reviewers": [
                        r.get("reviewer", {}).get("login") or r.get("reviewer", {}).get("name")
                        for r in reviewers
                    ],
                    "deployment_branch_policy": branch_policy,
                    "gated": ok,
                }
            )
        passed = sum(
            1 for d in details if d["required_reviewers"] and d["deployment_branch_policy"]
        )
        return result(
            "check_deployment_controls",
            controls,
            status_from(passed, len(details)),
            repo=snap.full_name,
            summary=f"{passed}/{len(details)} production environments fully gated.",
            findings=findings,
            evidence={"production_environments": details},
        )

    return await _repo_check(payload, "check_deployment_controls", controls, run)


@tool()
async def check_emergency_changes(payload: dict) -> dict:
    """CM-08: hotfix PRs are identified and reviewed (post-deployment review evidence)."""
    controls = ["CM-08"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        prs = await _merged_prs(gh, snap, p, int(p.get("max_prs") or 100))
        hot = [
            pr
            for pr in prs
            if re.search(
                r"hotfix|emergency|urgent|sev[ -]?[12]",
                (pr.get("title") or "") + " " + (pr.get("head") or {}).get("ref", ""),
                re.I,
            )
        ]
        unreviewed = []
        for pr in hot:
            reviews = await gh.paginate(
                f"/repos/{snap.owner}/{snap.repo}/pulls/{pr['number']}/reviews"
            )
            if not any(r.get("state") == "APPROVED" for r in reviews):
                unreviewed.append(
                    {"number": pr["number"], "title": pr["title"], "url": pr["html_url"]}
                )
        if not hot:
            return result(
                "check_emergency_changes",
                controls,
                "not_applicable",
                repo=snap.full_name,
                summary="No hotfix/emergency PRs in the lookback window.",
            )
        return result(
            "check_emergency_changes",
            controls,
            status_from(len(hot) - len(unreviewed), len(hot)),
            repo=snap.full_name,
            summary=f"{len(hot)} hotfix PRs; {len(unreviewed)} without approval.",
            findings=[
                f"Hotfix PR #{x['number']} has no approval – attach post-deployment review: {x['url']}"
                for x in unreviewed
            ],
            evidence={
                "hotfix_prs": [
                    {"number": h["number"], "title": h["title"], "url": h["html_url"]} for h in hot
                ]
            },
        )

    return await _repo_check(payload, "check_emergency_changes", controls, run)


@tool()
async def check_release_notes(payload: dict) -> dict:
    """CM-13: releases with notes or a maintained CHANGELOG."""
    controls = ["CM-13"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        releases = await gh.get(f"/repos/{snap.owner}/{snap.repo}/releases", {"per_page": 20}) or []
        since = _since(p)
        recent = [r for r in releases if (_parse_ts(r.get("published_at")) or since) >= since]
        with_notes = [r for r in recent if (r.get("body") or "").strip()]
        changelog = snap.find("changelog*", "*/changelog*", "history.md", "releases.md")
        ok = bool(with_notes) or bool(changelog)
        return result(
            "check_release_notes",
            controls,
            "pass" if ok else "fail",
            repo=snap.full_name,
            summary=f"{len(with_notes)}/{len(recent)} recent releases have notes; changelog files: {len(changelog)}.",
            findings=[] if ok else ["No release notes or CHANGELOG found."],
            evidence={
                "recent_releases": [
                    {
                        "tag": r.get("tag_name"),
                        "published_at": r.get("published_at"),
                        "url": r.get("html_url"),
                    }
                    for r in recent[:10]
                ],
                "changelog_files": changelog,
            },
        )

    return await _repo_check(payload, "check_release_notes", controls, run)


@tool()
async def check_rollback_capability(payload: dict) -> dict:
    """CM-10: database migrations have rollback (downgrade/undo) scripts."""
    controls = ["CM-10"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        migs = snap.find(
            "*alembic/versions/*.py",
            "*migrations/*.py",
            "*migrations/*.js",
            "*migrations/*.ts",
            "*db/migrate/*.rb",
            "*flyway*/*.sql",
            "*migration*/*.sql",
            "*liquibase*/*",
        )
        if not migs:
            return result(
                "check_rollback_capability",
                controls,
                "not_applicable",
                repo=snap.full_name,
                summary="No database migrations found in this repository.",
            )
        texts = await read_files(gh, snap, migs[:150])
        has_down = [
            pth
            for pth, t in texts.items()
            if re.search(
                r"def downgrade|exports\.down|async down\(|def down\b|\bdown\s*\(|-- *rollback|undo|rollback",
                t,
                re.I,
            )
        ]
        empty_down = [
            pth
            for pth, t in texts.items()
            if re.search(r"def downgrade\(\)[^\n]*:\s*\n\s*pass\b", t)
        ]
        ok = len(has_down) - len(empty_down)
        return result(
            "check_rollback_capability",
            controls,
            status_from(ok, len(texts)),
            repo=snap.full_name,
            summary=f"{ok}/{len(texts)} migration files define a rollback.",
            findings=[f"Empty downgrade(): {x}" for x in empty_down[:20]]
            + [f"No rollback defined: {x}" for x in sorted(set(texts) - set(has_down))[:20]],
            evidence={"migration_files_checked": len(texts)},
        )

    return await _repo_check(payload, "check_rollback_capability", controls, run)


@tool()
async def check_environment_segregation(payload: dict) -> dict:
    """CM-12: environment-specific configuration; no committed .env files with real values."""
    controls = ["CM-12"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        env_cfg = snap.find(
            "*config/*dev*",
            "*config/*prod*",
            "*config/*staging*",
            "*.env.example",
            "*.env.template",
            "*values-*.yaml",
            "*application-*.yml",
            "*application-*.properties",
            "*overlays/*",
            "*environments/*",
        )
        committed_env = [
            x
            for x in snap.find(".env", "*/.env", ".env.*", "*/.env.*")
            if not re.search(r"example|template|sample|dist", x, re.I)
        ]
        findings = [
            f"Committed environment file (should be git-ignored): {x}" for x in committed_env
        ]
        if not env_cfg:
            findings.append("No environment-specific configuration found.")
        status = (
            "pass" if env_cfg and not committed_env else ("fail" if committed_env else "partial")
        )
        return result(
            "check_environment_segregation",
            controls,
            status,
            repo=snap.full_name,
            summary=f"{len(env_cfg)} env-specific config files; {len(committed_env)} committed .env files.",
            findings=findings,
            evidence={"env_config_files": env_cfg[:40], "committed_env_files": committed_env},
        )

    return await _repo_check(payload, "check_environment_segregation", controls, run)


# --------------------------------------------------------------------------- secure SDLC


@tool()
async def check_sdlc_docs(payload: dict) -> dict:
    """SDL-01: SDLC / contributing guide, PR template with Definition of Done incl. security."""
    controls = ["SDL-01"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        docs = snap.find(
            "contributing*", "*/contributing*", "docs/*sdlc*", "docs/*engineering*", "*handbook*"
        )
        tmpl = snap.find(
            ".github/pull_request_template*",
            ".github/pull_request_template/*",
            "pull_request_template*",
            "docs/pull_request_template*",
        )
        texts = await read_files(gh, snap, tmpl)
        security_in_dod = any(
            re.search(r"security|secret|vulnerab|owasp", t, re.I) for t in texts.values()
        )
        checks = {
            "contributing / SDLC guide": bool(docs),
            "PR template (Definition of Done)": bool(tmpl),
            "security items in PR checklist": security_in_dod,
        }
        failed = [k for k, v in checks.items() if not v]
        return result(
            "check_sdlc_docs",
            controls,
            status_from(len(checks) - len(failed), len(checks)),
            repo=snap.full_name,
            summary=f"{len(checks) - len(failed)}/{len(checks)} SDLC documentation checks met.",
            findings=[f"Missing: {f}" for f in failed]
            + ["Approved org-wide SDLC policy with review history is collected manually."],
            evidence={"docs": docs, "pr_templates": tmpl},
        )

    return await _repo_check(payload, "check_sdlc_docs", controls, run)


@tool()
async def check_design_review_templates(payload: dict) -> dict:
    """SDL-07: design review / RFC template with a security or threat-model section."""
    controls = ["SDL-07"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        cands = snap.find(
            "*rfc*",
            "*adr*",
            "*design*template*",
            ".github/issue_template/*",
            "*threat*model*",
            "docs/design/*",
        )
        texts = await read_files(
            gh,
            snap,
            [c for c in cands if c.lower().endswith((".md", ".yml", ".yaml", ".txt"))][:40],
        )
        with_security = [
            pth
            for pth, t in texts.items()
            if re.search(r"security|threat|stride|privacy|abuse", t, re.I)
        ]
        threat_models = [c for c in cands if "threat" in c.lower()]
        status = "pass" if with_security else ("partial" if cands else "fail")
        return result(
            "check_design_review_templates",
            controls,
            status,
            repo=snap.full_name,
            summary=f"{len(cands)} design/RFC files; {len(with_security)} include a security section; {len(threat_models)} threat models.",
            findings=(
                [] if with_security else ["No design/RFC template with a security section found."]
            ),
            evidence={
                "design_files": cands[:40],
                "with_security_section": with_security,
                "threat_models": threat_models,
            },
        )

    return await _repo_check(payload, "check_design_review_templates", controls, run)


@tool()
async def check_sast(payload: dict) -> dict:
    """SDL-03, GOV-10: SAST (CodeQL / Semgrep / SonarQube) configured and open code-scanning alerts."""
    controls = ["SDL-03", "GOV-10"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        wf = "\n".join((await _workflow_texts(gh, snap)).values()).lower()
        tools_found = [
            name
            for name, rx in {
                "CodeQL": r"codeql",
                "Semgrep": r"semgrep",
                "SonarQube/SonarCloud": r"sonar",
                "Snyk Code": r"snyk code",
                "Bandit": r"bandit",
                "ESLint security": r"eslint-plugin-security",
                "Checkmarx": r"checkmarx",
                "Veracode": r"veracode",
            }.items()
            if re.search(rx, wf)
        ]
        if snap.has("sonar-project.properties", ".semgrep.yml", ".semgrep/*", ".github/codeql/*"):
            tools_found.append("config file")
        alerts, alerts_note = [], ""
        try:
            alerts = await gh.paginate(
                f"/repos/{snap.owner}/{snap.repo}/code-scanning/alerts",
                {"state": "open"},
                max_items=500,
            )
        except GitHubError as e:
            alerts_note = f"Code scanning alerts not readable ({e.status})."
        sev: dict[str, int] = {}
        for a in alerts:
            s = (
                (a.get("rule") or {}).get("security_severity_level")
                or (a.get("rule") or {}).get("severity")
                or "unknown"
            )
            sev[s] = sev.get(s, 0) + 1
        high = sev.get("critical", 0) + sev.get("high", 0) + sev.get("error", 0)
        status = "fail" if not tools_found else ("partial" if high else "pass")
        return result(
            "check_sast",
            controls,
            status,
            repo=snap.full_name,
            summary=f"SAST tools: {', '.join(tools_found) or 'none'}; open alerts by severity: {sev or 0}.",
            findings=(["No SAST tool found in CI."] if not tools_found else [])
            + (
                [f"{high} open critical/high code-scanning alerts – link remediation tickets."]
                if high
                else []
            )
            + ([alerts_note] if alerts_note else []),
            evidence={"sast_tools": tools_found, "open_alerts_by_severity": sev},
        )

    return await _repo_check(payload, "check_sast", controls, run)


@tool()
async def check_dependency_scanning(payload: dict) -> dict:
    """SDL-04, VM-03: Dependabot/Snyk configured, open vulnerable dependencies and SLA breaches."""
    controls = ["SDL-04", "VM-03"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        dependabot_cfg = snap.has(".github/dependabot.yml", ".github/dependabot.yaml")
        renovate = snap.has("renovate.json", ".github/renovate.json", ".renovaterc*")
        wf = "\n".join((await _workflow_texts(gh, snap)).values()).lower()
        snyk = "snyk" in wf or snap.has(".snyk")
        sbom = bool(re.search(r"sbom|cyclonedx|spdx|syft", wf)) or snap.has("*sbom*", "*bom.json")
        alerts_enabled = (
            await gh.status(f"/repos/{snap.owner}/{snap.repo}/vulnerability-alerts") == 204
        )
        alerts, note = [], ""
        try:
            alerts = await gh.paginate(
                f"/repos/{snap.owner}/{snap.repo}/dependabot/alerts",
                {"state": "open"},
                max_items=500,
            )
        except GitHubError as e:
            note = f"Dependabot alerts not readable ({e.status})."
        sla = {
            "critical": int(p.get("sla_critical_days") or 15),
            "high": int(p.get("sla_high_days") or 30),
            "medium": int(p.get("sla_medium_days") or 90),
            "low": int(p.get("sla_low_days") or 180),
        }
        now = datetime.now(timezone.utc)
        sev: dict[str, int] = {}
        breaches = []
        for a in alerts:
            s = ((a.get("security_advisory") or {}).get("severity") or "unknown").lower()
            sev[s] = sev.get(s, 0) + 1
            created = _parse_ts(a.get("created_at"))
            if created and s in sla and (now - created).days > sla[s]:
                breaches.append(
                    {
                        "package": ((a.get("dependency") or {}).get("package") or {}).get("name"),
                        "severity": s,
                        "age_days": (now - created).days,
                        "url": a.get("html_url"),
                    }
                )
        scanning = dependabot_cfg or renovate or snyk or alerts_enabled
        status = "fail" if not scanning else ("partial" if breaches else "pass")
        return result(
            "check_dependency_scanning",
            controls,
            status,
            repo=snap.full_name,
            summary=f"Dependabot config: {dependabot_cfg}, alerts enabled: {alerts_enabled}, Snyk: {snyk}, Renovate: {renovate}, SBOM: {sbom}; open alerts: {sev or 0}; SLA breaches: {len(breaches)}.",
            findings=(["No dependency scanning configured."] if not scanning else [])
            + [
                f"{b['severity']} vulnerability in {b['package']} open {b['age_days']} days (SLA breached): {b['url']}"
                for b in breaches[:25]
            ]
            + ([note] if note else []),
            evidence={
                "open_alerts_by_severity": sev,
                "sla_days": sla,
                "sla_breaches": breaches,
                "sbom": sbom,
            },
        )

    return await _repo_check(payload, "check_dependency_scanning", controls, run)


@tool()
async def check_dast(payload: dict) -> dict:
    """SDL-05: DAST (OWASP ZAP / Burp / Nuclei) configured in pipelines."""
    controls = ["SDL-05"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        wf = "\n".join((await _workflow_texts(gh, snap)).values()).lower()
        found = [
            n
            for n, rx in {
                "OWASP ZAP": r"zap|zaproxy",
                "Burp": r"burp",
                "Nuclei": r"nuclei",
                "StackHawk": r"stackhawk",
            }.items()
            if re.search(rx, wf)
        ]
        return result(
            "check_dast",
            controls,
            "pass" if found else "manual",
            repo=snap.full_name,
            summary=f"DAST in CI: {', '.join(found) or 'not found'}.",
            findings=(
                []
                if found
                else [
                    "No DAST in pipelines – provide quarterly scan reports from the DAST tool (manual)."
                ]
            ),
            evidence={"dast_tools": found},
        )

    return await _repo_check(payload, "check_dast", controls, run)


SECRET_PATTERNS = {
    "AWS access key": r"AKIA[0-9A-Z]{16}",
    "GitHub token": r"gh[pousr]_[A-Za-z0-9]{36,}",
    "Slack token": r"xox[baprs]-[A-Za-z0-9-]{10,}",
    "Private key": r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    "Google API key": r"AIza[0-9A-Za-z\-_]{35}",
    "OpenAI key": r"sk-(proj-)?[A-Za-z0-9]{32,}",
    "Stripe live key": r"sk_live_[0-9a-zA-Z]{24,}",
    "Generic credential assignment": r"(?i)(password|passwd|secret|api_?key|token)\s*[:=]\s*['\"][^'\"\s${}]{8,}['\"]",
    "Connection string with password": r"(?i)(postgres|mysql|mongodb(\+srv)?|redis)://[^:\s]+:[^@\s]{3,}@",
}


@tool()
async def check_secret_scanning(payload: dict) -> dict:
    """SDL-06, DP-04: secret scanning / push protection enabled, open alerts, and hard-coded secrets in code."""
    controls = ["SDL-06", "DP-04"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        sa = snap.info.get("security_and_analysis") or {}
        scanning = (sa.get("secret_scanning") or {}).get("status")
        push_protection = (sa.get("secret_scanning_push_protection") or {}).get("status")
        wf = "\n".join((await _workflow_texts(gh, snap)).values()).lower()
        ci_scanner = [
            n for n in ("gitleaks", "trufflehog", "ggshield", "detect-secrets") if n in wf
        ] + (["gitleaks config"] if snap.has(".gitleaks.toml") else [])
        open_alerts, note = [], ""
        try:
            open_alerts = await gh.paginate(
                f"/repos/{snap.owner}/{snap.repo}/secret-scanning/alerts",
                {"state": "open"},
                max_items=200,
            )
        except GitHubError as e:
            note = f"Secret scanning alerts not readable ({e.status})."
        hits = await search_code(gh, snap, SECRET_PATTERNS, max_hits_per_pattern=10, flags=0)
        code_hits = [
            dict(h, type=k)
            for k, v in hits.items()
            for h in v
            if not re.search(
                r"example|sample|test|mock|fixture|dummy|placeholder|changeme|xxxx",
                h["path"] + h["text"],
                re.I,
            )
        ]
        vault = await search_code(
            gh,
            snap,
            {
                "vault": r"hvac|vault|secretsmanager|SecretClient|KeyVault|ssm\.get_parameter|google.cloud.secretmanager|os\.environ|process\.env|getenv"
            },
        )
        enabled = scanning == "enabled" or bool(ci_scanner)
        status = "fail" if code_hits or open_alerts else ("pass" if enabled else "partial")
        for h in code_hits:  # mask the value in the report
            h["text"] = re.sub(
                r"(['\"]?)([A-Za-z0-9_\-+/=]{4})[A-Za-z0-9_\-+/=]{4,}", r"\1\2****", h["text"]
            )
        return result(
            "check_secret_scanning",
            controls,
            status,
            repo=snap.full_name,
            summary=f"GitHub secret scanning: {scanning or 'unknown'}, push protection: {push_protection or 'unknown'}, CI scanner: {ci_scanner or 'none'}; open alerts: {len(open_alerts)}; possible secrets in code: {len(code_hits)}.",
            findings=[
                f"Possible {h['type']} at {h['path']}:{h['line']} – rotate and remove"
                for h in code_hits[:25]
            ]
            + (
                [f"{len(open_alerts)} open secret-scanning alerts – attach rotation evidence."]
                if open_alerts
                else []
            )
            + (
                []
                if enabled
                else ["Enable secret scanning and push protection (or gitleaks in CI)."]
            )
            + ([note] if note else []),
            evidence={
                "secret_scanning": scanning,
                "push_protection": push_protection,
                "ci_scanners": ci_scanner,
                "possible_secrets": code_hits[:50],
                "reads_secrets_from_env_or_vault": bool(vault["vault"]),
            },
        )

    return await _repo_check(payload, "check_secret_scanning", controls, run)


@tool()
async def check_container_images(payload: dict) -> dict:
    """VM-04: Dockerfiles use pinned, non-latest base images, non-root user, and image scanning in CI."""
    controls = ["VM-04"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        dockerfiles = snap.find(
            "dockerfile", "*/dockerfile", "*.dockerfile", "dockerfile.*", "*/dockerfile.*"
        )
        if not dockerfiles:
            return result(
                "check_container_images",
                controls,
                "not_applicable",
                repo=snap.full_name,
                summary="No Dockerfiles.",
            )
        texts = await read_files(gh, snap, dockerfiles)
        findings, details = [], []
        for pth, t in texts.items():
            froms = re.findall(r"^\s*FROM\s+(\S+)", t, re.I | re.M)
            latest = [
                f
                for f in froms
                if f.endswith(":latest")
                or (
                    ":" not in f
                    and "@" not in f
                    and f.lower() != "scratch"
                    and not f.startswith("$")
                )
            ]
            nonroot = bool(re.search(r"^\s*USER\s+(?!root\b)\S+", t, re.I | re.M))
            if latest:
                findings.append(f"{pth}: unpinned/latest base image {latest}")
            if not nonroot:
                findings.append(f"{pth}: container runs as root (no USER instruction)")
            details.append({"file": pth, "base_images": froms, "non_root_user": nonroot})
        wf = "\n".join((await _workflow_texts(gh, snap)).values()).lower()
        scanner = [
            n
            for n in ("trivy", "grype", "snyk container", "docker scout", "anchore", "clair")
            if n in wf
        ]
        if not scanner:
            findings.append("No container image scanning in CI (e.g. Trivy, Grype).")
        bad = len({f.split(":")[0] for f in findings if ":" in f and not f.startswith("No ")})
        return result(
            "check_container_images",
            controls,
            "pass" if not findings else ("partial" if bad < len(texts) or scanner else "fail"),
            repo=snap.full_name,
            summary=f"{len(texts)} Dockerfiles; image scanner: {scanner or 'none'}.",
            findings=findings,
            evidence={"dockerfiles": details, "image_scanners": scanner},
        )

    return await _repo_check(payload, "check_container_images", controls, run)


@tool()
async def check_bug_management(payload: dict) -> dict:
    """SDL-10: bug tracking in GitHub Issues and defect aging (or note that Jira is used)."""
    controls = ["SDL-10"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        if not snap.info.get("has_issues"):
            return result(
                "check_bug_management",
                controls,
                "manual",
                repo=snap.full_name,
                summary="GitHub Issues disabled – provide defect aging report from Jira (or the tracker used).",
            )
        issues = await gh.paginate(
            f"/repos/{snap.owner}/{snap.repo}/issues",
            {"state": "open", "labels": p.get("bug_label") or "bug"},
            max_items=500,
        )
        issues = [i for i in issues if "pull_request" not in i]
        now = datetime.now(timezone.utc)
        aging = {"0-30": 0, "31-90": 0, "91-180": 0, ">180": 0}
        old = []
        for i in issues:
            d = (now - _parse_ts(i["created_at"])).days
            k = "0-30" if d <= 30 else "31-90" if d <= 90 else "91-180" if d <= 180 else ">180"
            aging[k] += 1
            if d > 90:
                old.append(
                    {
                        "number": i["number"],
                        "title": i["title"],
                        "age_days": d,
                        "url": i["html_url"],
                    }
                )
        templates = snap.find(".github/issue_template/*bug*")
        status = "pass" if not old else "partial"
        return result(
            "check_bug_management",
            controls,
            status,
            repo=snap.full_name,
            summary=f"{len(issues)} open bugs; aging {aging}; bug template: {bool(templates)}.",
            findings=[
                f"Bug #{o['number']} open {o['age_days']} days: {o['url']}" for o in old[:20]
            ],
            evidence={"open_bugs": len(issues), "aging_buckets": aging, "bug_templates": templates},
        )

    return await _repo_check(payload, "check_bug_management", controls, run)


# --------------------------------------------------------------------------- application code checks


def _code_check(
    check: str,
    controls: list[str],
    patterns: dict[str, str],
    *,
    good: list[str],
    bad: list[str] | None = None,
    describe: str,
    none_msg: str,
) -> Callable[[dict], Awaitable[dict]]:
    """Build a pattern-based code check: 'good' patterns are evidence, 'bad' patterns are findings."""
    bad = bad or []

    async def runner(payload: dict) -> dict:
        async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
            hits = await search_code(gh, snap, patterns)
            good_hits = {k: hits[k] for k in good if hits.get(k)}
            bad_hits = [dict(h, type=k) for k in bad for h in hits.get(k, [])]
            if bad_hits:
                status = "fail"
            elif good_hits:
                status = "pass"
            else:
                status = "manual"
            return result(
                check,
                controls,
                status,
                repo=snap.full_name,
                summary=f"{describe}: evidence {list(good_hits) or 'none'}; issues {len(bad_hits)}.",
                findings=[
                    f"{h['type']} at {h['path']}:{h['line']}: {h['text']}" for h in bad_hits[:25]
                ]
                + ([] if good_hits else [none_msg]),
                evidence={"evidence_samples": {k: v[:5] for k, v in good_hits.items()}},
            )

        return await _repo_check(payload, check, controls, run)

    return runner


_password = _code_check(
    "check_password_hashing",
    ["AC-04"],
    {
        "bcrypt/argon2/scrypt/pbkdf2": r"bcrypt|argon2|scrypt|pbkdf2|passlib|BCryptPasswordEncoder|Argon2PasswordEncoder",
        "Weak hash used for passwords": r"(md5|sha1)\s*\(.*pass|pass\w*\s*=.*(md5|sha1)\(|hashlib\.(md5|sha1)\(.*pass",
    },
    good=["bcrypt/argon2/scrypt/pbkdf2"],
    bad=["Weak hash used for passwords"],
    describe="Password hashing",
    none_msg="No password hashing found – N/A if authentication is delegated to an IdP (document this).",
)

_transit = _code_check(
    "check_encryption_in_transit",
    ["DP-03"],
    {
        "HTTPS/TLS enforcement": r"SECURE_SSL_REDIRECT|HSTS|Strict-Transport-Security|requiresSecure|helmet\(|ssl_context|sslmode=require|https_only|force_ssl",
        "TLS verification disabled": r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|InsecureSkipVerify\s*:\s*true|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['\"]?0|CURLOPT_SSL_VERIFYPEER\s*,\s*false",
        "Plain HTTP endpoint": r"['\"]http://(?!localhost|127\.0\.0\.1|0\.0\.0\.0|schemas\.|www\.w3\.org|json-schema|example\.com|\$\{)[^'\"]+['\"]",
    },
    good=["HTTPS/TLS enforcement"],
    bad=["TLS verification disabled", "Plain HTTP endpoint"],
    describe="Encryption in transit",
    none_msg="No explicit HTTPS enforcement found in code – provide load balancer / ingress TLS config.",
)

_validation = _code_check(
    "check_input_validation",
    ["PI-02"],
    {
        "Schema validation library": r"pydantic|marshmallow|cerberus|jsonschema|\bzod\b|\bjoi\b|yup|class-validator|express-validator|@Valid\b|javax\.validation|jakarta\.validation|FluentValidation",
        "Raw SQL string formatting": r"(execute|query)\s*\(\s*f?['\"][^'\"]*(SELECT|INSERT|UPDATE|DELETE)[^'\"]*['\"]\s*(%|\+|\.format)|f['\"](SELECT|INSERT|UPDATE|DELETE)\b[^'\"]*\{",
    },
    good=["Schema validation library"],
    bad=["Raw SQL string formatting"],
    describe="Input validation",
    none_msg="No validation framework detected – provide validation code samples and negative tests.",
)

_monitoring = _code_check(
    "check_error_monitoring",
    ["PI-03", "OPS-04"],
    {
        "Error tracking / APM SDK": r"sentry|datadog|ddtrace|newrelic|new_relic|opentelemetry|applicationinsights|elastic-apm|honeybadger|rollbar|bugsnag|prometheus_client|prom-client"
    },
    good=["Error tracking / APM SDK"],
    describe="Error monitoring / APM",
    none_msg="No error tracking or APM SDK found – provide monitoring configuration from the platform.",
)

_logging = _code_check(
    "check_audit_logging",
    ["OPS-02"],
    {
        "Audit logging": r"audit[_\s-]?log|AuditLog|audit_event|log\w*\.(info|warning)\(.*(login|logout|delete|export|permission|role)",
        "Structured logging": r"structlog|loguru|winston|pino|logback|log4j|serilog|logging\.getLogger|json_logger",
    },
    good=["Audit logging", "Structured logging"],
    describe="Application audit logging",
    none_msg="No audit logging of login/admin/export actions found – provide the audit logging design and sample logs.",
)

_session = _code_check(
    "check_session_timeout",
    ["AC-10"],
    {
        "Session timeout configured": r"SESSION_COOKIE_AGE|PERMANENT_SESSION_LIFETIME|session\.timeout|server\.servlet\.session\.timeout|maxAge|expiresIn|ACCESS_TOKEN_EXPIRE|token_expir|idle_?timeout|session_expir|exp_delta|SIMPLE_JWT"
    },
    good=["Session timeout configured"],
    describe="Session timeout",
    none_msg="No session/token expiry setting found – N/A if sessions are handled by the IdP (document this).",
)

_integrity = _code_check(
    "check_data_integrity",
    ["PI-05"],
    {
        "DB constraints / transactions": r"ForeignKey|UniqueConstraint|CheckConstraint|unique\s*=\s*True|nullable\s*=\s*False|@Transactional|transaction\.atomic|BEGIN TRANSACTION|with_for_update|\.transaction\(",
        "Data change audit trail": r"django-simple-history|HistoricalRecords|paper_trail|audited|envers|@Audited|created_by|updated_by|audit_trail",
    },
    good=["DB constraints / transactions", "Data change audit trail"],
    describe="Stored data integrity",
    none_msg="No integrity constraints or audit trail found – provide database design evidence.",
)


@tool()
async def check_password_hashing(payload: dict) -> dict:
    """AC-04: passwords hashed with bcrypt/argon2/scrypt/PBKDF2; flags MD5/SHA1 password hashing."""
    return await _password(payload)


@tool()
async def check_encryption_in_transit(payload: dict) -> dict:
    """DP-03: HTTPS/TLS enforcement in code; flags disabled TLS verification and plain-HTTP endpoints."""
    return await _transit(payload)


@tool()
async def check_input_validation(payload: dict) -> dict:
    """PI-02: schema validation libraries in use; flags SQL built with string formatting."""
    return await _validation(payload)


@tool()
async def check_error_monitoring(payload: dict) -> dict:
    """PI-03, OPS-04: error tracking / APM SDK (Sentry, Datadog, OpenTelemetry…) integrated."""
    return await _monitoring(payload)


@tool()
async def check_audit_logging(payload: dict) -> dict:
    """OPS-02: audit logging of login, admin and data-export actions."""
    return await _logging(payload)


@tool()
async def check_session_timeout(payload: dict) -> dict:
    """AC-10: session / token expiry configured."""
    return await _session(payload)


@tool()
async def check_data_integrity(payload: dict) -> dict:
    """PI-05: database constraints, transactions and data-change audit trail."""
    return await _integrity(payload)


@tool()
async def check_ai_usage(payload: dict) -> dict:
    """AI-01: if the repo uses AI/LLM SDKs, check for guardrails and evaluation."""
    controls = ["AI-01"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        hits = await search_code(
            gh,
            snap,
            {
                "ai_sdk": r"\b(openai|anthropic|langchain|langgraph|llama_index|vertexai|bedrock|google\.generativeai|cohere)\b",
                "guardrails": r"guardrail|nemoguardrails|llm[-_]guard|prompt[_\s-]?injection|moderation|content[_\s-]?filter|presidio",
                "evaluation": r"ragas|deepeval|promptfoo|langsmith|trulens|eval(uation)?_set|golden_set",
                "usage_logging": r"langsmith|langfuse|opentelemetry|callbacks?\s*=|log\w*\.(info|debug)\(.*(prompt|completion|token)",
            },
        )
        if not hits["ai_sdk"]:
            return result(
                "check_ai_usage",
                controls,
                "not_applicable",
                repo=snap.full_name,
                summary="No AI/LLM SDK usage found in this repository.",
            )
        checks = {
            "guardrails / prompt-injection defences": bool(hits["guardrails"]),
            "evaluation / testing of AI output": bool(hits["evaluation"]),
            "logging of AI usage": bool(hits["usage_logging"]),
        }
        missing = [k for k, v in checks.items() if not v]
        return result(
            "check_ai_usage",
            controls,
            status_from(len(checks) - len(missing), len(checks)),
            repo=snap.full_name,
            summary=f"AI SDKs used ({len(hits['ai_sdk'])} references); {len(checks) - len(missing)}/{len(checks)} governance checks met.",
            findings=[f"Missing: {m}" for m in missing]
            + ["Attach security design review of AI features (manual)."],
            evidence={k: v[:5] for k, v in hits.items() if v},
        )

    return await _repo_check(payload, "check_ai_usage", controls, run)


@tool()
async def check_documentation(payload: dict) -> dict:
    """PI-01, GOV-12, BC-01: README, API docs (OpenAPI), architecture docs, data dictionary."""
    controls = ["PI-01", "GOV-12", "BC-01"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        found = {
            "README": snap.find("readme*"),
            "API specification (OpenAPI/Swagger)": snap.find(
                "*openapi*.y*ml", "*openapi*.json", "*swagger*.y*ml", "*swagger*.json"
            ),
            "Architecture docs / diagrams": snap.find(
                "*architecture*", "docs/*.drawio", "*.puml", "*diagram*", "docs/adr/*"
            ),
            "Data dictionary / schema docs": snap.find(
                "*data*dictionary*", "*schema*.md", "docs/*data*model*", "*erd*"
            ),
            "Runbooks / operations docs": snap.find("*runbook*", "docs/*operations*", "*playbook*"),
        }
        readme_ok = False
        if found["README"]:
            txt = (await read_files(gh, snap, found["README"][:1])).get(found["README"][0], "")
            readme_ok = len(txt) > 500
        missing = [k for k, v in found.items() if not v]
        if found["README"] and not readme_ok:
            missing.append("README is very short (<500 characters)")
        met = len(found) - len([k for k in found if not found[k]])
        return result(
            "check_documentation",
            controls,
            status_from(met, len(found)),
            repo=snap.full_name,
            summary=f"{met}/{len(found)} documentation types present.",
            findings=[f"Missing: {m}" for m in missing],
            evidence={k: v[:15] for k, v in found.items()},
        )

    return await _repo_check(payload, "check_documentation", controls, run)


@tool()
async def scan_production_data(payload: dict) -> dict:
    """DP-08: look for production data in the repo (DB dumps, real-looking PII in fixtures) and masking tooling."""
    controls = ["DP-08"]

    async def run(gh: GitHubClient, snap: RepoSnapshot, p: dict) -> dict:
        dumps = [
            b["path"]
            for b in snap.tree
            if re.search(
                r"(dump|backup|prod|export).*\.(sql|bak|dump|csv|xlsx|json)$|\.(bak|dump|sqlite3?|db)$",
                b["path"],
                re.I,
            )
            and not re.search(r"node_modules|test|fixture|sample|example", b["path"], re.I)
        ]
        large_data = [
            b["path"]
            for b in snap.tree
            if b["path"].lower().endswith((".csv", ".xlsx", ".json", ".sql"))
            and b.get("size", 0) > 1_000_000
        ]
        pii = await search_code(
            gh,
            snap,
            {
                "email": r"[A-Za-z0-9._%+-]+@(?!example\.|test\.|localhost|users\.noreply|email\.com)[A-Za-z0-9-]+\.(com|net|org|io|in|co)\b",
                "card number": r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2})[ -]?\d{4}[ -]?\d{4}[ -]?\d{3,4}\b",
                "SSN / Aadhaar-like": r"\b\d{3}-\d{2}-\d{4}\b|\b\d{4}\s\d{4}\s\d{4}\b",
            },
            extensions={".sql", ".csv", ".json", ".yaml", ".yml"},
            max_hits_per_pattern=10,
        )
        masking = await search_code(
            gh,
            snap,
            {"masking": r"faker|factory_boy|mimesis|@faker-js|anonymi[sz]|mask(ing)?_|synthetic"},
        )
        pii_hits = [dict(h, type=k) for k, v in pii.items() for h in v]
        findings = (
            [f"Possible database dump / data export committed: {d}" for d in dumps[:20]]
            + [f"Large data file (>1 MB): {d}" for d in large_data[:10]]
            + [f"Possible real {h['type']} in {h['path']}:{h['line']}" for h in pii_hits[:20]]
        )
        status = "fail" if dumps or pii_hits else ("pass" if masking["masking"] else "partial")
        if not masking["masking"]:
            findings.append("No test-data generation / masking tooling found (e.g. Faker).")
        return result(
            "scan_production_data",
            controls,
            status,
            repo=snap.full_name,
            summary=f"{len(dumps)} possible dumps, {len(pii_hits)} possible PII values, masking tooling: {bool(masking['masking'])}.",
            findings=findings,
            evidence={"masking_tool_samples": masking["masking"][:5]},
        )

    return await _repo_check(payload, "scan_production_data", controls, run)


# --------------------------------------------------------------------------- reporting

STATUS_RANK = {"fail": 0, "error": 1, "partial": 2, "manual": 3, "pass": 4, "not_applicable": 5}


@tool()
async def build_compliance_report(payload: dict) -> dict:
    """Aggregate tool results into a per-control SOC 2 report.

    Payload: {controls: [...from load_controls], results: [...tool results], owner, lookback_days}
    Returns per-control status, summary counts, a Markdown report, and (if openpyxl is
    available) an Excel report saved under SOC2_REPORT_DIR (default ./reports).
    """
    controls = payload.get("controls") or []
    results = payload.get("results") or []
    by_control: dict[str, list[dict]] = {}
    for r in results:
        for cid in r.get("control_ids", []):
            by_control.setdefault(cid, []).append(r)

    rows = []
    for c in controls:
        rs = by_control.get(c["control_id"], [])
        if not c.get("tools"):
            status = "manual"
        elif not rs:
            status = "error"
        else:
            relevant = [r["status"] for r in rs if r["status"] != "not_applicable"] or [
                "not_applicable"
            ]
            worst = min(relevant, key=lambda s: STATUS_RANK.get(s, 1))
            status = "partial" if worst == "fail" and any(s == "pass" for s in relevant) else worst
        findings = [f"[{r.get('repo')}] {f}" for r in rs for f in r.get("findings", [])]
        rows.append(
            {
                "control_id": c["control_id"],
                "title": c.get("title"),
                "tsc": c.get("tsc"),
                "role": c.get("role"),
                "frequency": c.get("frequency"),
                "automation": "automated" if c.get("tools") else "manual",
                "status": status,
                "repos_checked": sorted({r.get("repo") for r in rs if r.get("repo")}),
                "findings": findings[:50],
                "manual_evidence": (
                    c.get("evidence_required") if status in ("manual", "partial", "error") else None
                ),
            }
        )
    rows.sort(key=lambda x: (STATUS_RANK.get(x["status"], 9), x["control_id"]))
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1

    md = (
        [
            "# SOC 2 Development Controls – Git Scan Report",
            f"Owner: **{payload.get('owner')}** · Lookback: {payload.get('lookback_days', 90)} days · Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC",
            "",
            "| Status | Controls |",
            "|---|---|",
        ]
        + [
            f"| {k} | {v} |"
            for k, v in sorted(counts.items(), key=lambda kv: STATUS_RANK.get(kv[0], 9))
        ]
        + [""]
    )
    for r in rows:
        md.append(f"## {r['control_id']} – {r['title']} · **{r['status'].upper()}**")
        for f in r["findings"][:10]:
            md.append(f"- {f}")
        if r["manual_evidence"]:
            md.append(f"- _Manual evidence:_ {r['manual_evidence'].replace(chr(10), ' ')}")
        md.append("")
    report_md = "\n".join(md)

    excel_path = None
    try:
        excel_path = _write_excel(rows, results, payload.get("owner") or "org")
    except Exception as e:  # noqa: BLE001 – Excel is optional
        excel_path = f"not written: {e!r}"

    return {
        "summary": counts,
        "controls": rows,
        "report_markdown": report_md,
        "excel_report": excel_path,
    }


def _write_excel(rows: list[dict], results: list[dict], owner: str) -> str:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill

    fills = {
        "pass": "C6EFCE",
        "fail": "FFC7CE",
        "partial": "FFEB9C",
        "manual": "DDEBF7",
        "error": "F4B084",
        "not_applicable": "EDEDED",
    }
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Control Status"
    head = [
        "Control ID",
        "Title",
        "TSC",
        "Role",
        "Frequency",
        "Automation",
        "Status",
        "Repos Checked",
        "Findings",
        "Manual Evidence Needed",
    ]
    ws.append(head)
    for r in rows:
        ws.append(
            [
                r["control_id"],
                r["title"],
                r["tsc"],
                r["role"],
                r["frequency"],
                r["automation"],
                r["status"],
                ", ".join(r["repos_checked"]),
                "\n".join(r["findings"][:20]),
                r["manual_evidence"] or "",
            ]
        )
        ws.cell(ws.max_row, 7).fill = PatternFill("solid", fgColor=fills.get(r["status"], "FFFFFF"))
    ws2 = wb.create_sheet("Check Results")
    ws2.append(["Repo", "Check", "Controls", "Status", "Summary", "Findings"])
    for r in results:
        ws2.append(
            [
                r.get("repo"),
                r.get("check"),
                ", ".join(r.get("control_ids", [])),
                r.get("status"),
                r.get("summary"),
                "\n".join(r.get("findings", [])[:20]),
            ]
        )
    for sheet, widths in (
        (ws, [11, 38, 14, 13, 12, 12, 12, 30, 70, 50]),
        (ws2, [30, 30, 18, 12, 60, 70]),
    ):
        for i, w in enumerate(widths, 1):
            sheet.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E79")
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        sheet.freeze_panes = "A2"
    out_dir = Path(os.getenv("SOC2_REPORT_DIR", "reports"))
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"soc2_git_scan_{owner}_{datetime.now():%Y%m%d_%H%M}.xlsx"
    wb.save(path)
    return str(path.resolve())
