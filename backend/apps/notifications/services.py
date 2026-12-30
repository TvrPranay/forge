"""Creating notifications. The row is the outbox: it commits with the change it describes, and delivery follows."""
import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import Notification

logger = logging.getLogger("forge.notifications")

# Redis priorities: lower numbers leave the queue first, so a broadcast cannot delay a verification email.
URGENT, BULK = 0, 9
FIRST_SWEEP = timedelta(minutes=2)  # time for the normal queue to deliver before the sweep steps in


def notify(user, kind, title, body, action="", key=None, priority=URGENT):
    fields = {"kind": kind, "title": title[:160], "body": body, "action": action, "email_due_at": timezone.now() + FIRST_SWEEP}
    if key:
        note, created = Notification.objects.get_or_create(user=user, dedupe_key=key, defaults=fields)
        if not created:
            return note
    else:
        note = Notification.objects.create(user=user, **fields)
    transaction.on_commit(lambda: enqueue(note.pk, priority))
    return note


def enqueue(note_id, priority=URGENT):
    """Never fails the caller: if the queue is down, the scheduled sweep finds the row later."""
    from .tasks import deliver_notification
    try:
        deliver_notification.apply_async((str(note_id),), priority=priority)
    except Exception:
        logger.exception("Could not queue notification %s; the sweep will retry it", note_id)
