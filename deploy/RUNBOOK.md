# B2B Sales CKG — Operations Runbook

## 1. Secret Rotation

All production secrets live in `deploy/.env` (never commit). Rotate quarterly or immediately on suspected exposure.

### `AUDIT_HMAC_SECRET`
1. Generate 32+ random bytes (`openssl rand -base64 48`).
2. Record rotation timestamp + key version in change ticket; keep previous secret offline to verify historical `security_audit_logs` HMAC chains.
3. Update `AUDIT_HMAC_SECRET` in `deploy/.env`.
4. Recreate `api` and `worker`:
   ```bash
   docker compose -f deploy/docker-compose.yml --env-file deploy/.env up -d --force-recreate api worker
   ```
5. Verify `https://<host>/ready` returns `200` and `/api/stewardship/audit` appends new entries.

### PostgreSQL (`POSTGRES_OWNER_PASSWORD`, `CKG_APP_PASSWORD`, `KEYCLOAK_DB_PASSWORD`)
1. Run `ALTER ROLE <user> WITH PASSWORD '<new-secret>';` inside the target Postgres container.
2. Update matching values in `deploy/.env`.
3. Recreate dependent services (`api`, `worker`, or `keycloak`).
4. Confirm `ckg_app` remains `NOBYPASSRLS` (`SELECT rolname, rolbypassrls FROM pg_roles WHERE rolname = 'ckg_app';`).

### Keycloak Admin (`KEYCLOAK_ADMIN_PASSWORD`)
1. Rotate via Keycloak Admin Console or `kcadm.sh set-password`.
2. Update `deploy/.env` and restrict `/admin` from external Caddy routes (already omitted from `deploy/Caddyfile`).

## 2. TLS Configuration (`tls internal` -> ACME / Customer PKI)

- **Public DNS / India VPC (ACME):**
  - Set `CADDY_SITE_ADDRESS=ckg.example.com`
  - Set `CADDY_TLS_DIRECTIVE="tls ops@example.com"`
  - Ensure inbound TCP `80`/`443` reach `ckg-caddy`.
- **Air-Gapped On-Prem (Customer PKI):**
  - Mount cert + key read-only into `ckg-caddy` (e.g. `/etc/caddy/certs/tls.crt`, `/etc/caddy/certs/tls.key`).
  - Set `CADDY_TLS_DIRECTIVE="tls /etc/caddy/certs/tls.crt /etc/caddy/certs/tls.key"`.
- Reload Caddy: `docker exec ckg-caddy caddy reload --config /etc/caddy/Caddyfile`.

## 3. Monitoring & Isolation Checks

- `/ready` is exposed via Caddy and must return `200` (`postgres` + `tei` ok).
- `/metrics` MUST remain internal-only (omitted from `deploy/Caddyfile`):
  - Internal scrape: `docker exec ckg-api python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8000/metrics').status)"` -> `200`.
  - External probe: `https://<host>/metrics` -> must NOT return Prometheus exposition text (404 / SPA shell).
- Attach `deploy/monitoring/prometheus.yml` and `deploy/monitoring/alerts.yml` to an internal Prometheus container on network `ckg_internal`.

## 4. Backup & Restore Drill

### Backup
```bash
BACKUP_DIR=/var/backups/ckg RETENTION_DAYS=14 bash deploy/scripts/backup-postgres.sh
```
Produces timestamped custom-format dumps (`ckg-*.dump`, `keycloak-*.dump`) and `checksums-*.sha256`.

### Restore Verification (Disposable DB)
```bash
sha256sum -c backups/checksums-<TS>.sha256
docker exec ckg-postgres createdb -U ckg_owner ckg_restore_test
docker exec -i ckg-postgres pg_restore -U ckg_owner -d ckg_restore_test --no-owner < backups/ckg-<TS>.dump
docker exec ckg-postgres psql -U ckg_owner -d ckg_restore_test -c "\dt" -c "SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname='public' AND rowsecurity ORDER BY 1;"
docker exec ckg-postgres dropdb -U ckg_owner ckg_restore_test
```

## 5. Audit Partition Cold Archive

- Worker task `ckg.maintain_audit_partitions` runs monthly (`0 2 1 * *`).
- Creates current + next month partitions via `ensure_security_audit_partition(DATE)`.
- Partitions older than 365 days are exported to `${AUDIT_ARCHIVE_DIR}/security_audit_logs_YYYY_MM.ndjson.gz` (atomic write) before `DROP TABLE IF EXISTS`.
- Mount `AUDIT_ARCHIVE_DIR` on immutable / WORM-backed storage (read-only backup snapshot policy).

## 6. 72-Hour DPDP Breach Response Checklist

1. **T+0h–4h (Contain & Preserve):** Freeze affected credentials/tokens; revoke Keycloak sessions; preserve `security_audit_logs` and `${AUDIT_ARCHIVE_DIR}` read-only. Never mutate or truncate audit partitions.
2. **T+4h–12h (Scope & Assess):** Query `security_audit_logs` by `tenant_id` / `actor_pseudonym` and verify hash-chain integrity; determine affected data principals, PII fields, and whether `minor_student_records` are touched.
3. **T+12h–24h (Legal & DPO Review):** Brief Data Protection Officer (DPO) and legal counsel; draft Data Protection Board of India (DPBI) and affected-principal notice in applicable Eighth Schedule languages (`/compliance`).
4. **T+24h–72h (Notify & Remediate):** Submit formal breach notification within 72 hours per DPDP Act 2023 / Rules 2025; rotate exposed secrets; execute root-cause patch; verify remediation with regression tests.
5. **Post-Incident:** Log CAPA items, update alert rules, and archive signed incident timeline.

## 7. Rollback Procedure

1. Roll back application containers to previous immutable image tag:
   ```bash
   docker compose -f deploy/docker-compose.yml --env-file deploy/.env up -d --no-build api worker web
   ```
2. If a schema migration caused failure, restore the pre-deploy `pg_dump` backup (migrations follow Expand-and-Contract; avoid destructive `downgrade` against live data).
3. Verify `https://<host>/ready` returns `200`, smoke-test OIDC login, and verify logout purges IndexedDB.

## 8. Live Stack Boot Checklist (Requires Docker)

1. Copy `deploy/.env.example` -> `deploy/.env` with strong generated secrets (if enabling signed webhooks via `POST /api/onboarding/webhooks/{channel}`, also pass `CKG_WEBHOOK_SECRET` through `api.environment` in `deploy/docker-compose.yml`).
2. `bash -n deploy/scripts/*.sh deploy/postgres/01-init-roles.sh`
3. `bash deploy/scripts/prefetch-tei-model.sh`
4. `docker compose --env-file deploy/.env -f deploy/docker-compose.yml up --build -d`
5. Confirm `migrate` exits `0` at Alembic head `0009_commerce_er_prospects_dpdp` before `api` and `worker` report healthy.
6. Provision at least one login user in Keycloak realm `thinkgraph` (password `>= 12` chars; assign realm role `viewer`/`rep`/`manager`/`steward`/`admin` and attributes `tenant_id` + `territories`). The imported realm starts with zero users.
7. Optionally load the Indian B2B showcase dataset:
   ```bash
   docker exec -i ckg-api /app/.venv/bin/python - < scripts/seed-showcase.py
   ```
8. Run `apps/api/tests/integration` with `TEST_POSTGRES_URL` pointing to `ckg_app` (`NOBYPASSRLS`).
9. Verify OIDC login/logout (Dexie purge), `/admin` blocked (`404`), `/ready` `200`, `/metrics` internal-only, and backup/restore drill.
