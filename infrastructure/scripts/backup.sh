#!/usr/bin/env sh
# Dumps the database and uploaded files into ./backups. Usage: backup.sh [compose-file]
set -eu
cd "$(dirname "$0")/../.."
FILE=${1:-docker-compose.yml}
STAMP=$(date +%Y%m%d-%H%M%S)
umask 077
mkdir -p backups
docker compose -f "$FILE" exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > "backups/db-$STAMP.dump"
docker compose -f "$FILE" exec -T backend tar -C /data -czf - . > "backups/uploads-$STAMP.tar.gz"
echo "Saved backups/db-$STAMP.dump and backups/uploads-$STAMP.tar.gz. Copy them off this machine."
