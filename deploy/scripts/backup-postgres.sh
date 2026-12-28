#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"

CKG_CONTAINER="${CKG_PG_CONTAINER:-ckg-postgres}"
CKG_DB="${POSTGRES_DB:-ckg}"
CKG_USER="${POSTGRES_OWNER_USER:-ckg_owner}"

KC_CONTAINER="${KC_PG_CONTAINER:-ckg-keycloak-db}"
KC_DB="${KEYCLOAK_DB:-keycloak}"
KC_USER="${KEYCLOAK_DB_USER:-keycloak}"

mkdir -p "${BACKUP_DIR}"

CKG_DUMP="${BACKUP_DIR}/ckg-${TIMESTAMP}.dump"
KC_DUMP="${BACKUP_DIR}/keycloak-${TIMESTAMP}.dump"

echo "Dumping ${CKG_DB} from ${CKG_CONTAINER}..."
docker exec "${CKG_CONTAINER}" pg_dump -U "${CKG_USER}" -d "${CKG_DB}" -Fc > "${CKG_DUMP}"

echo "Dumping ${KC_DB} from ${KC_CONTAINER}..."
docker exec "${KC_CONTAINER}" pg_dump -U "${KC_USER}" -d "${KC_DB}" -Fc > "${KC_DUMP}"

sha256sum "${CKG_DUMP}" "${KC_DUMP}" > "${BACKUP_DIR}/checksums-${TIMESTAMP}.sha256"

echo "Pruning backups older than ${RETENTION_DAYS} days..."
find "${BACKUP_DIR}" -type f \( -name '*.dump' -o -name '*.sha256' \) -mtime +"${RETENTION_DAYS}" -delete

echo "Backup complete: ${CKG_DUMP}, ${KC_DUMP}"
