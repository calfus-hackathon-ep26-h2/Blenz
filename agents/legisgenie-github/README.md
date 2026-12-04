# legisgenie-github – SOC 2 Git Compliance Agent

Scans GitHub repositories against the Development department's SOC 2 Type 2 controls
(from `SOC2_Dept_Development.xlsx`) and reports, for every control, whether Git evidence
passes, fails or still needs manual evidence.

## What it checks

`src/tools/controls.json` holds all 69 controls from the Controls sheet. 39 are mapped to
automated tools; the other 30 (policies, HR, training, risk, privacy notices…) are
reported as **manual** with the evidence the auditor expects.

| Tool | Controls | What it looks at |
|---|---|---|
| `review_org_access` | AC-07, SDL-08 | Org owners, members, outside collaborators (access review export) |
| `check_org_mfa` | AC-03 | Org requires 2FA; members without 2FA |
| `check_repo_visibility` | SDL-08 | Unexpected public repositories |
| `check_branch_protection` | CM-03, CM-04, AC-12, GOV-10 | Protection/rulesets: approvals, stale reviews, admin enforcement, status checks, force-push |
| `check_pr_approvals` | CM-03, GOV-10 | Merged PRs without an independent approval |
| `check_change_ticket_linkage` | CM-02 | Merged PRs referencing a ticket (ABC-123 or #123) |
| `check_requirements_linkage` | SDL-09 | Feature PRs linked to requirements; specs/RFCs in repo |
| `check_ci_pipeline` | CM-05 | CI exists, runs tests, required status checks, recent runs |
| `check_staging_qa` | CM-06 | Staging/QA environments, e2e tests |
| `check_deployment_controls` | CM-07 | Production environment reviewers and branch policy |
| `check_emergency_changes` | CM-08 | Hotfix PRs with approval |
| `check_release_notes` | CM-13 | Releases with notes / CHANGELOG |
| `check_rollback_capability` | CM-10 | DB migrations with downgrade scripts |
| `check_environment_segregation` | CM-12 | Env-specific config; committed `.env` files |
| `check_sdlc_docs` | SDL-01 | CONTRIBUTING, PR template with security checklist |
| `check_design_review_templates` | SDL-07 | RFC/design templates with security section, threat models |
| `check_sast` | SDL-03, GOV-10 | CodeQL/Semgrep/Sonar in CI; open code-scanning alerts |
| `check_dependency_scanning` | SDL-04, VM-03 | Dependabot/Snyk/Renovate, open alerts, SLA breaches, SBOM |
| `check_dast` | SDL-05 | ZAP/Burp/Nuclei in pipelines |
| `check_secret_scanning` | SDL-06, DP-04 | Secret scanning + push protection, open alerts, hard-coded secrets (masked) |
| `check_container_images` | VM-04 | Pinned base images, non-root user, image scanning |
| `check_bug_management` | SDL-10 | Open bugs and aging |
| `check_documentation` | PI-01, GOV-12, BC-01 | README, OpenAPI, architecture, data dictionary, runbooks |
| `check_input_validation` | PI-02 | Validation libraries; SQL built with string formatting |
| `check_error_monitoring` | PI-03, OPS-04 | Sentry/Datadog/OpenTelemetry SDKs |
| `check_audit_logging` | OPS-02 | Audit logging of login/admin/export actions |
| `check_session_timeout` | AC-10 | Session / token expiry settings |
| `check_password_hashing` | AC-04 | bcrypt/argon2; flags MD5/SHA1 |
| `check_encryption_in_transit` | DP-03 | HTTPS enforcement; flags `verify=False`, plain HTTP |
| `check_data_integrity` | PI-05 | DB constraints, transactions, change audit trail |
| `scan_production_data` | DP-08 | DB dumps, real-looking PII in data files, masking tools |
| `check_ai_usage` | AI-01 | If LLM SDKs are used: guardrails, evaluation, usage logging |

Support tools: `load_controls` (bundled list or uploaded Excel), `list_repositories`,
`build_compliance_report` (per-control status, Markdown and Excel report).

Statuses: `pass`, `fail`, `partial`, `manual` (collect evidence by hand / token lacks rights),
`not_applicable`, `error`.

## GitHub credentials (Nango)

Tools get the GitHub token from Nango through the LegisGenie backend:

```
GET {LEGISGENIE_API_URL}/connections/{integration}/{connection_id}/token?force_refresh=false
X-LegisGenie-API-Key: {LEGISGENIE_API_KEY}
```

- The connection ID comes from the agent form (`connection_id`) or `NANGO_CONNECTION_ID` in `.env`;
  the integration defaults to `github-pat`.
- Tokens are fetched inside the tools (never passed through the agent), cached for 5 minutes,
  and never written to results. If GitHub rejects a token (401), the tool asks for
  `force_refresh=true` once and retries.
- `GITHUB_TOKEN` is only a fallback for local testing when no connection ID is set.

## Local Temporal

The agent runs on your machine and connects to the Temporal server in `setup/docker-compose.yml`
(`docker compose up -d temporal temporal-ui`, UI at http://localhost:8233).

The CLI keeps a hosted target in `~/.config/aetherion/config.json`, and that overrides `.env`.
Set the target on the command line for local runs:

```bash
AETHERION_TARGET_HOST=http://localhost:7233 AETHERION_NAMESPACE=default aetherion run
```

Use the `http://` form. The bare `localhost:7233` fails with a TLS error, because the SDK
connects with TLS unless it's given a URL scheme.

## Setup

```bash
uv sync
cp .env.template .env      # then set LEGISGENIE_API_KEY and NANGO_CONNECTION_ID
aetherion run
aetherion test             # opens the trigger form
```

The trigger form has four fields:

| Field | Required | Meaning |
|---|---|---|
| **Backend API URL** (`backend_api_url`) | yes | LegisGenie backend that returns the GitHub token, e.g. `http://localhost:8000` |
| **Connection ID** (`connection_id`) | yes | Nango connection ID for GitHub |
| **Integration** (`integration`) | yes | Nango integration key, e.g. `github-pat` |
| **Extras** (`extras`) | no | Everything else, as JSON (or `key=value` lines) |

Extras keys: `owner` (default: the token's GitHub account), `repos` (default: all), `lookback_days`
(90), `control_ids`, `include_archived`, `include_forks`, `min_approvals`, `max_prs`,
`ticket_pattern`, `bug_label`, `allowed_public_repos`, `max_admins`.

Example Extras:

```json
{"owner": "Hari2352428", "repos": "pharmalink-api, medipay-api", "lookback_days": 90}
```

Headless:

```bash
aetherion agent legisgenie_github '{"backend_api_url": "http://localhost:8000", "connection_id": "<nango-connection-id>", "integration": "github-pat", "extras": "{\"repos\": \"pharmalink-api\"}"}'
```

Top-level keys (e.g. `{"backend_api_url": "...", "owner": "...", "repos": "..."}`) also work;
values in `extras` win.

## Tests

```bash
uv run pytest      # uses a fake GitHub API and a stub SDK; no network needed
```

## Limits

- Pattern-based code checks are heuristics: treat findings as leads to review, not final audit conclusions.
- Some evidence needs admin/owner permissions (branch protection, 2FA setting, security alerts);
  without them the tool returns `manual` and says what to collect.
- Large organisations produce large results; scan in batches with `repos` if Temporal payload limits are hit.

---

# legisgenie-github


### Creating a New Project

Use the `aetherion` CLI to scaffold a new project.

```bash

aetherion init legisgenie-github
cd legisgenie-github

uv sync

source .venv/bin/activate
```

## Configuration

```bash
aetherion config init
```

## Write Tools and Agents

Example `agent/metadata.json`:

```json
{
  "name": "legisgenie-github",
  "version": "1.0.0",
  "description": "Agent workflows for My Package.",
  "config": {
    "triggers": [
      {
        "name": "files",
        "type": "file",
        "required": true,
        "description": "Files to be uploaded for processing.",
        "friendly_name": "Upload Files"
      }
    ]
  }
}
```

Supported trigger fields:

- text / str  
- dropdown  
- file / form  
- boolean  
- number  
- textarea  
- default  


### Tool Execution Options

```python
from datetime import timedelta
from aetherion_sdk import toolExecutor

result = await toolExecutor.execute(
    "analyze_text",
    "Some text",
    start_to_close_timeout=timedelta(seconds=5),
)
```

## Running Workers

Start both workers and cache the task-queue maps:

```bash
aetherion run
```

## Local Test Form

Open a browser form generated from `agent/metadata.json`, run the agent, and see
the result in the page (Stop button shuts it down):

```bash
aetherion test
```

## Triggering Headlessly

```bash
aetherion agent legisgenie-github '{"input": "World"}'
```

## Publish

```bash
aetherion publish
```

