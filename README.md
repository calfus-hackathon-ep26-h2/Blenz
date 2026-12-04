# LegisGenie

LegisGenie is a compliance automation platform. It connects to the tools your organization already uses (Jira, Confluence, AWS, GitHub), checks them against compliance requirements, and shows the findings, reports and evidence in one web console.

Compliance work is usually manual: teams collect screenshots, export settings and chase owners across many systems before every audit. LegisGenie automates that. Connect your tools once, run a scan, and see where you stand.

## What it does

- **Connect your tools:** securely link Jira, Confluence, AWS and GitHub. Credentials are stored and refreshed for you.
- **Scan for compliance:** agents review each connected system and flag gaps against your requirements.
- **Track findings:** see what failed, where, and how serious it is, grouped by project.
- **Keep evidence:** store the proof collected during each scan so it is ready for auditors.
- **Generate reports:** produce compliance reports you can share with managers and auditors.
- **Control access:** admins, compliance managers and auditors each see and do only what their role allows.

LegisGenie currently covers the IT compliance domain.

## Project structure

```
backend/    API service
frontend/   Web console
agents/     Compliance agents
setup/      Docker setup for supporting services
```

## Getting started

### 1. Start the services

```bash
cd setup
./init-env.sh
docker compose up -d --build
```

### 2. Start the backend

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
python -m app
```

API docs: http://127.0.0.1:8000/docs

### 3. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## More details

- [setup/README.md](setup/README.md)
- [backend/README.md](backend/README.md)
- [frontend/README.md](frontend/README.md)

Secrets live only in `setup/.env` and `backend/.env`, which are git-ignored. Never commit them.
