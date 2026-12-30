# System design for FORGE
Which design topics this hackathon needs, where each one lives in the code, and which ones we leave out on purpose.
How the pieces fit together: `system.md`.

## 1. What the system must handle
| Need | Target | Why |
|---|---|---|
| Registration | No person in two teams, no lost sign-up | People act at the same moment |
| Submission deadline | Every team can save and submit in the last hour | The busiest hour of the event |
| Check-in | One entry per pass, answer in under a second | A queue at the door |
| Judging | Scores are traceable and never silently changed | Results will be questioned |
| Site | Stays readable when Redis or the mail server is down | Visitors come from a campaign |

**Planning size (an assumption, not a forecast): 1,000 teams, 4,000 people.** Measured on a 2-core test machine:

| Path | Result | Limited by |
|---|---|---|
| Sign-up or login | about 12 per second | Password hashing (CPU). Add cores, not caching |
| Public site content | about 350 per second | The API workers |
| Admin lists, 100 rows | 10-20 ms each, 4-7 queries | Nothing yet |
| Announcement to 4,000 people, 1 s per email | about 35 minutes with 2 worker processes | The mail server and worker count |

So: announce anything urgent on screen as well as by email, and repeat these measurements on the real server.

## 2. Topics we use
| Topic | Where | What it prevents |
|---|---|---|
| Modular monolith | `backend/apps/<domain>` | Rules spread across screens |
| Separate service at a real boundary | `ai-agent/` | Slow, untrusted AI work affecting the event |
| Queue and outbox | `apps/notifications` | Requests waiting for email; lost email |
| Priority | `URGENT` and `BULK` | A broadcast delaying verification emails |
| Retry with backoff | `delivery.py`, `evaluation/tasks.py` | One short outage becoming a failure |
| Idempotency | payment confirmation, AI callback, `dedupe_key` | The same event counted twice |
| Pessimistic and advisory locks | `lock_people()`, check-in, scoring | Two people changing one thing at once |
| Optimistic lock | `Project.revision` | Teammates overwriting each other |
| Database constraints | `integrity_rules` migrations | Impossible data, whatever code writes it |
| Cache with invalidation | `apps/content/public_cache.py` | Visitors becoming database load |
| Rate limit and lockout | `REST_FRAMEWORK`, `throttle.py` | Guessing and flooding |
| Roles, deny by default | `permissions/roles.py` | Access nobody decided to give |
| Audit log, immutable versions | `apps/audit`, `SubmissionVersion` | Disputes without evidence |
| Graceful degradation | `public_cache`, email sweep | One broken part taking down the rest |
| Observability | request ID, `forge.request` timing, email backlog alarm | Learning about problems from participants |

## 3. Topics we do not use yet
| Topic | Add it when |
|---|---|
| Microservices | Separate teams need to release parts independently |
| Kafka or another event stream | Several systems must replay the same events |
| Read replicas, sharding | The database, not the CPU, is the measured limit |
| CQRS, event sourcing | Reports slow down normal use |
| WebSockets | The 15-second refresh at check-in is not enough |
| Kubernetes | One server is not enough and someone can operate it |

Each adds parts that can fail during a 24-hour event with a small team.

## 4. SOLID in this code
| Principle | Rule here | Example |
|---|---|---|
| Single responsibility | One reason to change per module | `directories.py` says what a list contains; `directory.py` serves it |
| Open/closed | Add an entry, do not edit a chain of `if`s | `RESOURCES`, `DIRECTORIES`, `audiences.RULES` |
| Liskov substitution | Every variant keeps the same promise | Whoever an audience emails is exactly who can see it, tested for all of them |
| Interface segregation | Ask for only what you use | A link builder takes a user, nothing else |
| Dependency inversion | General code does not know specific code | Accounts register their links with `notifications`; it never imports accounts |

Do not add an interface for something that has one implementation and no second one in sight.

**Allowed dependencies** (checked by `tests/test_architecture.py`, circular ones are refused):

```mermaid
flowchart TD
  api --> permissions --> apps
  api --> apps
  tasks --> apps
  apps --> common
  apps --> integrations
```

## 5. Known weak spots
- One server, one disk, one database: if it stops, the event site stops. Backups limit loss, not downtime.
- `checkout()` holds a database connection and a row lock while it calls the payment gateway.
- Some services take the web `request` object only to record who acted. Passing the person and address instead would
  let scripts and jobs use them.
- Changing a published criterion affects judging already in progress. The rubric is stored with each submitted score,
  so a mismatch is detected and refused, not repaired.
