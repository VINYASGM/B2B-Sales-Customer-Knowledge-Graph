#!/usr/bin/env bash
set -euo pipefail

MIGRATION_URL="${MIGRATION_DATABASE_URL:-${DATABASE_URL:-}}"
if [[ -z "$MIGRATION_URL" ]]; then
  echo "ERROR: MIGRATION_DATABASE_URL or DATABASE_URL is required." >&2
  exit 1
fi

export MIGRATION_DATABASE_URL="$MIGRATION_URL"

echo "Running Alembic migrations..."
uv run alembic upgrade head

echo "Checking Procrastinate schema state..."
SCHEMA_EXISTS="$(
  uv run python - <<'PY'
import os
import psycopg

url = os.environ["MIGRATION_DATABASE_URL"]
if url.startswith("postgresql+psycopg://"):
    url = "postgresql://" + url[len("postgresql+psycopg://"):]

with psycopg.connect(url) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('procrastinate.procrastinate_jobs') IS NOT NULL")
        exists = bool(cur.fetchone()[0])
print("yes" if exists else "no")
PY
)"

if [[ "$SCHEMA_EXISTS" != "yes" ]]; then
  echo "Applying Procrastinate schema..."
  DATABASE_URL="$MIGRATION_URL" uv run procrastinate --app=app.workers.runner.create_worker_app schema --apply
else
  echo "Procrastinate schema already present."
fi

echo "Migrations completed successfully."
