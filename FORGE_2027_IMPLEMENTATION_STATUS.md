# FORGE 2027 / Edition 01: implementation status
As of 24 December 2026. **The platform is built and passes its local tests. It is not production ready.**

It has never run in Docker or on a server, and no real payment, email or AI call has been made.
The acceptance conditions you set for payment verification, a provisioned administrator and AI reports
from a real provider are therefore **not met yet**.

Status key: **T** completed and tested · **U** implemented but not fully tested · **P** partially implemented ·
**N** not implemented · **B** blocked by an external dependency · **C** requires organiser confirmation.
"Tested" means automated tests or the local browser run, not real-world use.

## New theme (25 December 2026, replaces the orange and black design)

- Warm off-white page, navy headlines and buttons, cyan accent. Orange is used only in the "Beyond the build" drawings.
- "//" separators removed. The staff sign-in link on the password page is removed; administrators type `/admin/login`.
- "Beyond the build": tabs, one large card and three small cards, with moving drawings on a canvas (still when reduced motion is on).
- Sponsors: title strip plus two co-powered cards. With no published sponsor it shows Teklozy as title partner and two "Partner slot open" cards. The "Only 3 partners" headline is fixed text in `frontend/ui/components/blocks/html.ts`; extra partner tiers are listed underneath.
- FAQ: chat thread on the homepage and `/faq`. Footer: five pillars on the homepage and public pages, including the legal links.
- Shared files: `frontend/ui/components/blocks/`, `frontend/public/site/css/blocks.css`, `frontend/public/site/js/blocks.js`.
- Checked in headless Chromium at 1440 and 390 px widths, with the end-to-end journey, 6 frontend, 75 backend and 12 AI service tests passing. Not checked on real phones, Safari or Firefox.
- `/experience` keeps its earlier layout in the new colours. The earlier screenshots and design references describe the old colours.

## A and B. Feature inventory and status
Every API route is listed in `documentation/api/reference.md`; every table and relationship in
`documentation/database/architecture.md`; every permission in `documentation/security/permissions.md`.

| Module | Screens | What the backend and database do | Status |
|---|---|---|---|
| Foundation | loading, error and not-found states | health checks, request IDs, one error format, structured logs | T |
| Frontend architecture | `app` routes, `ui` screens, `data` API layer | same-origin proxy, typed client, CSRF | T |
| Backend architecture | — | Django apps by domain, REST `/api/v1`, Celery worker and scheduler | T (scheduler timer itself: U) |
| Database | — | PostgreSQL models, migrations, unique constraints, row locks | T |
| Participant authentication | `/signup`, `/login`, `/verify-email`, `/forgot-password`, `/reset-password`, `/activate` | sessions, verification, single-use reset, lockout, expiry, logout everywhere | T; real email B |
| Three-layer staff login | `/admin/login`, `/judge/login` | password, authenticator (replay-proof, recovery codes), emailed code (expiry, cooldown, attempt limit); no session before all three | T; real email B |
| Administrator provisioning | command line | `bootstrap_superadmin`, `create_staff`, `reset_staff_mfa`; no public admin signup | T; **your account does not exist yet** |
| Roles and permissions | Administration | eight roles, per-person grant and deny, checked on every API | T |
| Registration | `/register` | team draft, 2–5 members, duplicate checks, server-side fee | T |
| Payment | checkout step | Razorpay order, signature and gateway verification, webhooks, idempotent confirmation, failure, refund record, reconciliation | U with simulated gateway; **real money B** |
| Receipts | participant portal | receipt number and record after verified payment | T; no PDF or tax invoice (N) |
| Participant accounts | activation email | individual account and ID per member | T; delivery B |
| Public website | `/`, about, schedule, prizes, experience, sponsors, startups, gallery, faq, contact, legal | managed content, preview, enquiries with spam trap | T; content C; legal pages empty |
| Participant dashboard | dashboard, announcements, notifications, schedule, support, settings | real records only | T |
| Team management | My Team | leader corrects study details | P: no member replacement after payment |
| Project submission | workspace | rounds, windows, drafts, conflict detection, submit, resubmit, changes requested | T |
| File storage | workspace | private disk volume, allow-list, signature and archive checks, permissioned download | P: no antivirus, no cloud storage |
| Submission history | history | immutable versions | T |
| Administrator portal | overview, participants and teams, payments, check-in, submissions, evaluation, event, media, website, administration | live counts, search, filter, sort, paging, edit, audit log | T; manual team registration N |
| Website CMS | Website & Content, Event Management | draft, publish, archive; settings stay hidden until confirmed | T |
| Sponsors, startups, gallery | Sponsors & Media | tiers, albums, upload or URL | T for API; upload screen U |
| Announcements | Event Management | audiences, schedule, expiry; emailed and listed once per person | T; email B |
| Judge portal | `/judge`, review | assigned projects only, rubric, comments, draft, final, deadline, reopen | T |
| AI evaluation | Evaluation & Judging, judge review | signed jobs, documents and public GitHub read as data, evidence check, retry, injection flag | U with a stand-in model; **real provider B** |
| Human scoring | judge review | weighted rubric totalling 100, history | T |
| Final score | evaluation detail | 20% AI + 80% human in Django, reasoned adjustment, human approval | T |
| Result publication to participants | — | — | **N**: no winners, leaderboard or certificates |
| QR participant pass | `/participant/pass` | backend-generated PNG, random token, print and download | T (decoded by software; phone camera U) |
| Event check-in | `/checkin`, Admin → Check-in | token or ID lookup, eligibility and payment check, confirm, duplicate block, undo with reason, staff and time recorded | T |
| Notifications | portal list, email | account, registration, payment, team update, submission, deadline, announcement, check-in, judge assignment, reopen, approval, staff access change | P: no SMS or push, no failed-email retry, no help-reply notice |
| Reporting | Export buttons | CSV with formula protection, audit logged | T; Excel N |
| Deployment | — | dev and production Compose, TLS Nginx, backup and restore scripts | U: **never built or run** |
| Security | — | see `SECURITY.md` | P: limitations listed there |
| Testing | — | see section F | T |

