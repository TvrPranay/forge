"""Sending notification emails from the worker, with retries. Delivery state is recorded truthfully."""
import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .links import build_link
from .models import Notification
from .services import BULK, enqueue

logger = logging.getLogger("forge.notifications")

LEASE = timedelta(minutes=10)  # longer than a task may run, so a crashed worker's email is picked up again
BACKOFF = [timedelta(minutes=m) for m in (1, 5, 15, 60)]
MAX_ATTEMPTS = len(BACKOFF) + 1
SWEEP_LIMIT = 500
BACKLOG_ALARM = timedelta(minutes=30)


def _claim(note_id):
    """Only one worker gets an email, however many times its task is queued."""
    now = timezone.now()
    with transaction.atomic():
        note = (Notification.objects.select_for_update(skip_locked=True, of=("self",)).select_related("user")
                .filter(pk=note_id, email_due_at__isnull=False)
                .filter(Q(email_attempts=0) | Q(email_due_at__lte=now)).first())
        if note:
            note.email_attempts += 1
            note.email_due_at = now + LEASE
            note.save(update_fields=["email_attempts", "email_due_at", "updated_at"])
    return note


def _finish(note, status, due=None):
    Notification.objects.filter(pk=note.pk).update(email_status=status, email_due_at=due, updated_at=timezone.now())


def deliver(note_id):
    note = _claim(note_id)
    if not note:
        return
    backend = settings.EMAIL_BACKEND
    if backend.endswith("smtp.EmailBackend") and not settings.EMAIL_HOST:
        logger.warning("Email not configured; %s not delivered (notification %s)", note.kind, note.pk)
        return _finish(note, Notification.Status.NOT_CONFIGURED)
    try:
        text = f"{note.body}\n\n{build_link(note.user, note.action)}".strip()
        send_mail(note.title, text, settings.DEFAULT_FROM_EMAIL, [note.user.email])
    except Exception:
        final = note.email_attempts >= MAX_ATTEMPTS
        logger.exception("Email delivery failed (notification %s, attempt %s%s)", note.pk, note.email_attempts,
                         ", giving up" if final else "")
        return _finish(note, Notification.Status.FAILED,
                       None if final else timezone.now() + BACKOFF[note.email_attempts - 1])
    _finish(note, Notification.Status.LOGGED if "console" in backend else Notification.Status.SENT)


def sweep():
    """Queue every email that is due: failed ones after their wait, and any whose task was lost."""
    overdue = Notification.objects.filter(email_attempts=0, email_due_at__lte=timezone.now() - BACKLOG_ALARM).count()
    if overdue:
        logger.error("Email backlog: %s messages waiting over %s. Is the worker running and large enough?", overdue, BACKLOG_ALARM)
    due = list(Notification.objects.filter(email_due_at__lte=timezone.now()).order_by("email_due_at")
               .values_list("pk", flat=True)[:SWEEP_LIMIT])
    for note_id in due:
        enqueue(note_id, BULK)
    return len(due)
