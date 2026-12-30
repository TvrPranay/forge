"""Email outbox: requests never wait for the mail server, and no email is lost or sent twice."""
import re
from datetime import timedelta

import pytest
from django.core import mail
from django.utils import timezone

from apps.authentication.models import User
from apps.notifications import delivery, services, tasks
from apps.notifications.models import Notification
from conftest import make_user, post

pytestmark = pytest.mark.django_db
SMTP = "django.core.mail.backends.smtp.EmailBackend"


@pytest.fixture
def queue(monkeypatch):
    """Records queued tasks instead of running them."""
    calls = []
    monkeypatch.setattr(tasks.deliver_notification, "apply_async", lambda args, **options: calls.append((args[0], options)))
    return calls


@pytest.fixture
def broken_mail(monkeypatch):
    def refuse(*args, **kwargs):
        raise OSError("mail server is down")
    monkeypatch.setattr(delivery, "send_mail", refuse)


def queued(**extra):
    return Notification.objects.create(user=make_user(), kind="k", title="T", body="B", email_due_at=timezone.now(), **extra)


def test_signup_only_queues_the_email(client, queue, broken_mail, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        response = post(client, "/auth/signup", {"full_name": "A", "email": "new@example.com", "phone": "9876543210",
                                                 "password": "Str0ng-Passw0rd!x", "accept_terms": True})
    note = Notification.objects.get()
    assert response.status_code == 202 and not mail.outbox
    assert [c[0] for c in queue] == [str(note.pk)] and note.email_status == "queued"
    delivery_text = note.title + note.body
    assert "token" not in delivery_text and "http" not in delivery_text


def test_a_queue_failure_does_not_fail_the_request(monkeypatch, django_capture_on_commit_callbacks):
    def down(*args, **kwargs):
        raise ConnectionError
    monkeypatch.setattr(tasks.deliver_notification, "apply_async", down)
    with django_capture_on_commit_callbacks(execute=True):
        note = services.notify(make_user(), "k", "T", "B")
    monkeypatch.undo()
    assert delivery.sweep() == 0  # not yet due
    Notification.objects.filter(pk=note.pk).update(email_due_at=timezone.now())
    assert delivery.sweep() == 1
    assert len(mail.outbox) == 1


def test_duplicate_tasks_send_once():
    note = queued()
    for _ in range(3):
        delivery.deliver(note.pk)
    note.refresh_from_db()
    assert len(mail.outbox) == 1 and note.email_status == "sent" and note.email_due_at is None


def test_failures_back_off_then_stop(broken_mail):
    note = queued()
    for attempt in range(1, delivery.MAX_ATTEMPTS + 1):
        delivery.deliver(note.pk)
        note.refresh_from_db()
        assert note.email_attempts == attempt and note.email_status == "failed"
        if attempt < delivery.MAX_ATTEMPTS:
            assert note.email_due_at > timezone.now()
            delivery.deliver(note.pk)  # too early: ignored
            note.refresh_from_db()
            assert note.email_attempts == attempt
            Notification.objects.filter(pk=note.pk).update(email_due_at=timezone.now())
    assert note.email_due_at is None and delivery.sweep() == 0


def test_an_email_whose_worker_died_is_sent_later():
    note = queued()
    assert delivery._claim(note.pk)  # the worker stops here
    assert delivery.sweep() == 0
    Notification.objects.filter(pk=note.pk).update(email_due_at=timezone.now() - timedelta(seconds=1))
    assert delivery.sweep() == 1 and len(mail.outbox) == 1


def test_missing_smtp_settings_are_reported_not_retried(settings):
    settings.EMAIL_BACKEND, settings.EMAIL_HOST = SMTP, ""
    note = queued()
    delivery.deliver(note.pk)
    note.refresh_from_db()
    assert note.email_status == "not_configured" and note.email_due_at is None


def test_broadcasts_wait_behind_personal_email(queue, django_capture_on_commit_callbacks):
    user = make_user()
    with django_capture_on_commit_callbacks(execute=True):
        services.notify(user, "k", "Broadcast", "B", priority=services.BULK)
        services.notify(user, "k", "Verify", "B")
    broadcast, personal = (options["priority"] for _, options in queue)
    assert personal < broadcast  # Redis serves the lowest number first


def test_unactivated_teammate_can_ask_for_a_new_link(client, monkeypatch, django_capture_on_commit_callbacks):
    User.objects.create_user("mate@example.com", None, full_name="Mate")
    with django_capture_on_commit_callbacks(execute=True):
        assert post(client, "/auth/password/forgot", {"email": "mate@example.com"}).status_code == 202
    uid, token = re.search(r"/activate\?uid=([\w-]+)&token=(\S+)", mail.outbox[-1].body).groups()
    body = {"uid": uid, "token": token, "password": "Member-Passw0rd!"}
    real = timezone.now().timestamp()
    monkeypatch.setattr("django.core.signing.time.time", lambda: real + 8 * 86400)
    assert post(client, "/auth/password/reset", body).status_code == 400  # expired after 7 days
    monkeypatch.setattr("django.core.signing.time.time", lambda: real + 6 * 86400)
    assert post(client, "/auth/password/reset", {**body, "token": token[:-2] + "xx"}).status_code == 400
    assert post(client, "/auth/password/reset", body).status_code == 200
    assert post(client, "/auth/password/reset", body).status_code == 400  # works once
    assert post(client, "/auth/login", {"email": "mate@example.com", "password": "Member-Passw0rd!"}).status_code == 200


def test_staff_invitation_links_stay_short_lived(settings):
    from apps.authentication.services import activation_link, user_from_password_link
    judge = User.objects.create_user("j@example.com", None, role="judge")
    uid, token = re.search(r"uid=([\w-]+)&token=(\S+)", activation_link(judge)).groups()
    assert user_from_password_link(uid, token) == judge
    settings.PASSWORD_RESET_TIMEOUT = -1
    assert user_from_password_link(uid, token) is None
