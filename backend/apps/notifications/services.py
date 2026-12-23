"""Email through Django's configured backend. Delivery state is recorded truthfully."""
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction

from .models import Notification

logger = logging.getLogger("forge.notifications")


def notify(user, kind, title, body, link="", key=None):
    fields = {"kind": kind, "title": title[:160], "body": body}
    if key:
        note, created = Notification.objects.get_or_create(user=user, dedupe_key=key, defaults=fields)
        if not created:
            return note
    else:
        note = Notification.objects.create(user=user, **fields)
    transaction.on_commit(lambda: _deliver(note, link))
    return note


def _deliver(note, link):
    backend = settings.EMAIL_BACKEND
    if backend.endswith("smtp.EmailBackend") and not settings.EMAIL_HOST:
        status = Notification.Status.NOT_CONFIGURED
        logger.warning("Email not configured; %s not delivered (notification %s)", note.kind, note.id)
    else:
        try:
            send_mail(note.title, f"{note.body}\n\n{link}".strip(), settings.DEFAULT_FROM_EMAIL, [note.user.email])
            status = Notification.Status.LOGGED if "console" in backend else Notification.Status.SENT
        except Exception:
            logger.exception("Email delivery failed (notification %s)", note.id)
            status = Notification.Status.FAILED
    Notification.objects.filter(pk=note.pk).update(email_status=status)
