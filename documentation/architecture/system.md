# System architecture
```mermaid
flowchart LR
  B[Browser] --> F[Next.js]
  B -->|/api/v1| D[Django + DRF]
  D --> P[(PostgreSQL)]
  D --> R[(Redis)]
  R --> W[Celery worker]
  D -->|Bearer token| A[AI agent]
  W -->|Bearer token| A
  D --> S[(Private file volume)]
  A -->|signed callback| D
```
## Frontend separation
`app/` maps URLs. `ui/` renders and never fetches directly. `data/` owns HTTP, schemas, queries and
state and imports nothing from `ui/`. Areas: public, participant, admin, judge, auth.

## Backend boundaries
Each `apps/<domain>` owns its models and services. Cross-app writes go through the owning app's
service functions, not its tables. Which layer may import which is in `system-design.md` and enforced by tests. `api/` holds shared conventions; `integrations/` outbound calls.

## AI service boundary
Separate deployable with its own dependencies and no database access to platform records.
It returns drafts; Django stores them and judges decide. Django is the source of truth.

## Email delivery (outbox)
`notify()` writes a `Notification` row in the same transaction as the change it describes, then queues
`notifications.deliver`. A request never waits for the mail server.
- **Nothing is lost.** A sweep runs every minute and picks up rows whose task was lost or whose worker died.
- **Retries:** 5 attempts, waiting 1, 5, 15 and 60 minutes. The final state is kept in `email_status`.
- **One sender per email.** A worker claims the row first, so a task queued twice sends once. If a worker dies after
  the mail server accepts a message but before the row is updated, that message can be sent again.
- **No links at rest.** The row stores an `action`; the link is built at send time, so retries carry a fresh one.
- **Priority.** Broadcasts use `BULK`, so verification and activation emails overtake them.

Email needs a running worker. The time a broadcast takes is recipients x mail server time / worker concurrency.

## Two people acting at once
- One person in two teams: `lock_people()` takes a PostgreSQL advisory lock per email address, in sorted order and
  before any row lock. New code that adds people to teams must call it first, in one call.
- One pass scanned twice, one order confirmed twice: row locks.
- Teammates editing one project: `revision` (optimistic lock).

## Public content
`/public/site` is served from a shared copy in Redis for up to 60 seconds and cleared when content is saved. Previews
bypass it. Without Redis it is built from the database. A new model shown there must be added to
`public_cache.connect()`.

## Limits per address
Rate limits use the address added by our own proxy (`TRUSTED_PROXY_COUNT`), never one supplied by the client. A venue
or college often shares one address, so limits are generous and each account has its own lockout after 5 failures.
