import re
import time
from urllib.parse import parse_qs, urlparse

import pytest
from django.core import mail

from apps.audit.models import AuditLog
from apps.authentication import totp
from apps.authentication.models import Role, User
from conftest import PASSWORD, csrf, make_user, post, signed_in

pytestmark = pytest.mark.django_db


def link_params(message):
    return {k: v[0] for k, v in parse_qs(urlparse(re.search(r"http\S+", message.body)[0]).query).items()}


def test_signup_verify_login_logout(client, django_capture_on_commit_callbacks):
    body = {"full_name": "Asha", "email": "Asha@example.com", "phone": "+919876543210", "password": PASSWORD, "accept_terms": True}
    with django_capture_on_commit_callbacks(execute=True):
        assert post(client, "/auth/signup", body).status_code == 202
    user = User.objects.get(email="asha@example.com")
    assert PASSWORD not in user.password and user.password.startswith("pbkdf2_")
    with django_capture_on_commit_callbacks(execute=True):
        blocked = post(client, "/auth/login", {"email": user.email, "password": PASSWORD})
    assert blocked.json()["error"]["code"] == "email_not_verified"
    assert post(client, "/auth/verify-email", {"token": link_params(mail.outbox[0])["token"]}).status_code == 200
    assert post(client, "/auth/login", {"email": user.email, "password": PASSWORD}).status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200
    csrf(client)
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 403
    assert {"account.created", "auth.login", "auth.logout"} <= set(AuditLog.objects.values_list("action", flat=True))


def test_duplicate_signup_is_not_disclosed(client):
    make_user("a@example.com")
    body = {"full_name": "A", "email": "a@example.com", "phone": "9876543210", "password": PASSWORD, "accept_terms": True}
    assert post(client, "/auth/signup", body).status_code == 202
    assert User.objects.count() == 1


def test_login_requires_csrf(client):
    make_user()
    assert client.post("/api/v1/auth/login", {"email": "p@example.com", "password": PASSWORD}, format="json").status_code == 403


def test_lockout_and_failures_are_audited_without_secrets(client):
    make_user()
    for _ in range(5):
        assert post(client, "/auth/login", {"email": "p@example.com", "password": "wrong"}).status_code == 403
    assert post(client, "/auth/login", {"email": "p@example.com", "password": PASSWORD}).status_code == 429
    assert AuditLog.objects.filter(action="auth.login_failed").count() == 5
    assert "wrong" not in str(list(AuditLog.objects.values_list("metadata", flat=True)))


def test_password_reset_is_single_use_and_ends_sessions(client, django_capture_on_commit_callbacks):
    user = make_user()
    old = signed_in(user)
    with django_capture_on_commit_callbacks(execute=True):
        assert post(client, "/auth/password/forgot", {"email": user.email}).status_code == 202
    params = {**link_params(mail.outbox[-1]), "password": "An0ther-Passw0rd!"}
    assert post(client, "/auth/password/reset", params).status_code == 200
    assert post(client, "/auth/password/reset", params).status_code == 400
    assert old.get("/api/v1/auth/me").status_code == 403
    assert post(client, "/auth/password/reset", {**params, "token": "bad"}).status_code == 400


def test_sessions_expire_and_can_be_revoked(settings):
    user = make_user()
    a, b = signed_in(user), signed_in(user)
    assert a.post("/api/v1/auth/logout-all").status_code == 204
    assert b.get("/api/v1/auth/me").status_code == 403
    c = signed_in(user)
    settings.PARTICIPANT_SESSION_LIMITS = (-1, 3600)
    assert c.get("/api/v1/auth/me").status_code == 403


def test_totp_matches_rfc_6238():
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
    assert totp.code_at(secret, 59 // 30, digits=8) == "94287082"


def test_staff_mfa_enrolment_replay_and_recovery(client):
    admin = make_user("admin@example.com", Role.ADMINISTRATOR)
    creds = {"email": admin.email, "password": PASSWORD}
    assert post(client, "/auth/login", creds).status_code == 403  # wrong portal
    assert post(client, "/auth/staff/login", creds).json()["data"]["mfa"] == "enrol"
    assert client.get("/api/v1/auth/me").status_code == 403  # password alone gives nothing
    secret = post(client, "/auth/staff/mfa/enrol").json()["data"]["secret"]
    code = totp.code_at(secret, int(time.time() // 30))
    done = post(client, "/auth/staff/mfa/verify", {"code": code})
    recovery = done.json()["data"]["recovery_codes"]
    assert done.status_code == 200 and len(recovery) == 8
    admin.refresh_from_db()
    assert secret not in admin.mfa_secret and recovery[0] not in str(admin.mfa_recovery)
    post(client, "/auth/staff/login", creds)
    assert post(client, "/auth/staff/mfa/verify", {"code": code}).status_code == 403  # replay
    assert post(client, "/auth/staff/mfa/verify", {"code": recovery[0]}).status_code == 200
    post(client, "/auth/staff/login", creds)
    assert post(client, "/auth/staff/mfa/verify", {"code": recovery[0]}).status_code == 403


@pytest.mark.parametrize("role,audit,staff", [
    (Role.SUPER_ADMIN, 200, 200), (Role.ADMINISTRATOR, 200, 403), (Role.REGISTRATION_MANAGER, 403, 403),
    (Role.EVENT_MANAGER, 403, 403), (Role.SUBMISSION_MANAGER, 403, 403), (Role.JUDGE, 403, 403), (Role.PARTICIPANT, 403, 403),
])
def test_role_boundaries(role, audit, staff):
    client = signed_in(make_user("u@example.com", role))
    assert client.get("/api/v1/manage/audit").status_code == audit
    assert client.get("/api/v1/manage/staff").status_code == staff


def test_anonymous_cannot_reach_protected_apis(client):
    for path in ("/auth/me", "/manage/audit", "/manage/staff"):
        assert client.get(f"/api/v1{path}").status_code == 403


def test_role_change_and_deactivation_revoke_access():
    boss = signed_in(make_user("boss@example.com", Role.SUPER_ADMIN))
    target = make_user("m@example.com", Role.ADMINISTRATOR)
    session = signed_in(target)
    assert boss.patch(f"/api/v1/manage/accounts/{target.id}", {"role": "judge"}, format="json").status_code == 200
    assert session.get("/api/v1/auth/me").status_code == 403
    assert boss.patch(f"/api/v1/manage/accounts/{target.id}", {"is_active": False}, format="json").status_code == 200
    assert AuditLog.objects.filter(action__in=["role.changed", "account.deactivated"]).count() == 2


def test_audit_is_append_only():
    entry = AuditLog.objects.create(action="x")
    with pytest.raises(RuntimeError):
        entry.save()
    with pytest.raises(RuntimeError):
        entry.delete()