## Mobile experience (added 25 December 2026)

Phones and small tablets (up to 899px) now have their own layouts. The mapping is in
`documentation/development/mobile-experience.md`.

Checked in headless Chromium with local test data:

- 215 page views at 320, 360, 390, 430 and 768px: no horizontal overflow, no off-screen or clipped headings,
  and no tap target under 40px (links inside running text are not counted).
- Menus, tabs, accordions, swipe deck, photo viewer, dock, sheets and deep links: all interaction checks passed.
- Full browser flow (admin login, submission, judging, check-in) passed on a rerun. The first run stopped because the
  test's QR reader could not decode one generated code at its native size; the same image decoded when resized.
- Desktop at 900, 1024 and 1440px: 129 screenshot pairs of old and new builds, identical (live countdowns hidden).
- Lint 0 errors (2 earlier warnings), type check, 6 frontend tests and production build passed.

Not checked: real phones, Safari or Firefox, screen readers, slow networks.

Desktop screens other than the homepage had no reference images in the mobile brief, so their phone layouts are
based on the existing desktop screens.

## C. Remaining work
| What is missing | Why it matters | Blocks production? | What to do |
|---|---|---|---|
| Razorpay keys and one real payment, failure and refund | proves registration works with money | **Yes** | add test keys, run on a public address, then live keys |
| SMTP email | activation, reset and every staff login code | **Yes** | add SMTP settings and send real messages; set SPF and DKIM |
| Privacy, terms and refund text | sign-up asks people to accept them | **Yes** | have them written and reviewed; publish in admin |
| Docker build, server, domain, TLS | nothing is hosted | **Yes** | follow `deployment.md` on a test server |
| Confirmed venue, timings and benefits | hidden until confirmed | **Yes** | confirm in Event Management |
| Antivirus scanning of uploads | judges open participants' files | **Yes**, in my judgement | add ClamAV or a scanning service |
| Backup and restore rehearsal | scripts are untested | **Yes** | run both on the test server |
| AI provider key and model | no real AI report has been produced | For AI scoring | set `AI_AGENT_API_KEY`, `AI_AGENT_MODEL`; check several reports by hand |
| Real phones and Safari, Firefox | only Chromium was used | Strongly advised | test registration, upload and camera check-in |
| Load test and independent security review | many users at the deadline | Advised | test before opening registration |
| Member replacement or manual team entry | late changes need a developer | No | ask for an admin tool |
| Result publication, certificates | participants cannot see outcomes | No, needed at event end | decide what to publish, then build |
| Excel export, PDF invoice | convenience and possible tax need | Ask your accountant | build if required |
| Background email and retry for registration mail | a slow mail server slows requests; failures are not resent | No | move delivery to Celery |
| Script Content-Security-Policy, certificate renewal, metrics and alerts | hardening and operations | No | configure with hosting |

Incomplete database relationships: none found for the built features. Failed tests: none in the last run.
Missing Figma references: none; all 25 frames were supplied. Admin and portal screens follow them but are not pixel copies.

## D. What you need to provide
- [ ] Domain name and a Linux server (database and file storage run on it; no separate storage keys needed)
- [ ] TLS certificate
- [ ] SMTP provider credentials and sender address
- [ ] Razorpay account: key ID, secret, webhook secret
- [ ] AI provider API key and model name (optional GitHub read-only token)
- [ ] Privacy, terms and refund policies
- [ ] Venue (and whether Hyderabad is correct), schedule, meals, swag, certificates, accommodation, transport, eligibility
- [ ] Registration dates, submission rounds, judging criteria and judges
- [ ] Contact email and official Instagram, LinkedIn and WhatsApp links
- [ ] Sponsor names and logos, gallery media

