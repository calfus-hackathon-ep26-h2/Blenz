# Infra setup

Services: **postgres**, **redis** (for nango), **minio**, **nango**, **backend**. No gateway: every
service is published on a loopback port.

```
setup/
├── docker-compose.yml
├── .env.example / init-env.sh     config + secret generator
├── minio/     Dockerfile, init-buckets.sh
└── postgres/  init-databases.sh   (creates the nango DB)
```

The backend image is built from `../backend` (its own `Dockerfile`).

## Run

```bash
cd setup
./init-env.sh                      # creates .env with random passwords + Nango encryption key
docker compose up -d
docker compose ps
```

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
- Reset everything (deletes data): `docker compose down -v`.
- Backend (optional, run directly): `cd ../backend && uvicorn app.main:app`. It reads `NANGO_HOST`
  (default `http://localhost:3003`) and `NANGO_SECRET_KEY`.
