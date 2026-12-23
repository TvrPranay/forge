# Production deployment
`docker-compose.prod.yml` is provided and its configuration validates. **It has not been built or run.**
Rehearse it on a test server first.

1. A Linux server with Docker, 4 GB RAM or more, ports 80 and 443 open, and a domain pointing to it.
2. `cp .env.example .env`; set unique secrets (Django secret 50+ characters), `SITE_DOMAIN`, SMTP,
   Razorpay live keys and the AI provider. `chmod 600 .env`.
3. Put `fullchain.pem` and `privkey.pem` in `infrastructure/nginx/certs/` (for example from Let's Encrypt;
   renewal is your responsibility and is not automated here).
4. `docker compose -f docker-compose.prod.yml up -d --build`
5. `docker compose -f docker-compose.prod.yml exec backend python manage.py bootstrap_superadmin EMAIL --name "Name"`
6. In Razorpay add the webhook `https://DOMAIN/api/v1/payments/webhook` (events `payment.captured`,
   `payment.failed`, `refund.processed`) with the same secret as `RAZORPAY_WEBHOOK_SECRET`.
7. Check `https://DOMAIN/api/v1/health/ready`, then run one real payment, refund, email and check-in.

## Backups and recovery
- `sh infrastructure/scripts/backup.sh docker-compose.prod.yml` — database and uploads. Schedule it daily and
  copy the files to another machine. Keep `.env` somewhere safe: without `DJANGO_SECRET_KEY` the stored
  authenticator secrets cannot be decrypted.
- `sh infrastructure/scripts/restore.sh DB.dump UPLOADS.tar.gz docker-compose.prod.yml`
- The scripts are untested; do one trial restore before the event.

## Monitoring
`/api/v1/health/live`, `/api/v1/health/ready`, agent `/health`, container health checks and request IDs in logs.
Add an external uptime check and log retention; metrics and alerting are not set up.
