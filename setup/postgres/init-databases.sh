#!/bin/bash
# Runs once, on first initialisation of the data volume. POSTGRES_DB is created by the image;
# this adds the separate databases used by Nango and Temporal.
set -euo pipefail
for db in "${NANGO_DB_NAME}" "${TEMPORAL_DB_NAME}" "${TEMPORAL_DB_NAME}_visibility"; do
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<SQL
SELECT 'CREATE DATABASE "${db}"'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${db}')\gexec
SQL
done
