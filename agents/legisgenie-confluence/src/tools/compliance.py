"""SOC 2 checks over Confluence policy documents.

Pure functions only (no network, no clock): the caller passes the pages and the
"as of" date, so results are reproducible and easy to unit test.

Page dict:  title, labels, last_reviewed (YYYY-MM-DD or None)
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any

DOC_MAX_AGE_DAYS = 365
SEVERITY_WEIGHT = {"critical": 3, "high": 2, "medium": 1}

# Policy documents an auditor expects, matched by Confluence label.
# (check id, SOC 2 control, title, accepted labels, severity)
REQUIRED_DOCUMENTS = [
    ("DOC-ARCH", "CC2.1", "System architecture & data flow", {"architecture"}, "medium"),
    ("DOC-SDLC", "CC8.1", "SDLC & change management policy", {"sdlc", "change-management"}, "high"),
    ("DOC-CODE", "CC8.1", "Secure coding standard", {"secure-coding"}, "medium"),
    ("DOC-THREAT", "CC3.2", "Threat model", {"threat-model"}, "medium"),
    ("DOC-CLASS", "C1.1", "Data classification & dictionary", {"data-classification"}, "medium"),
    ("DOC-RETAIN", "C1.2", "Data retention schedule", {"retention"}, "medium"),
    ("DOC-TESTDATA", "CC8.1", "Test data policy", {"test-data"}, "medium"),
    ("DOC-IR", "CC7.3", "Incident response plan", {"incident-response", "incident"}, "critical"),
    ("DOC-BCP", "A1.2", "Business continuity & DR plan", {"bcp", "dr"}, "high"),
    ("DOC-RISK", "CC3.1", "Risk register / risk assessment", {"risk-assessment", "risk"}, "high"),
    ("DOC-DPIA", "P3.1", "Data protection impact assessment", {"dpia"}, "medium"),
    (
        "DOC-PRIV",
        "P1.1",
        "Privacy notice & processing record",
        {"privacy-notice", "ropa"},
        "medium",
    ),
    ("DOC-VENDOR", "CC9.2", "Vendor & sub-processor register", {"vendors"}, "high"),
    ("DOC-PENTEST", "CC4.1", "Penetration test report", {"pentest"}, "high"),
    ("DOC-ACCESS", "CC6.2", "Access review procedure", {"access-review"}, "medium"),
]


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


def _document_check(spec: tuple, pages: list[dict], today: date) -> Check:
    check_id, control, title, labels, severity = spec
    matches = [p for p in pages if labels & {lbl.lower() for lbl in p.get("labels", [])}]
    best = max(matches, key=lambda p: p.get("last_reviewed") or "", default=None)
    if not best:
        return Check(
            check_id, control, title, severity, False, "Missing", [],
            f"Write and approve a {title.lower()}.",
        )  # fmt: skip
    name = best["title"]
    reviewed = date.fromisoformat(best["last_reviewed"]) if best.get("last_reviewed") else None
    age = (today - reviewed).days if reviewed else None
    if "draft" in name.lower():
        passed, detail, fix = False, f"'{name}' is still a draft", "Finalise and approve it."
    elif age is None:
        passed, detail, fix = False, f"'{name}' has no review date", "Add a 'Last reviewed' date."
    elif age > DOC_MAX_AGE_DAYS:
        passed = False
        detail = f"'{name}' last reviewed {best['last_reviewed']} ({age} days ago)"
        fix = "Review and re-approve the document (at least yearly)."
    else:
        passed, detail, fix = True, f"'{name}' reviewed {best['last_reviewed']}", ""
    return Check(check_id, control, title, severity, passed, detail, [name], fix)


def assess(space_key: str, pages: list[dict], as_of: str | None = None) -> dict[str, Any]:
    """Check every required document and return a scored report."""
    today = date.fromisoformat(as_of) if as_of else date.today()
    checks = [_document_check(spec, pages, today) for spec in REQUIRED_DOCUMENTS]
    total = sum(SEVERITY_WEIGHT[c.severity] for c in checks)
    earned = sum(SEVERITY_WEIGHT[c.severity] for c in checks if c.passed)
    score = round(100 * earned / total, 1) if total else 0.0
    failed = [c for c in checks if not c.passed]
    critical_gaps = [c for c in failed if c.severity == "critical"]
    status = "PASSED" if score >= 80 and not critical_gaps else "FAILED"
    if status == "PASSED" and failed:
        status = "PASSED_WITH_OBSERVATIONS"
    return {
        "space_key": space_key,
        "framework": "SOC 2",
        "source": "confluence",
        "as_of": today.isoformat(),
        "score": score,
        "status": status,
        "summary": {
            "checks": len(checks),
            "passed": len(checks) - len(failed),
            "failed": len(failed),
            "critical_gaps": len(critical_gaps),
            "missing_documents": sum(1 for c in failed if c.detail == "Missing"),
            "confluence_pages_scanned": len(pages),
        },
        "findings": [asdict(c) for c in sorted(failed, key=lambda c: -SEVERITY_WEIGHT[c.severity])],
        "passed_checks": [
            {"id": c.id, "control": c.control, "title": c.title, "detail": c.detail}
            for c in checks
            if c.passed
        ],
    }
