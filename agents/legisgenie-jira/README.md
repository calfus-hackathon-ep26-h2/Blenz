# legisgenie-jira: Jira compliance agent

An Aetherion agent for the **Connect → Assess** steps of LegisGenie. You give it a Jira project key. It reads every issue in the project, checks the evidence against SOC 2 controls, and returns a score, a status and the gaps, each with a remediation step. Its companion agent, `legisgenie-confluence`, checks policy documents.

```
Aetherion agent ──► LegisGenie backend (/connections/{integration}/{connection_id}/token) ──► Nango
      │                       returns the Atlassian email + API token
      └──► Jira REST v3 (https://<site>.atlassian.net/rest/api/3/search/jql)
```

The agent never holds credentials. The fetch tool asks the backend for them, uses them, and returns only the issue data.

## Input and output

The agent takes the same four inputs as every LegisGenie agent:

| Input | Required | Example |
|---|---|---|
| `backend_api_url` | yes | `https://<name>.ngrok-free.dev` (or `http://localhost:8000` locally) |
| `connection_id` | yes | Nango connection ID that holds the Atlassian email and API token |
| `integration` | yes | `jira` |
| `extras` | no* | `{"project_key": "GOAT", "as_of": "2026-12-04"}` |

`extras` takes JSON or `key=value` lines. It accepts these keys:
- `project_key` (\* required: TSS, GOAT, HPAY, PHRX, CLP, …)
- `as_of` (YYYY-MM-DD, defaults to today)
- `atlassian_url` (defaults to `ATLASSIAN_BASE_URL`)

The output has `score` (0–100), `status`, `summary`, `findings` and `passed_checks`. `status` is `PASSED`, `PASSED_WITH_OBSERVATIONS` or `FAILED`. Each item in `findings` has an id, a SOC 2 control, a severity, a detail, the evidence keys and a remediation step.

## Checks

The score is weighted by severity: critical 3, high 2, medium 1. A project fails if it scores under 80 or has any failed critical check.

| Check | Control |
|---|---|
| Quarterly access review completed in the last 120 days | CC6.2 |
| No access review left open for more than 30 days | CC6.3 |
| Offboarding completed within 3 days | CC6.2 |
| No vulnerability open past its SLA (Highest 7d, High 30d, Medium 90d, Low 180d) | CC7.1 |
| Resolved vulnerabilities were fixed within their SLA | CC7.4 |
| Pen test findings remediated | CC4.2 |
| A pen test in the last 12 months | CC4.1 |
| Security training in the last 12 months | CC1.4 |
| Change records for production releases in the last 90 days | CC8.1 |
| Data subject requests answered within 30 days | P5.1 |

Results against the hackathon demo data, as of 2026-12-04:

| Project | Score | Status | Gaps |
|---|---|---|---|
| HPAY | 100 | PASSED | none |
| TSS | 100 | PASSED | none |
| PHRX | 55 | FAILED | High vulnerability past SLA, Q3 access review still open, a DSR that took 49 days |
| GOAT | 19 | FAILED | open critical vulnerability, 2024 pen test findings never fixed, no change records, access review and DSR overdue |
| CLP | 19 | FAILED | same pattern as GOAT |

Checks that measure time-to-fix need Jira's "Resolved" dates. A plain CSV import leaves them empty because it sets no Resolution. To restore them, run a second CSV import that maps Work item Key, Summary, Resolution and Date Resolved.

## Setup and run

| Variable | Meaning |
|---|---|
| `LEGISGENIE_API_URL` | Backend base URL (default `http://localhost:8000`). For Aetherion cloud, expose the backend with `ngrok http 8000` and use the https URL. |
| `LEGISGENIE_API_KEY` | Sent as `X-LegisGenie-API-Key` |
| `NANGO_INTEGRATION` | Nango integration key for Jira (Basic Auth) (default `jira`) |
| `NANGO_CONNECTION_ID` | Nango connection that holds the Atlassian email and API token |
| `ATLASSIAN_BASE_URL` | e.g. `https://<site>.atlassian.net` |

```bash
cd agents/legisgenie-jira
uv sync
cp .env.example .env        # then fill in the values above
uv run pytest -q             # unit tests (no network)

set -a && source .env && set +a
aetherion run                                                 # workers, in one terminal
aetherion agent legisgenie_jira '{"backend_api_url": "http://localhost:8000", "connection_id": "<id>", "integration": "jira", "project_key": "GOAT"}'
aetherion publish                                             # bump the version in pyproject.toml first
```

`aetherion publish` bundles `.env` with the agent, so the published agent uses the values in it. The form fields override the `.env` values for each run.
