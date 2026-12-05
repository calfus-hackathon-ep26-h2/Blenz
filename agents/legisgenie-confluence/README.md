# legisgenie-confluence: Confluence compliance agent

An Aetherion agent for the **Connect → Assess** steps of LegisGenie. You give it a Confluence space key. It reads every page in the space and checks that the policy documents a SOC 2 auditor expects exist, are final and are kept up to date. It returns a score, a status and the gaps, each with a remediation step. Its companion agent, `legisgenie-jira`, checks operational evidence in Jira.

```
Aetherion agent ──► LegisGenie backend (/connections/{integration}/{connection_id}/token) ──► Nango
      │                       returns the Atlassian email + API token
      └──► Confluence REST v2 (https://<site>.atlassian.net/wiki/api/v2/...)
```

The agent never holds credentials. The fetch tool asks the backend for them, uses them, and returns only page titles, labels and review dates.

## Input and output

The agent takes the same four inputs as every LegisGenie agent:

| Input | Required | Example |
|---|---|---|
| `backend_api_url` | yes | `https://<name>.ngrok-free.dev` (or `http://localhost:8000` locally) |
| `connection_id` | yes | Nango connection ID that holds the Atlassian email and API token |
| `integration` | yes | `confluence-basic` |
| `extras` | no* | `{"space_key": "GOAT", "as_of": "2026-12-04"}` |

`extras` takes JSON or `key=value` lines. It accepts these keys:
- `space_key` (\* required: TSS, GOAT, HPAY, PHRX, CLP, …)
- `as_of` (YYYY-MM-DD, defaults to today)
- `atlassian_url` (defaults to `ATLASSIAN_BASE_URL`)

The output has `score` (0–100), `status`, `summary` (including `missing_documents`), `findings` and `passed_checks`. `status` is `PASSED`, `PASSED_WITH_OBSERVATIONS` or `FAILED`.

## Checks

Each required document is matched by its Confluence label. To pass, it must exist, must not be a draft, and must carry a `Last reviewed: YYYY-MM-DD` line from the last 365 days. The score is weighted by severity: critical 3, high 2, medium 1. A space fails if it scores under 80 or the incident response plan fails.

| Document | Labels | Control | Severity |
|---|---|---|---|
| Incident response plan | `incident-response`, `incident` | CC7.3 | critical |
| SDLC & change management policy | `sdlc`, `change-management` | CC8.1 | high |
| Business continuity & DR plan | `bcp`, `dr` | A1.2 | high |
| Risk register | `risk-assessment`, `risk` | CC3.1 | high |
| Vendor & sub-processor register | `vendors` | CC9.2 | high |
| Penetration test report | `pentest` | CC4.1 | high |
| System architecture & data flow | `architecture` | CC2.1 | medium |
| Secure coding standard | `secure-coding` | CC8.1 | medium |
| Threat model | `threat-model` | CC3.2 | medium |
| Data classification & dictionary | `data-classification` | C1.1 | medium |
| Data retention schedule | `retention` | C1.2 | medium |
| Test data policy | `test-data` | CC8.1 | medium |
| DPIA | `dpia` | P3.1 | medium |
| Privacy notice & processing record | `privacy-notice`, `ropa` | P1.1 | medium |
| Access review procedure | `access-review` | CC6.2 | medium |

Results against the hackathon demo data, as of 2026-12-04:

| Space | Score | Status | Gaps |
|---|---|---|---|
| HPAY | 100 | PASSED | none |
| TSS | 100 | PASSED | none |
| PHRX | 90.9 | PASSED_WITH_OBSERVATIONS | threat model last reviewed 2025-03-10, no DPIA |
| GOAT | 0 | FAILED | incident process is a 2023 draft, 6 documents stale, 8 missing |
| CLP | 0 | FAILED | same pattern as GOAT |

## Setup and run

| Variable | Meaning |
|---|---|
| `LEGISGENIE_API_URL` | Backend base URL (default `http://localhost:8000`). For Aetherion cloud, expose the backend with `ngrok http 8000` and use the https URL. |
| `LEGISGENIE_API_KEY` | Sent as `X-LegisGenie-API-Key` |
| `NANGO_INTEGRATION` | Nango integration key for Confluence (Basic Auth) (default `confluence-basic`) |
| `NANGO_CONNECTION_ID` | Nango connection that holds the Atlassian email and API token |
| `ATLASSIAN_BASE_URL` | e.g. `https://<site>.atlassian.net` |

```bash
cd agents/legisgenie-confluence
uv sync
cp .env.example .env        # then fill in the values above
uv run pytest -q             # unit tests (no network)

set -a && source .env && set +a
aetherion run                                                   # workers, in one terminal
aetherion agent legisgenie_confluence '{"backend_api_url": "http://localhost:8000", "connection_id": "<id>", "integration": "confluence-basic", "space_key": "GOAT"}'
aetherion publish                                               # bump the version in pyproject.toml first
```

`aetherion publish` bundles `.env` with the agent, so the published agent uses the values in it. The form fields override the `.env` values for each run.
