import io
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.authentication import totp
from apps.authentication.models import EmailChallenge, Role, User
from apps.payments.models import Payment
from conftest import PASSWORD, csrf, emailed_code, make_user, post, signed_in
from test_submissions import confirmed_team

pytestmark = pytest.mark.django_db


def enrolled(email="admin@example.com", role=Role.SUPER_ADMIN):
    user = make_user(email, role=role)
    secret = totp.new_secret()
    User.objects.filter(pk=user.pk).update(mfa_secret=totp.encrypt(secret), mfa_enabled=True)
    return user, secret


def authenticator(client, user, secret):
    post(client, "/auth/staff/login", {"email": user.email, "password": PASSWORD})
    return post(client, "/auth/staff/mfa/verify", {"code": totp.code_at(secret, int(timezone.now().timestamp() // 30))})


def test_no_session_until_all_three_layers(client):
    user, secret = enrolled()
    assert post(client, "/auth/staff/email/verify", {"code": "000000"}).status_code == 403
    post(client, "/auth/staff/login", {"email": user.email, "password": PASSWORD})
    assert client.get("/api/v1/manage/dashboard").status_code == 403
    assert post(client, "/auth/staff/email/verify", {"code": "000000"}).status_code == 403  # layer two skipped
    assert authenticator(client, user, secret).json()["data"]["mfa"] == "email"
    assert client.get("/api/v1/manage/dashboard").status_code == 403
    assert client.get("/api/v1/auth/me").status_code == 403
    code = emailed_code()
    stored = EmailChallenge.objects.get(consumed_at=None).code_hash
    assert code not in stored and stored.startswith("pbkdf2_")
    assert not any(code in str(e.metadata) for e in AuditLog.objects.all())
    assert post(client, "/auth/staff/email/verify", {"code": code}).status_code == 200
    csrf(client)
    assert client.get("/api/v1/manage/dashboard").status_code == 200


def test_email_code_expiry_reuse_cooldown_and_attempts(client, settings):
    user, secret = enrolled()
    authenticator(client, user, secret)
    first = emailed_code()
    assert post(client, "/auth/staff/email/resend").status_code == 429  # cooldown
    EmailChallenge.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    assert post(client, "/auth/staff/email/verify", {"code": first}).json()["error"]["code"] == "code_expired"
    settings.STAFF_EMAIL_OTP_COOLDOWN = 0
    assert post(client, "/auth/staff/email/resend").status_code == 200
    second = emailed_code()
    for _ in range(5):
        assert post(client, "/auth/staff/email/verify", {"code": "000000" if second != "000000" else "111111"}).status_code in (401, 403)
    assert post(client, "/auth/staff/email/verify", {"code": second}).status_code == 429


def test_used_code_cannot_be_replayed(client):
    user, secret = enrolled()
    authenticator(client, user, secret)
    code = emailed_code()
    assert post(client, "/auth/staff/email/verify", {"code": code}).status_code == 200
    assert EmailChallenge.objects.get().consumed_at
    assert post(client, "/auth/staff/email/verify", {"code": code}).status_code == 403


def test_email_failure_fails_closed(client, settings):
    user, secret = enrolled()
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST = ""
    assert authenticator(client, user, secret).status_code == 503
    assert client.get("/api/v1/manage/dashboard").status_code == 403


def test_bootstrap_is_idempotent_and_leads_to_three_layer_access(client, django_capture_on_commit_callbacks):
    out = io.StringIO()
    call_command("bootstrap_superadmin", "Owner@Example.com", "--print-link", stdout=out)
    call_command("bootstrap_superadmin", "owner@example.com", "--print-link", stdout=out)
    assert User.objects.filter(role=Role.SUPER_ADMIN).count() == 1
    with pytest.raises(CommandError):
        call_command("bootstrap_superadmin", "second@example.com", stdout=out)
    link = [line for line in out.getvalue().splitlines() if "/activate?" in line][-1]
    q = {k: v[0] for k, v in parse_qs(urlparse(link).query).items()}
    assert post(client, "/auth/password/reset", {**q, "password": PASSWORD}).status_code == 200
    assert post(client, "/auth/password/reset", {**q, "password": PASSWORD}).status_code == 400  # link used
    assert post(client, "/auth/staff/login", {"email": "owner@example.com", "password": PASSWORD}).json()["data"]["mfa"] == "enrol"
    secret = post(client, "/auth/staff/mfa/enrol").json()["data"]["secret"]
    body = post(client, "/auth/staff/mfa/verify", {"code": totp.code_at(secret, int(timezone.now().timestamp() // 30))}).json()["data"]
    assert len(body["recovery_codes"]) == 8
    assert post(client, "/auth/staff/email/verify", {"code": emailed_code()}).status_code == 200
    assert client.get("/api/v1/manage/dashboard").status_code == 200
    # Lost authenticator: a recovery code replaces layer two, never layer three.
    other = type(client)(enforce_csrf_checks=True)
    post(other, "/auth/staff/login", {"email": "owner@example.com", "password": PASSWORD})
    assert post(other, "/auth/staff/mfa/verify", {"code": body["recovery_codes"][0]}).json()["data"]["mfa"] == "email"
    call_command("reset_staff_mfa", "owner@example.com", "--reason", "lost phone", stdout=out)
    assert not User.objects.get(email="owner@example.com").mfa_enabled
    csrf(client)
    assert client.get("/api/v1/manage/dashboard").status_code == 403  # sessions ended


def test_roles_and_permission_overrides():
    boss = signed_in(make_user("boss@example.com", Role.SUPER_ADMIN))
    admin_user = make_user("a@example.com", Role.ADMINISTRATOR)
    admin = signed_in(admin_user)
    assert admin.get("/api/v1/manage/staff").status_code == 403
    manager_user = make_user("e@example.com", Role.EVENT_MANAGER)
    manager = signed_in(manager_user)
    assert manager.get("/api/v1/manage/directory/payments").status_code == 403
    assert manager.get("/api/v1/manage/export/participants").status_code == 403
    assert boss.patch(f"/api/v1/manage/accounts/{manager_user.pk}", {"extra_permissions": ["staff.manage"]}, format="json").status_code == 400
    assert boss.patch(f"/api/v1/manage/accounts/{manager_user.pk}", {"extra_permissions": ["payments.view"]}, format="json").status_code == 200
    assert signed_in(User.objects.get(pk=manager_user.pk)).get("/api/v1/manage/directory/payments").status_code == 200


def test_directories_exports_and_team_management():
    _, team, leader, _ = confirmed_team("=HYPERLINK(1)")
    admin = signed_in(make_user("a@example.com", Role.ADMINISTRATOR))
    data = admin.get("/api/v1/manage/directory/participants?q=HYPERLINK&sort=name").json()["data"]
    assert data["total"] == 2
    assert admin.get("/api/v1/manage/directory/teams?payment=successful").json()["data"]["total"] == 1
    assert admin.get("/api/v1/manage/directory/teams?payment=failed").json()["data"]["total"] == 0
    stats = admin.get("/api/v1/manage/dashboard").json()["data"]["stats"]
    assert (stats["teams"], stats["participants"], stats["payments_successful"], stats["amount_inr"]) == (1, 2, 1, 800)
    export = admin.get("/api/v1/manage/export/teams")
    assert export.status_code == 200 and b"'=HYPERLINK(1)" in export.content
    member = team.members.get(is_leader=False)
    url = f"/api/v1/manage/directory/participants/{member.pk}"
    assert admin.patch(url, {"college": "New College", "account_active": False}, format="json").status_code == 200
    member.refresh_from_db()
    assert member.college == "New College" and not member.user.is_active
    log = admin.get("/api/v1/manage/directory/activity?module=export&role=administrator").json()["data"]
    assert log["total"] == 1


def test_reconciliation_needs_the_gateway_to_report_a_capture(monkeypatch):
    _, _, _, payment = confirmed_team("Recon", pay=False)
    admin = signed_in(make_user("a@example.com", Role.ADMINISTRATOR))
    url = f"/api/v1/manage/payments/{payment.pk}/reconcile"
    assert admin.post(url, {"reason": "payer sent a receipt"}, format="json").status_code == 503  # no keys
    from integrations import razorpay
    monkeypatch.setattr(razorpay, "fetch_order_payments", lambda order: [{"id": "pay_x", "status": "failed", "order_id": order}])
    admin.post(url, {"reason": "payer sent a receipt"}, format="json")
    assert Payment.objects.get(pk=payment.pk).status == "pending"
    assert admin.patch(f"/api/v1/manage/directory/payments/{payment.pk}", {"status": "successful"}, format="json").status_code == 403
    monkeypatch.setattr(razorpay, "fetch_order_payments",
                        lambda order: [{"id": "pay_y", "status": "captured", "order_id": order, "amount": payment.amount_paise}])
    assert admin.post(url, {"reason": "gateway dashboard shows capture"}, format="json").status_code == 200
    assert Payment.objects.get(pk=payment.pk).status == "successful"
    assert AuditLog.objects.filter(action="payment.reconcile_requested").count() == 3


def test_content_announcements_media_and_sponsors(client, django_capture_on_commit_callbacks):
    admin = signed_in(make_user("a@example.com", Role.ADMINISTRATOR))
    png = io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * 64)
    png.name = "logo.png"
    url = admin.post("/api/v1/manage/upload", {"file": png}, format="multipart").json()["data"]["url"]
    assert client.get(urlparse(url).path).status_code == 200
    html = io.BytesIO(b"<script>alert(1)</script>")
    html.name = "x.png"
    assert admin.post("/api/v1/manage/upload", {"file": html}, format="multipart").status_code == 400
    made = admin.post("/api/v1/manage/sponsors", {"name": "Acme", "tier": "media", "logo_url": url}, format="json")
    assert made.status_code == 201, made.content
    assert client.get("/api/v1/public/site").json()["data"]["sponsors"] == []  # draft is hidden
    with django_capture_on_commit_callbacks(execute=True):
        admin.patch(f"/api/v1/manage/sponsors/{made.json()['data']['id']}", {"status": "published"}, format="json")
    assert client.get("/api/v1/public/site").json()["data"]["sponsors"][0]["name"] == "Acme"

    _, team, leader, _ = confirmed_team("Ann")
    now = timezone.now()
    for title, extra in [("all", {}), ("expired", {"expires_at": now - timedelta(days=1)}), ("later", {"publish_at": now + timedelta(days=1)}),
                         ("judges", {"audience": "judges"}), ("leaders", {"audience": "team_leaders"}),
                         ("other", {"audience": "teams", "team_codes": "FRG-27-9999"})]:
        assert admin.post("/api/v1/manage/announcements", {"title": title, "body": "b", "status": "published", **extra},
                          format="json").status_code == 201
    seen = {a["title"] for a in signed_in(leader).get("/api/v1/participant/dashboard").json()["data"]["announcements"]}
    assert seen == {"all", "leaders"}
