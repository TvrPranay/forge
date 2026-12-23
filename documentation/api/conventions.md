# API conventions
- Base `/api/v1`. Breaking changes get `/api/v2`. Paths are lowercase, plural, without trailing slash.
- JSON, snake_case. Times are ISO 8601 with offset.
- Success: `{"data": ..., "meta": {"request_id": "..."}}`. Lists will add `meta.page`.
- Error: `{"error": {"code", "message", "details"?, "request_id"}}`.
  400 validation, 401/403 access, 404, 409 conflict, 429 rate limit, 500, 503 not ready.
- Authentication: private by default. Session cookie + CSRF token.
- Service to service: `Authorization: Bearer <AI_AGENT_SERVICE_TOKEN>` and `X-Request-ID`; callbacks are signed.
- Long work goes to Celery.
- Payment confirmation, submission and AI jobs are safe to repeat.
- Files are uploaded to and downloaded from the API, which checks permission each time.

Full route list: `reference.md`.
