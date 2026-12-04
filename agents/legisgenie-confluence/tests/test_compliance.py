"""Unit tests for the Confluence SOC 2 rules (no network)."""

from src.tools.compliance import REQUIRED_DOCUMENTS, assess

AS_OF = "2026-12-04"


def all_docs(reviewed="2026-06-01"):
    return [
        {"title": title, "labels": [sorted(labels)[0]], "last_reviewed": reviewed}
        for _, _, title, labels, _ in REQUIRED_DOCUMENTS
    ]


def ids(report):
    return {f["id"] for f in report["findings"]}


def test_complete_and_current_policies_pass():
    report = assess("HPAY", all_docs(), AS_OF)
    assert report["score"] == 100.0
    assert report["status"] == "PASSED"
    assert report["source"] == "confluence"


def test_missing_document_is_flagged():
    docs = [d for d in all_docs() if d["labels"] != ["dpia"]]
    report = assess("PHRX", docs, AS_OF)
    assert "DOC-DPIA" in ids(report)
    assert report["summary"]["missing_documents"] == 1


def test_stale_document_is_flagged():
    docs = all_docs()
    docs[0]["last_reviewed"] = "2024-03-18"
    assert "DOC-ARCH" in ids(assess("GOAT", docs, AS_OF))


def test_draft_incident_plan_fails_the_space():
    docs = [d for d in all_docs() if d["title"] != "Incident response plan"]
    docs.append(
        {
            "title": "Incident process (draft)",
            "labels": ["incident-response"],
            "last_reviewed": "2026-06-01",
        }
    )
    report = assess("CLP", docs, AS_OF)
    assert "DOC-IR" in ids(report)
    assert report["status"] == "FAILED"


def test_page_without_review_date_is_flagged():
    docs = all_docs()
    docs[1]["last_reviewed"] = None
    assert "DOC-SDLC" in ids(assess("TSS", docs, AS_OF))
