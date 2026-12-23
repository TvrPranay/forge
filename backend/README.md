# Backend (Django 5.2, DRF, Celery)
- `apps/` domain modules (authentication, registrations, payments, participants, submissions, evaluation, …)
- `api/v1/` HTTP layer. `permissions/roles.py` is the single source of authorisation.
- `tasks/` Celery tasks. Run exactly one worker with `--beat`; it sends scheduled announcements and
  24-hour submission deadline reminders every two minutes.

    pip install -r requirements/development.txt
    python manage.py migrate && python manage.py runserver
    celery -A config worker --beat -l info
    pytest

Management commands: `bootstrap_superadmin`, `create_staff`, `reset_staff_mfa`.
