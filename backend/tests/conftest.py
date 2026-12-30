import re
import time

import pytest
from django.core import mail
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.authentication import totp
from config.celery import app as celery_app
from apps.authentication.models import Role, User

PASSWORD = "Str0ng-Passw0rd!x"


@pytest.fixture(autouse=True)
def clean(settings, tmp_path):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.PRIVATE_STORAGE_ROOT = str(tmp_path / "private")
    settings.PUBLIC_MEDIA_ROOT = str(tmp_path / "public")
    # Run background tasks in place, so a test sees the emails its request caused.
    celery_app.conf.task_always_eager = True
    cache.clear()
    mail.outbox = []


def make_user(email="p@example.com", role=Role.PARTICIPANT, verified=True, **extra):
    return User.objects.create_user(email, PASSWORD, role=role, full_name="Test Person",
                                    email_verified_at=timezone.now() if verified else None, **extra)


@pytest.fixture
def client():
    return APIClient(enforce_csrf_checks=True)


def csrf(client):
    token = client.get("/api/v1/auth/csrf").json()["data"]["csrf_token"]
    client.credentials(HTTP_X_CSRFTOKEN=token)
    return client


def post(client, path, body=None, **kwargs):
    csrf(client)
    return client.post(f"/api/v1{path}", body or {}, format="json", **kwargs)


def staff_layers(client, user, secret):
    """Password, authenticator, then the emailed code."""
    assert post(client, "/auth/staff/login", {"email": user.email, "password": PASSWORD}).status_code == 200
    response = post(client, "/auth/staff/mfa/verify", {"code": totp.code_at(secret, int(time.time() // 30))})
    assert response.status_code == 200 and response.json()["data"]["mfa"] == "email", response.content
    return post(client, "/auth/staff/email/verify", {"code": emailed_code()})


def emailed_code():
    return re.search(r"code is (\d{6})", mail.outbox[-1].body)[1]


def signed_in(user):
    client = APIClient(enforce_csrf_checks=True)
    if user.is_staff_member:
        secret = totp.new_secret()
        User.objects.filter(pk=user.pk).update(mfa_secret=totp.encrypt(secret), mfa_enabled=True, mfa_last_step=0)
        response = staff_layers(client, user, secret)
    else:
        response = post(client, "/auth/login", {"email": user.email, "password": PASSWORD})
    assert response.status_code == 200, response.content
    return csrf(client)
