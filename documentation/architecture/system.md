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
service functions, not its tables. `api/` holds shared conventions; `integrations/` outbound calls.

## AI service boundary
Separate deployable with its own dependencies and no database access to platform records.
It returns drafts; Django stores them and judges decide. Django is the source of truth.
