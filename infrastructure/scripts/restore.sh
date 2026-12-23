#!/usr/bin/env sh
# Replaces the current database and uploads. Usage: restore.sh db.dump uploads.tar.gz [compose-file]
set -eu
DB=$(realpath "$1"); FILES=$(realpath "$2")
cd "$(dirname "$0")/../.."
FILE=${3:-docker-compose.yml}
printf 'This overwrites current data. Type RESTORE to continue: '; read -r answer
[ "$answer" = RESTORE ] || exit 1
docker compose -f "$FILE" stop worker
docker compose -f "$FILE" exec -T postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' < "$DB"
docker compose -f "$FILE" exec -T backend tar -C /data -xzf - < "$FILES"
docker compose -f "$FILE" start worker
echo "Restored."