## E. Login and access
| | Local address |
|---|---|
| Public website | http://localhost:3000 |
| Participant login | http://localhost:3000/login |
| Administrator login | http://localhost:3000/admin/login |
| Judge login | http://localhost:3000/judge/login |
| Check-in | http://localhost:3000/checkin |

In production replace `http://localhost:3000` with `https://YOUR-DOMAIN`.

**Start:** `sh infrastructure/scripts/init-env.sh` then `docker compose up --build` (Windows and no-Docker steps: `documentation/development/setup.md`).

**First administrator (account identifier = your email):**

    docker compose exec backend python manage.py bootstrap_superadmin you@example.com --name "Your Name" --print-link

No account or password exists until you run this.

1. Open the printed link within one hour; set a password of at least 12 characters.
2. Sign in with email and password.
3. Scan the QR code with an authenticator app, enter the code, save the recovery codes.
4. Enter the code emailed to you. Without SMTP on a local run it appears in `docker compose logs backend worker`.

**Later logins:** password → authenticator code → email code.
**Recovery:** use a recovery code (email code still required), ask another Super Admin to reset MFA, or run
`python manage.py reset_staff_mfa you@example.com --reason "..."`. Forgotten password: `/forgot-password`.
**More administrators:** Administration → invite, choose a role. **Judges:** same, role *judge*, then assign projects.

## F. Testing report
| Executed | Result |
|---|---|
| Backend `pytest` (PostgreSQL, Redis) | 75 passed |
| AI agent `pytest` | 12 passed, 1 deprecation warning |
| Frontend `vitest` | 6 passed |
| `eslint` | 0 errors, 2 style warnings |
| `tsc`, `next build` | passed |
| `makemigrations --check` | no changes |
| `check --deploy` (production settings) | no issues |
| `npm audit`, `pip-audit` | no known vulnerabilities |
| `ruff` with security rules | 12 findings left: style, FastAPI's usual pattern, and URL opens to configured addresses |
| `bandit` | no high; 3 medium, all those URL opens |
| Compose configuration, development and production | valid |
| Browser run in Chromium | passed (below) |

**Browser run:** administrator activation and three-layer login; round, judge, drafts, 30 MB upload, fake PDF
rejected, submission, private download; AI job through Django, worker, agent and callback **with a stand-in
model**; judge scoring; official score 82.80 from AI 70 and human 86, approved; CSV export; QR decoded and used
for check-in; duplicate shown; participant refused at the desk; internal route blocked; 24 public and participant
pages at five widths (360 to 1440 px) with no sideways scroll; 29 internal links. The one server error seen
(503 on payment reconciliation) is expected without Razorpay keys. Registration and payment are covered by
backend tests, not by this browser run. The browser scripts are not part of the ZIP.

**Security tests covered:** wrong password, lockout, wrong and replayed authenticator codes, expired and reused
email codes, recovery, session expiry and revocation, role boundaries, direct access, CSRF, forged webhooks,
amount and order checks, unsafe files and archives, other teams' files, judges' isolation, callback signatures,
prompt-injection flagging, unauthorised check-in.

**Not executed:** Docker image build or run; production deployment; backup and restore; real Razorpay, SMTP or AI
provider; real phone camera; Safari, Firefox, physical devices; load test; penetration test; antivirus.

**Fixed during this phase:** the judge's "Draft saved" message vanished on first save; the QR image had no quiet
margin and held only a raw token that a phone camera could not act on; server-side page loading would have been
redirected in production.

**Known bugs:** none open that the tests found. **Security findings:** see the limitations in `SECURITY.md`.
**Deployment limitations:** one scheduler worker only; single server; files on one disk volume.

## G. Project structure
    forge-platform/
    ├── FORGE_2027_IMPLEMENTATION_STATUS.md  README.md  SECURITY.md
    ├── .env.example  docker-compose.yml  docker-compose.prod.yml
    ├── frontend/        app/  data/  ui/  public/  package.json + lockfile
    ├── backend/         api/  apps/  config/  integrations/  middleware/  permissions/  tasks/  tests/  requirements/
    ├── ai-agent/        app/ (api, core, evaluator, models, tests)  main.py  requirements/
    ├── infrastructure/  docker/  nginx/  scripts/
    └── documentation/   api/  architecture/  database/  development/  security/

- 25 December 2026: sponsors, FAQ and footer resized to fit one screen; FAQ opens one answer at a time; no sponsor is named as title partner until one is published in the admin portal.
