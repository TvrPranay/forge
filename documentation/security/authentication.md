# Authentication and access control (implemented)

## Sessions
Database-backed Django sessions in an HttpOnly, SameSite=Lax cookie (Secure in production), on the
same origin as the site (Next.js rewrites `/api/*`). Every write needs a CSRF token from `/auth/csrf`.
Participants: 24 h idle, 7 days absolute. Staff: 30 min idle, 8 h absolute.
Password change/reset, deactivation, role change or "sign out everywhere" ends existing sessions.

## Participants
Sign up → email link (24 h) → sign in. One account per person. Sign-up and reset replies do not reveal
whether an email exists.

## Staff
No public registration. Create the first account with
`python manage.py create_staff you@example.com --role super_admin`; invite others through
`POST /api/v1/manage/staff`. TOTP MFA is mandatory, with 8 single-use recovery codes. A staff password
reset also needs an authenticator code; a lost device is reset by a Super Administrator.

## Protection
5 failures per account (30 per IP) lock sign-in and MFA for 15 minutes. Endpoint throttles. TOTP replay
is rejected. MFA secrets are encrypted with a key derived from `DJANGO_SECRET_KEY` (rotating it
requires MFA re-enrolment).

## Roles
The capability table in `backend/permissions/roles.py` is authoritative and enforced by the API.
Staff capabilities apply only to MFA-verified sessions. Frontend redirects are convenience only.

## Audit
Append-only (`audit` app): sign-ins, failures, sign-outs, password, MFA, role, account and setting
changes. Sensitive keys are redacted.

## Proxies
Set `TRUSTED_PROXY_COUNT` to the number of reverse proxies in front of Django (1 with Next.js only,
2 with Nginx in front), otherwise IP limits are shared or spoofable.

## Staff sign-in: three layers (all staff, including judges)

Password → authenticator code (TOTP or a single-use recovery code) → 6-digit code emailed to the account.
No authenticated session exists until all three pass. Email codes are stored hashed, expire after
`STAFF_EMAIL_OTP_TTL` (default 300 s), allow 5 attempts, have a 60 s resend cooldown and are single use.
If email cannot be sent, sign-in stops (fails closed). In development without SMTP the code is printed in the backend log.

### First Super Administrator

    docker compose exec backend python manage.py bootstrap_superadmin you@example.com --name "Your Name" --print-link

Open the one-time link (valid 1 hour), set a password of 12+ characters, then sign in at `/admin/login`.
Scan the QR code, save the recovery codes, then enter the emailed code. Running the command again never creates a second
Super Administrator. Do not paste the link into chat, tickets or logs.

### Recovery
* Lost authenticator: use a recovery code at step two.
* No codes left: another Super Administrator chooses Administration → account → Reset authenticator.
* Only Super Administrator locked out, on the server:
  `python manage.py reset_staff_mfa you@example.com --reason "lost phone"`.
