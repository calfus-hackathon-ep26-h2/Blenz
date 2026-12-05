"""Unit tests for the Jira SOC 2 rules (no network)."""

from src.tools.compliance import assess

AS_OF = "2026-12-04"


def issue(
    key, type_, status="Done", priority="Medium", created="2026-10-01", resolved="2026-10-03"
):
    return {
        "key": key,
        "type": type_,
        "status": status,
        "priority": priority,
        "created": created,
        "resolved": resolved if status == "Done" else None,
        "summary": key,
        "labels": [],
        "due": None,
    }


def compliant_issues():
    return [
        issue("A-1", "Access Review", created="2026-10-01", resolved="2026-10-04"),
        issue("A-2", "Offboarding", created="2026-08-12", resolved="2026-08-14"),
        issue("A-3", "Security Vulnerability", "Done", "High", "2026-09-02", "2026-09-14"),
        issue("A-4", "Pen Test Finding", "Done", "High", "2026-03-20", "2026-04-10"),
        issue("A-5", "Training", created="2026-04-01", resolved="2026-05-15"),
        issue("A-6", "Change", created="2026-10-20", resolved="2026-10-21"),
        issue("A-7", "Data Subject Request", created="2026-10-02", resolved="2026-10-15"),
    ]


def ids(report):
    return {f["id"] for f in report["findings"]}


def test_fully_compliant_project_passes():
    report = assess("HPAY", compliant_issues(), AS_OF)
    assert report["score"] == 100.0
    assert report["status"] == "PASSED"
    assert report["source"] == "jira"


def test_open_critical_vulnerability_fails_the_project():
    issues = compliant_issues() + [
        issue("A-8", "Security Vulnerability", "To Do", "Highest", "2026-08-01")
    ]
    report = assess("GOAT", issues, AS_OF)
    assert "JIRA-VULN-OPEN" in ids(report)
    assert report["status"] == "FAILED"


def test_vulnerability_within_sla_is_fine():
    issues = compliant_issues() + [
        issue("A-9", "Security Vulnerability", "In Progress", "Medium", "2026-11-18")
    ]
    assert "JIRA-VULN-OPEN" not in ids(assess("TSS", issues, AS_OF))


def test_late_data_subject_request_is_flagged():
    issues = compliant_issues() + [
        issue("A-10", "Data Subject Request", created="2026-10-02", resolved="2026-11-20")
    ]
    assert "JIRA-DSR" in ids(assess("PHRX", issues, AS_OF))


def test_open_access_review_is_flagged():
    issues = compliant_issues() + [issue("A-11", "Access Review", "In Progress", "High")]
    assert "JIRA-AR-OPEN" in ids(assess("PHRX", issues, AS_OF))


def test_no_change_records_is_flagged():
    issues = [i for i in compliant_issues() if i["type"] != "Change"]
    assert "JIRA-CHANGE" in ids(assess("GOAT", issues, AS_OF))
