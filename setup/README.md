# Infra setup

Services: **postgres**, **redis** (for nango), **minio**, **nango**, **temporal** (+ UI). These start by default.
Optional, behind the `app` profile: **ui** (Vite app) and **backend** (FastAPI).
No gateway: every service is published on a loopback port.

```
setup/
├── docker-compose.yml
├── .env.example / init-env.sh     config + secret generator
├── minio/     Dockerfile, init-buckets.sh
└── postgres/  init-databases.sh   (creates the nango DB)
```

The ui and backend images are built only with `--profile app`. Without it, compose skips building them.

## Run

```bash
cd setup
./init-env.sh                                  # creates .env with random passwords + Nango encryption key
docker compose up -d                           # infra only
docker compose --profile app up -d --build     # infra + ui + backend
docker compose ps
```

For development, run the frontend (`npm run dev` in `frontend/`) and backend (`python -m app` in `backend/`)
directly and use the default infra-only command.

## Database migrations

Schema changes live in `migrations/` as numbered SQL files. Each file runs once, in order, inside a transaction, and is recorded in `schema_migrations`.

```bash
cd setup
./migrate.sh            # apply pending migrations
./migrate.sh --status   # list applied and pending
```

Run it after `docker compose up -d`, and again after pulling changes that add a file to `migrations/`.
To change the schema, add a new file (`0002_<what>.sql`). Do not edit a migration that has already been applied.

## Endpoints (host)

| URL | Service |
|---|---|
| http://localhost:3003 | Nango dashboard + API |
| http://localhost:3009 | Nango Connect UI |
| http://localhost:9100 | MinIO S3 API |
| http://localhost:9101 | MinIO console |
| 127.0.0.1:5433 | Postgres |

Ports are configurable in `.env` (`NANGO_PORT`, `NANGO_CONNECT_PORT`, `MINIO_API_PORT`,
`MINIO_CONSOLE_PORT`, `POSTGRES_PORT`). If you change them, update the matching `*_URL` variables too.

## Notes

- **Postgres** hosts two databases: `POSTGRES_DB` (app) and `NANGO_DB_NAME` (created by
  `init-databases.sh` on first start only; on an existing volume create it manually).
- **Nango**: open http://localhost:3003, copy the environment's secret key into `NANGO_SECRET_KEY`.
  OAuth callback URL for providers: `<NANGO_SERVER_URL>/oauth/callback`
  (`http://localhost:3003/oauth/callback` by default).
  Never change `NANGO_ENCRYPTION_KEY` after first start. Pin `NANGO_VERSION` to a real tag for stable deploys.
- **MinIO**: `minio/minio` is no longer pullable from Docker Hub, so the image is built from Chainguard's
  `minio` + `minio-client` (override with `MINIO_IMAGE` / `MC_IMAGE`). Buckets in `MINIO_BUCKETS` are
  created by the `minio-init` one-shot.
- **Temporal**: workflow engine for the agents. gRPC on `localhost:7233` (`TEMPORAL_PORT`), UI at
  http://localhost:8233 (`TEMPORAL_UI_PORT`). Its databases `temporal` and `temporal_visibility` sit in
  the same Postgres. The `default` namespace is created on first start.
- **UI** (`--profile app`): http://localhost:5173 (`UI_PORT`). Built from `../frontend`. `VITE_DEMO_USERS` in `.env`
  sets the demo login and is baked into the build, so rebuild with `docker compose --profile app up -d --build ui` after changes.
- **Backend** (`--profile app`): http://localhost:8000/docs (`BACKEND_PORT`). Built from `../backend`.
- Reset everything (deletes data): `docker compose down -v`.
- Backend (run directly, recommended during development): `cd ../backend && python -m app`. It reads `NANGO_HOST`
  (default `http://localhost:3003`) and `NANGO_SECRET_KEY`.
