# Local setup
## With Docker (recommended)
1. Install Docker Desktop and start it.
2. Unzip the project and open a terminal in the `forge-platform` folder.
3. Create `.env`.
   - macOS / Linux: `sh infrastructure/scripts/init-env.sh`
   - Windows: `copy .env.example .env`, then replace every `change-me` value with your own long random text.
4. `docker compose up --build` (first run takes several minutes).
5. In a second terminal create the administrator:
   `docker compose exec backend python manage.py bootstrap_superadmin you@example.com --name "Your Name" --print-link`
6. Open the printed link within one hour, set a password of 12 or more characters, sign in at
   http://localhost:3000/admin/login, scan the QR code with an authenticator app, save the recovery codes and
   enter the emailed code. Without SMTP settings the code is printed by `docker compose logs backend worker`.
7. In the admin panel open **Event Management**: confirm settings and set *Registration open* to true.

## Without Docker
Install Node 22+, Python 3.13, PostgreSQL 16 and Redis 7. Export the variables in `.env.example`
(`POSTGRES_HOST=localhost`, `DJANGO_SETTINGS_MODULE=config.settings.development`), then in four terminals:

    cd backend  && pip install -r requirements/development.txt && python manage.py migrate && python manage.py runserver
    cd backend  && celery -A config worker --beat -l info
    cd ai-agent && pip install -r requirements/development.txt && uvicorn main:app --port 8100
    cd frontend && npm ci && npm run dev

## Accounts
- **More administrators:** sign in as Super Admin → Administration → send an invitation and choose a role.
- **Judges:** the same screen, role *judge*. Then assign projects under Evaluation & Judging.
- **Participants:** they sign up at `/signup`, the leader registers the team and pays; teammates get activation emails.
- **Lost authenticator:** use a recovery code, or `python manage.py reset_staff_mfa EMAIL --reason "..."`.

## Event day
Staff with check-in permission sign in on a phone, then scan each pass with the normal camera app.
The phone must be able to open `FRONTEND_URL`, so test this on the public address, not `localhost`.
If the session is new, sign in once and scan again. A participant ID can also be typed at `/checkin`.
