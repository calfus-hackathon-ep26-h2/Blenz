"""SOC 2 checks over Jira issues (access, vulnerabilities, pen tests, training, change, DSR).

Pure functions only (no network, no clock): the caller passes the data and the
"as of" date, so results are reproducible and easy to unit test.

Issue dict:  key, summary, type, status, priority, created, resolved, due, labels
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any

DONE = "done"

# Remediation SLAs in days, by Jira priority.
VULN_SLA_DAYS = {"highest": 7, "high": 30, "medium": 90, "low": 180, "lowest": 180}
ACCESS_REVIEW_MAX_AGE_DAYS = 120  # quarterly review plus a grace period
ACCESS_REVIEW_MAX_OPEN_DAYS = 30
OFFBOARDING_MAX_DAYS = 3
TRAINING_MAX_AGE_DAYS = 365
CHANGE_RECORD_MAX_AGE_DAYS = 90
DSR_MAX_DAYS = 30  # GDPR Art. 12(3): one month

SEVERITY_WEIGHT = {"critical": 3, "high": 2, "medium": 1}


@dataclass
class Check:
    id: str
    control: str
    title: str
    severity: str
    passed: bool
    detail: str
    evidence: list[str] = field(default_factory=list)
    remediation: str = ""


def _d(value: str | None) -> date | None:
    """Parse the date part of a Jira/ISO timestamp, or None."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")[:25]).date()
    except ValueError:
        return date.fromisoformat(value[:10])


def _is_done(issue: dict) -> bool:
    return (issue.get("status") or "").lower() == DONE


def _of_type(issues: list[dict], issue_type: str) -> list[dict]:
    return [i for i in issues if (i.get("type") or "").lower() == issue_type.lower()]


def _age(issue: dict, today: date) -> int:
    return (today - _d(issue["created"])).days


def _took(issue: dict) -> int | None:
    created, resolved = _d(issue.get("created")), _d(issue.get("resolved"))
    return (resolved - created).days if created and resolved else None


# ----------------------------------------------------------------------------- Jira checks


def _access_reviews(issues: list[dict], today: date) -> list[Check]:
    reviews = _of_type(issues, "Access Review")
    done = [i for i in reviews if _is_done(i)]
    last = max(done, key=lambda i: _d(i.get("resolved") or i["created"]), default=None)
    last_age = (today - _d(last.get("resolved") or last["created"])).days if last else None
    recent = last is not None and last_age <= ACCESS_REVIEW_MAX_AGE_DAYS
    stale_open = [
        i for i in reviews if not _is_done(i) and _age(i, today) > ACCESS_REVIEW_MAX_OPEN_DAYS
    ]
    return [
        Check(
            "JIRA-AR-RECENT",
            "CC6.2",
            "Quarterly user access review completed",
            "high",
            recent,
            f"Last completed review: {last['key']} ({last_age} days ago)"
            if last
            else "No completed access review found",
            [last["key"]] if last else [],
            "Run and close a user access review covering all production systems every quarter.",
        ),
        Check(
            "JIRA-AR-OPEN",
            "CC6.3",
            "No access review left open past 30 days",
            "high",
            not stale_open,
            "All access reviews closed on time"
            if not stale_open
            else f"{len(stale_open)} access review(s) open > {ACCESS_REVIEW_MAX_OPEN_DAYS} days",
            [i["key"] for i in stale_open],
            "Finish the open access review, record removed/changed access, and close the ticket.",
        ),
    ]


def _offboarding(issues: list[dict], today: date) -> list[Check]:
    items = _of_type(issues, "Offboarding")
    late = [
        i
        for i in items
        if (not _is_done(i) and _age(i, today) > OFFBOARDING_MAX_DAYS)
        or (_took(i) is not None and _took(i) > OFFBOARDING_MAX_DAYS)
    ]
    return [
        Check(
            "JIRA-OFFBOARD",
            "CC6.2",
            "Leavers' access revoked within 3 days",
            "high",
            bool(items) and not late,
            "No offboarding records found"
            if not items
            else f"{len(items) - len(late)}/{len(items)} offboardings completed "
            f"within {OFFBOARDING_MAX_DAYS} days",
            [i["key"] for i in (late or items)],
            "Revoke all access on the leaver's last day and record it in an Offboarding ticket.",
        )
    ]


def _vulnerabilities(issues: list[dict], today: date) -> list[Check]:
    def sla(i: dict) -> int:
        return VULN_SLA_DAYS.get((i.get("priority") or "medium").lower(), 90)

    vulns = _of_type(issues, "Security Vulnerability")
    open_breach = [i for i in vulns if not _is_done(i) and _age(i, today) > sla(i)]
    open_critical = [
        i
        for i in vulns
        if not _is_done(i)
        and (i.get("priority") or "").lower() in ("highest", "high")
        and _age(i, today) > sla(i)
    ]
    late_fixed = [i for i in vulns if _is_done(i) and (_took(i) or 0) > sla(i)]
    return [
        Check(
            "JIRA-VULN-OPEN",
            "CC7.1",
            "No vulnerabilities open past remediation SLA",
            "critical" if open_critical else "high",
            not open_breach,
            "All open vulnerabilities are within SLA"
            if not open_breach
            else f"{len(open_breach)} vulnerability(ies) past SLA "
            f"(Critical 7d / High 30d / Medium 90d)",
            [f"{i['key']} ({i.get('priority')}, open {_age(i, today)}d)" for i in open_breach],
            "Fix or formally risk-accept each overdue vulnerability; track SLA by severity.",
        ),
        Check(
            "JIRA-VULN-SLA",
            "CC7.4",
            "Resolved vulnerabilities were fixed within SLA",
            "medium",
            not late_fixed,
            f"{len(vulns) - len(late_fixed)}/{len(vulns)} vulnerabilities handled within SLA"
            if vulns
            else "No vulnerability records",
            [i["key"] for i in late_fixed],
            "Shorten time-to-fix for high-severity issues to meet the documented SLA.",
        ),
    ]


