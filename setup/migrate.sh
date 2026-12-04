#!/usr/bin/env bash
# Applies setup/migrations/*.sql in order, once each, to the compose Postgres.
#   ./migrate.sh           apply pending migrations
#   ./migrate.sh --status  list applied and pending migrations
set -euo pipefail
cd "$(dirname "$0")"

read_env() {
  grep -E "^$1=" .env | head -1 | cut -d= -f2- | tr -d '\r'
}
POSTGRES_USER="$(read_env POSTGRES_USER)"
POSTGRES_DB="$(read_env POSTGRES_DB)"

psql_cmd() {
  docker compose exec -T -e PGOPTIONS='-c client_min_messages=warning' postgres psql -v ON_ERROR_STOP=1 -X -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"
}

psql_cmd -c "CREATE TABLE IF NOT EXISTS schema_migrations (
  filename   TEXT PRIMARY KEY,
  applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);" >/dev/null

applied() {
  psql_cmd -tA -c "SELECT filename FROM schema_migrations ORDER BY filename;"
}

APPLIED="$(applied)"

if [[ "${1:-}" == "--status" ]]; then
  for f in migrations/*.sql; do
    name="$(basename "$f")"
    if grep -qxF "$name" <<<"$APPLIED"; then echo "applied   $name"; else echo "pending   $name"; fi
  done
  exit 0
fi

count=0
for f in migrations/*.sql; do
  name="$(basename "$f")"
  if grep -qxF "$name" <<<"$APPLIED"; then continue; fi
  echo "applying  $name"
  {
    echo "BEGIN;"
    cat "$f"
    echo "INSERT INTO schema_migrations (filename) VALUES ('$name');"
    echo "COMMIT;"
  } | psql_cmd >/dev/null
  count=$((count + 1))
done

echo "done: $count migration(s) applied"
