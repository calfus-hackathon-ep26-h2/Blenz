#!/bin/bash
set -euo pipefail
export MC_CONFIG_DIR=/tmp/.mc

until mc alias set local http://minio:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null 2>&1; do
  echo "waiting for minio..."; sleep 2
done

IFS=',' read -ra buckets <<< "$MINIO_BUCKETS"
for b in "${buckets[@]}"; do
  b="${b// /}"; [ -z "$b" ] && continue
  mc mb --ignore-existing "local/$b"
  echo "bucket ready: $b"
done
