# Environment variables
Set in `.env` (never committed). Placeholders are in `.env.example`.

| Variable | Purpose |
|---|---|
| `DJANGO_SETTINGS_MODULE` | `config.settings.development` locally; production compose sets production |
| `DJANGO_SECRET_KEY` | Required. Signs sessions and encrypts authenticator secrets. 50+ characters |
| `DJANGO_DEBUG` | `false` in production |
| `DJANGO_ALLOWED_HOSTS` | Host names Django answers to |
| `CORS_ALLOWED_ORIGINS` | Site origins allowed to call the API |
| `POSTGRES_DB` | Database name |
| `POSTGRES_USER` | Database user |
| `POSTGRES_PASSWORD` | Required database password |
| `AI_AGENT_SERVICE_TOKEN` | Required shared secret, 32+ characters |
| `LOG_LEVEL` | Logging level |
| `BACKEND_URL` | Where Next.js reaches Django. Without it public pages show built-in facts and every form reports that nothing was saved |
| `FORGE_DEMO_MODE` | `true` serves sample accounts and data when there is no backend. Never on a real site |
| `FRONTEND_URL` | Public site address, used in email links and QR codes |
| `TRUSTED_PROXY_COUNT` | Proxies in front of Django, for real client addresses |
| `EMAIL_HOST` | SMTP server. Required in production |
| `EMAIL_PORT` | SMTP port |
| `EMAIL_HOST_USER` | SMTP user |
| `EMAIL_HOST_PASSWORD` | SMTP password |
| `DEFAULT_FROM_EMAIL` | Sender address |
| `RAZORPAY_KEY_ID` | Razorpay key ID |
| `RAZORPAY_KEY_SECRET` | Razorpay secret |
| `RAZORPAY_WEBHOOK_SECRET` | Webhook signing secret |
| `STAFF_EMAIL_OTP_TTL` | Seconds a staff email code is valid |
| `AI_AGENT_PROVIDER` | `anthropic` or `openai_compatible` |
| `AI_AGENT_PROVIDER_BASE_URL` | Only for a compatible endpoint |
| `AI_AGENT_API_KEY` | AI provider key |
| `AI_AGENT_MODEL` | Model name |
| `AI_AGENT_INPUT_PRICE_PER_MTOK` | Cost tracking |
| `AI_AGENT_OUTPUT_PRICE_PER_MTOK` | Cost tracking |
| `AI_AGENT_GITHUB_TOKEN` | Optional read-only GitHub token |
| `SITE_DOMAIN` | Production only: domain without https:// |
