#!/bin/bash
# Runs once, on first initialisation of the data volume. POSTGRES_DB is created by the image;
# this adds the separate database used by Nango.
set -euo pipefail
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<SQL
SELECT 'CREATE DATABASE "${NANGO_DB_NAME}"'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${NANGO_DB_NAME}')\gexec
SQL
