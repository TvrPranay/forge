#!/usr/bin/env sh
# Creates .env with random local secrets. Refuses to overwrite an existing file.
set -eu
cd "$(dirname "$0")/../.."
[ -e .env ] && { echo ".env already exists; not changing it" >&2; exit 1; }
rand() { LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c "$1"; }
umask 077
sed -e "s/^DJANGO_SECRET_KEY=.*/DJANGO_SECRET_KEY=$(rand 60)/" \
    -e "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(rand 32)/" \
    -e "s/^AI_AGENT_SERVICE_TOKEN=.*/AI_AGENT_SERVICE_TOKEN=$(rand 48)/" .env.example > .env
echo "Created .env"
