# LegisGenie backend

Gives LegisGenie agents a credential for a Nango connection. Nango's secret key stays on this server.

## API

`GET /connections/{integration}/{connection_id}/token`

| Part | Meaning |
|---|---|
| Header `X-LegisGenie-API-Key` | the shared key (`LEGISGENIE_API_KEY`). Required. |
| `integration` | Nango integration key: `github`, `jira`, `confluence`, `aws`, ... |
| `connection_id` | one connection; an integration can have many |
| `force_refresh` (query, optional) | ask Nango to refresh an OAuth token now |

Response: `token` for OAuth and API-key connections, or `credentials` for other types.
Swagger UI: http://localhost:8000/docs (when running in compose).

Status codes: 401 wrong or missing key, 503 key or Nango secret not configured, 404 unknown connection, 502 Nango unreachable or rejected the secret.

## Layout

```
backend/
├── app/
│   ├── main.py              app factory: lifespan, error handlers, ROUTERS list
│   ├── __main__.py          local dev server: python -m app
│   ├── core/
│   │   ├── config.py        Settings from environment variables
│   │   └── security.py      X-LegisGenie-API-Key check (dependency)
│   ├── routes/              one module per resource
│   │   ├── deps.py          shared dependencies (Nango client per request)
│   │   └── connections.py   GET /connections/{integration}/{connection_id}/token
│   ├── schemas/             response models
│   │   └── credentials.py
│   └── services/            business logic and external clients (no FastAPI here)
│       ├── nango.py         the only code that calls Nango
│       └── credentials.py   normalises Nango credentials (pure)
├── tests/                   pytest, Nango mocked with httpx.MockTransport
└── requirements.txt         runtime and test deps

```

The Dockerfile and `Dockerfile.dockerignore` live in this folder and are the build context for the compose `backend` service.

## Run

Locally:

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env            # fill NANGO_SECRET_KEY and LEGISGENIE_API_KEY
python -m app                   # http://127.0.0.1:8000/docs
```

In compose (from `setup/`): `docker compose up -d --build backend`.

## Test

```bash
cd backend && pip install -r requirements.txt && pytest
```

## Adding a route

1. Create `app/routes/<name>.py`:
   ```python
   from fastapi import APIRouter, Security
   from app.core.security import require_legisgenie_key

   router = APIRouter(prefix="/<name>", tags=["<name>"], dependencies=[Security(require_legisgenie_key)])

   @router.get("/example")
   async def example() -> dict:
       return {"ok": True}
   ```
2. In `app/main.py`, import the module and add `app.include_router(<name>.router)` under ROUTERS.
3. Put business logic in `app/services/`, and call external APIs through a client there (as `services/nango.py` does), not from the route.
4. Add tests in `tests/` (see `tests/conftest.py` for `make_client`).

Leave `require_legisgenie_key` on every router unless the endpoint is meant to be public.
