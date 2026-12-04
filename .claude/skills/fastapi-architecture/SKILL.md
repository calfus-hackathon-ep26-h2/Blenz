---
name: fastapi-architecture
description: Layered architecture, file layout and coding rules for FastAPI backend services. Use when creating or changing routes, services, provider clients, schemas, settings, auth, tests, env vars or container config, or when deciding which file new code belongs in.
---

# FastAPI architecture

Applies to any FastAPI service. Examples use `app/` as the package root and Python 3.12. Use the project's own names for resources, providers and env vars.

## Layout

```
app/
  main.py              app factory: lifespan, error handlers, router registration
  __main__.py          local dev server entry point
  core/
    config.py          Settings (typed, from environment)
    security.py        caller authentication dependencies
  routes/
    deps.py            shared dependencies (build clients from app.state)
    <resource>.py      one router per resource
  services/
    <name>.py          business logic
    <provider>.py      client for one external API
  schemas/
    <resource>.py      request and response models
tests/
  conftest.py          fixtures, app factory with injected fakes
  test_<resource>.py
```

## Where code goes

| Code | File | Rule |
|---|---|---|
| Endpoint, path and query params, status codes | `app/routes/<resource>.py` | Thin: validate input, call one service, return a schema |
| Router registration | `app/main.py` | One `include_router` line per router, in one block |
| Business logic | `app/services/<name>.py` | No FastAPI imports (`Request`, `HTTPException`, `Depends`) |
| Client for an external API | `app/services/<provider>.py` | One class per provider; receives the shared HTTP client |
| Request and response models | `app/schemas/<resource>.py` | Pydantic `BaseModel`; every route sets `response_model` |
| Pure data transforms | `app/services/<name>.py` | No I/O, so they are testable without mocks |
| Settings and env vars | `app/core/config.py` | Typed fields on `Settings`; nothing else reads `os.environ` |
| Caller authentication | `app/core/security.py` | Dependencies only |
| Shared route dependencies | `app/routes/deps.py` | Build per-request clients from `request.app.state` |
| Startup and shutdown resources | `lifespan` in `app/main.py` | Shared clients are created once here |
| Domain error to HTTP mapping | exception handlers in `app/main.py` | Services raise domain errors; routes don't build error responses for upstream failures |
| Tests | `tests/test_<resource>.py` | Shared fixtures in `conftest.py` |
| Fake external APIs in tests | `httpx.MockTransport` passed into the app factory | No network in tests |
| Every setting | the service's `.env.example` | One line per variable |
| Container wiring | the compose or deployment file | Only for variables the container needs |
| Dependencies | `requirements.txt` | One file for runtime and test deps |
| Setup and usage docs | `README.md` | Never in docstrings or module headers |

## Code style

- No comments. Names carry the meaning.
- Docstrings: none, or one line for a non-obvious function. No multi-paragraph docstrings, run instructions, or Args/Returns blocks.
- No dead code, unused imports, stub functions, TODO placeholders, commented-out code, or wrappers that only forward one call.
- Type hints on every signature. Use `X | None`, not `Optional[X]`.
- `async def` for I/O in routes and services. Never block the event loop with sync HTTP or file calls.
- One job per function. If a route body has more than about 10 lines of logic, move it into a service.
- Return pydantic models from routes, not ad hoc dicts.
- Log with `logger = logging.getLogger(__name__)`. Never `print`.
- No `try/except` around code that can't fail. Catch only to translate an error into a domain error.

## Performance

- One HTTP client per process, created in `lifespan`. Never create a client per request.
- Every outbound call has an explicit timeout from `Settings`.
- Read settings once, held on `app.state`. Don't re-read them per request.
- Ask the upstream API for only what you need, using its filters, instead of listing everything and filtering in Python.
- Don't keep secrets in memory beyond the request. Cache only with a written invalidation rule.
- Stream large bodies instead of buffering them.
- Batch related upstream calls. Avoid one call per item in a loop.

## Data and tables

- Default to no new tables. First check whether an upstream system, or settings, already holds the data.
- Add a table only when data must outlive the request and can't be derived elsewhere.
- Never add tables for caches, logs or configuration that fit in settings or one JSON column.
- One table per aggregate. Don't split one record across tables unless a query needs it.
- Schema changes go through migrations (Alembic or the framework's equivalent). Never call `create_all` in application code.
- Avoid N+1 queries: load related rows in one query.

## Security

- Every caller-facing route depends on the auth dependency. An exception needs a written reason in the PR description.
- Compare secrets with `hmac.compare_digest` on bytes, so non-ASCII input can't crash the check.
- Fail closed: an unset secret refuses requests with 503. Never treat an empty secret as "no auth".
- Return only the fields the caller needs. Never return refresh tokens or internal secrets.
- Never log tokens, keys or credential payloads.
- Don't echo upstream response bodies to callers. Map them to fixed messages.
- Validate path parameters (`min_length=1`). URL-encode path segments sent upstream.

## Errors and status codes

| Status | Meaning |
|---|---|
| 401 | Missing or wrong caller credential |
| 404 | Resource not found, upstream or local |
| 502 | Upstream unreachable, rejected our credentials, or returned an error |
| 503 | Service misconfigured (a required secret is unset) |

Services raise a domain error carrying a status code and a detail message. `app/main.py` maps it to `{"detail": ...}` with one handler.

## Configuration

A new variable needs all of these in one change:

1. A typed field on `Settings`, in `app/core/config.py`. Secrets default to empty and fail closed.
2. A line in the service's `.env.example`.
3. The deployment env file and compose entry, if the container needs it.

## Testing

- Each route gets a success-path test and one test per error status it can return.
- Test names describe behaviour: `test_<thing>_<condition>`.
- Fake upstream HTTP with `httpx.MockTransport`, passed into the app factory.
- Build settings explicitly in tests (`_env_file=None`), so a local `.env` can't change results.
- Run the suite in a container with the same Python version as the image, so local and CI results match.

## Adding a route

1. Create `app/routes/<resource>.py`:
   ```python
   from fastapi import APIRouter, Depends, Security

   from app.core.security import require_caller_key
   from app.routes.deps import get_<provider>
   from app.schemas.<resource> import <Response>
   from app.services.<provider> import <Provider>Client

   router = APIRouter(prefix="/<resource>", tags=["<resource>"], dependencies=[Security(require_caller_key)])


   @router.get("/{id}", response_model=<Response>)
   async def get_<resource>(id: str, client: <Provider>Client = Depends(get_<provider>)) -> <Response>:
       ...
   ```
2. Add the schema in `app/schemas/<resource>.py`.
3. Put the logic in `app/services/<resource>.py`.
4. In `app/main.py`, import the module and add `app.include_router(<resource>.router)`.
5. Add tests in `tests/test_<resource>.py`.
6. Add any new settings (see Configuration).
7. Run the tests, start the service, and call the endpoint.

## Review checklist

- No comments. Docstrings are one line or absent.
- New route: the auth dependency is attached and `response_model` is set.
- The route file makes no upstream calls; the service does.
- No new table unless no upstream system or setting can hold the data.
- No secret, token or upstream body in logs or error messages.
- Every new setting appears in `.env.example`.
- Tests cover each new status code, and the suite passes.
- No unused imports, dead code or stubs.
