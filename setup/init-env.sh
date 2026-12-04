#!/usr/bin/env bash
# Creates .env from .env.example with freshly generated secrets. Never overwrites an existing .env.
set -euo pipefail
cd "$(dirname "$0")"
[ -e .env ] && { echo ".env already exists - leaving it untouched"; exit 0; }
cp .env.example .env
rand() { openssl rand -base64 "$1" | tr -d '/+=\n' | cut -c1-"$2"; }
setvar() { # key value
  python3 - "$1" "$2" <<'PY'
import re, sys
k, v = sys.argv[1], sys.argv[2]
s = open(".env").read()
s = re.sub(rf"^{k}=.*$", lambda _: f"{k}={v}", s, flags=re.M)
open(".env", "w").write(s)
PY
}
setvar POSTGRES_PASSWORD "$(rand 24 24)"
setvar MINIO_ROOT_PASSWORD "$(rand 24 24)"
setvar NANGO_DASHBOARD_PASSWORD "$(rand 18 18)"
setvar NANGO_ENCRYPTION_KEY "$(openssl rand -base64 32)"
echo "Wrote .env (secrets generated). Review it, then: docker compose up -d --build"
