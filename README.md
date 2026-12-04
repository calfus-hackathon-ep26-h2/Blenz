# Hackathon

LegisGenie backend and the infrastructure it runs on.

```
backend/   FastAPI service that returns credentials for Nango connections
setup/     docker compose stack: postgres, redis, minio, nango, backend
ui/        frontend (placeholder)
.claude/   shared Claude Code skills for this project
```

## Quick start

```bash
cd setup
./init-env.sh                      # generates setup/.env with random secrets
docker compose up -d --build
```

- Nango dashboard: http://localhost:3003
- Backend API docs: http://localhost:8000/docs

Details: [setup/README.md](setup/README.md), [backend/README.md](backend/README.md).

## Development

```bash
cd backend
pip install -r requirements.txt
pytest
```

Secrets live only in `setup/.env` and `backend/.env`. Both are git-ignored. Commit the `.env.example` files, never the `.env` files.
