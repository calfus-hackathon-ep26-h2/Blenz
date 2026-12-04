# LegisGenie (Blenz)

A compliance platform. It connects to the tools a company already uses (Jira, Confluence, AWS, GitHub), scans them, and reports findings and evidence. Current scope: the **IT** domain.

## Repository layout

```
frontend/   React web app (dashboard, projects, reports, evidences, settings)
backend/    FastAPI service that returns credentials for Nango connections
agents/     LegisGenie agents (placeholder)
setup/      Docker compose stack: postgres, redis, minio, nango, backend
```

## How it fits together

```
Browser ──► frontend (:5173)          (mock data today)
                │
                ▼
            backend (:8000) ◄── agents
                │
                ▼
            Nango (:3003) ──► Jira · Confluence · AWS · GitHub
                │
        Postgres · Redis · MinIO
```

## Quick start

### Frontend (UI only, no Docker needed)

```bash
cd frontend
npm install
cp .env.example .env
```

Edit `frontend/.env` and set your login user, then start the app:

```bash
npm run dev
```

Open http://localhost:5173 and log in with the user from `.env`.
Full guide and troubleshooting: [frontend/README.md](frontend/README.md).

### Infrastructure and backend (Docker)

```bash
cd setup
./init-env.sh                     # generates setup/.env with random secrets
docker compose up -d --build
```

Then open the Nango dashboard, copy the environment's secret key into `NANGO_SECRET_KEY` in `setup/.env`, and restart the backend.

| URL | What |
|---|---|
| http://localhost:3003 | Nango dashboard and API |
| http://localhost:3009 | Nango Connect UI |
| http://localhost:8000/docs | Backend API docs |
| http://localhost:9101 | MinIO console |

More: [setup/README.md](setup/README.md) · [backend/README.md](backend/README.md)

## Status

| Area | State |
|---|---|
| Infra (compose stack) | Working |
| Backend: Nango credential endpoint | Working, tested |
| Frontend | UI built on mock data, not yet wired to the backend |
| Agents | Not started |

## Working in this repo

- Secrets live only in `setup/.env` and `backend/.env`. Both are git-ignored. Commit the `.env.example` files, never the `.env` files.
- Work on a feature branch in Blenz-Private. Changes reach the public **Blenz** repo through one PR at a time from a feature branch.
