# Backend image. Build context is ../backend (see docker-compose.yml).
# Expects requirements.txt in the project root; the app is started with BACKEND_START_CMD.
ARG PYTHON_VERSION=3.12
FROM python:${PYTHON_VERSION}-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# build-essential: needed by native wheels (e.g. tree-sitter grammars) when no prebuilt wheel exists
RUN apt-get update \
 && apt-get install -y --no-install-recommends build-essential git curl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# dependencies first for layer caching
COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY . .

RUN useradd --create-home --uid 10001 app && chown -R app:app /app
USER app

ENV BACKEND_START_CMD="uvicorn app.main:app --host 0.0.0.0 --port 8000"
EXPOSE 8000
CMD ["sh", "-c", "exec ${BACKEND_START_CMD}"]
