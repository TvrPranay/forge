# FORGE 2027 / Edition 01 platform
Powered by Teklozy. A 24-hour offline hackathon, 23–24 January 2027.

All eight build phases are in this repository: public website and CMS, registration and Razorpay payments,
participant portal, digital pass and check-in, project submissions, administrator portal, judge portal and
AI-assisted evaluation. **It is not yet production ready.** Read `FORGE_2027_IMPLEMENTATION_STATUS.md`
for what is untested or waiting on you.

## Run it locally
Needs Docker with Compose.

    ./infrastructure/scripts/init-env.sh        # creates .env with random local secrets
    docker compose up --build
    docker compose exec backend python manage.py bootstrap_superadmin you@example.com --name "Your Name" --print-link

| What | Address |
|---|---|
| Public website | http://localhost:3000 |
| Participant sign-in | http://localhost:3000/login |
| Administrator sign-in | http://localhost:3000/admin/login |
| Judge sign-in | http://localhost:3000/judge/login |
| Check-in desk | http://localhost:3000/checkin |

Step by step, including Windows: `documentation/development/setup.md`.
Production: `documentation/development/deployment.md`.

## Folders
| Path | Contents |
|---|---|
| `frontend/` | Next.js site and portals (`app` routes, `ui` screens, `data` API access) |
| `backend/` | Django REST API, domain apps, Celery tasks |
| `ai-agent/` | private FastAPI evaluation service |
| `infrastructure/` | Dockerfiles, Nginx, init, backup and restore scripts |
| `documentation/` | setup, deployment, environment, database, API, security |

## Tests
    cd frontend && npm ci && npm run lint && npm run typecheck && npm test && npm run build
    cd backend  && pip install -r requirements/development.txt && pytest     # needs PostgreSQL and Redis
    cd ai-agent && pip install -r requirements/development.txt && pytest