def _pentest(issues: list[dict], today: date) -> list[Check]:
    findings = _of_type(issues, "Pen Test Finding")
    overdue = [
        i
        for i in findings
        if not _is_done(i)
        and _age(i, today) > VULN_SLA_DAYS.get((i.get("priority") or "medium").lower(), 90)
    ]
    recent = [i for i in findings if _age(i, today) <= 365]
    return [
        Check(
            "JIRA-PENTEST-FIX",
            "CC4.2",
            "Penetration test findings remediated",
            "critical",
            not overdue,
            "All pen test findings remediated"
            if not overdue
            else f"{len(overdue)} pen test finding(s) still open past SLA",
            [f"{i['key']} (open {_age(i, today)}d)" for i in overdue],
            "Remediate the open findings and ask the testers for a retest.",
        ),
        Check(
            "JIRA-PENTEST-RECENT",
            "CC4.1",
            "Penetration test in the last 12 months",
            "high",
            bool(recent),
            f"{len(recent)} finding(s) from a test in the last 12 months"
            if recent
            else "No pen test activity in the last 12 months",
            [i["key"] for i in recent[:3]],
            "Commission an independent penetration test at least annually.",
        ),
    ]


def _training(issues: list[dict], today: date) -> list[Check]:
    done = [
        i
        for i in _of_type(issues, "Training")
        if _is_done(i)
        and (today - _d(i.get("resolved") or i["created"])).days <= TRAINING_MAX_AGE_DAYS
    ]
    return [
        Check(
            "JIRA-TRAINING",
            "CC1.4",
            "Security awareness training in the last 12 months",
            "medium",
            bool(done),
            f"Completed: {done[0]['key']}"
            if done
            else "No completed training in the last 12 months",
            [i["key"] for i in done],
            "Run annual security training for all staff and record completion.",
        )
    ]


def _changes(issues: list[dict], today: date) -> list[Check]:
    recent = [i for i in _of_type(issues, "Change") if _age(i, today) <= CHANGE_RECORD_MAX_AGE_DAYS]
    return [
        Check(
            "JIRA-CHANGE",
            "CC8.1",
            "Production changes are recorded and approved",
            "high",
            bool(recent),
            f"{len(recent)} change record(s) in the last {CHANGE_RECORD_MAX_AGE_DAYS} days"
            if recent
            else "No change records - releases are not tracked",
            [i["key"] for i in recent[:5]],
            "Create a Change ticket for every production release, linked to the PR and approval.",
        )
    ]


def _dsr(issues: list[dict], today: date) -> list[Check]:
    items = _of_type(issues, "Data Subject Request")
    late = [
        i
        for i in items
        if (not _is_done(i) and _age(i, today) > DSR_MAX_DAYS)
        or (_took(i) is not None and _took(i) > DSR_MAX_DAYS)
    ]
    return [
        Check(
            "JIRA-DSR",
            "P5.1",
            "Data subject requests answered within 30 days",
            "critical" if any(not _is_done(i) for i in late) else "high",
            not late,
            f"{len(items) - len(late)}/{len(items)} requests answered within {DSR_MAX_DAYS} days"
            if items
            else "No data subject requests recorded",
            [
                f"{i['key']} ({'open' if not _is_done(i) else 'took'} "
                f"{_age(i, today) if not _is_done(i) else _took(i)}d)"
                for i in late
            ],
            "Answer every data subject request within one month and log the response date.",
        )
    ]


# ---------------------------------------------------------------------------------- report


def assess(project_key: str, issues: list[dict], as_of: str | None = None) -> dict[str, Any]:
    """Run every check and return a scored report."""
    today = date.fromisoformat(as_of) if as_of else date.today()
    checks = (
        _access_reviews(issues, today)
        + _offboarding(issues, today)
        + _vulnerabilities(issues, today)
        + _pentest(issues, today)
        + _training(issues, today)
        + _changes(issues, today)
        + _dsr(issues, today)
    )
    total = sum(SEVERITY_WEIGHT[c.severity] for c in checks)
    earned = sum(SEVERITY_WEIGHT[c.severity] for c in checks if c.passed)
    score = round(100 * earned / total, 1) if total else 0.0
    failed = [c for c in checks if not c.passed]
    critical_gaps = [c for c in failed if c.severity == "critical"]
    status = "PASSED" if score >= 80 and not critical_gaps else "FAILED"
    if status == "PASSED" and failed:
        status = "PASSED_WITH_OBSERVATIONS"
    return {
        "project_key": project_key,
        "framework": "SOC 2",
        "source": "jira",
        "as_of": today.isoformat(),
        "score": score,
        "status": status,
        "summary": {
            "checks": len(checks),
            "passed": len(checks) - len(failed),
            "failed": len(failed),
            "critical_gaps": len(critical_gaps),
            "jira_issues_scanned": len(issues),
        },
        "findings": [asdict(c) for c in sorted(failed, key=lambda c: -SEVERITY_WEIGHT[c.severity])],
        "passed_checks": [
            {"id": c.id, "control": c.control, "title": c.title, "detail": c.detail}
            for c in checks
            if c.passed
        ],
    }
