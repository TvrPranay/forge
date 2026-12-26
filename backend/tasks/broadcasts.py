"""Time-based notifications. Safe to run repeatedly: each event reaches a person once."""
from datetime import timedelta

from django.utils import timezone

from apps.announcements.services import live, recipients
from apps.authentication.models import User
from apps.notifications.models import Notification
from apps.notifications.services import BULK, notify
from apps.submissions.models import SubmissionRound

BATCH = 500  # per run, so a large audience cannot exceed the task time limit


def _send(users, key, kind, title, body, left):
    done = Notification.objects.filter(dedupe_key=key).values("user_id")
    for user in users.exclude(pk__in=done)[:left]:
        notify(user, kind, title, body, key=key, priority=BULK)
        left -= 1
    return left


def dispatch():
    left, now = BATCH, timezone.now()
    for item in live():
        if left <= 0:
            break
        left = _send(recipients(item), f"announcement:{item.id}", "announcement", item.title, item.body, left)
    closing = SubmissionRound.objects.filter(published=True, closes_at__gt=now, closes_at__lte=now + timedelta(hours=24))
    for round_ in closing:
        if left <= 0:
            break
        users = (User.objects.filter(is_active=True, participation__team__registration__status="confirmed")
                 .exclude(participation__team__projects__in=round_.projects.exclude(versions=None)))
        when = timezone.localtime(round_.closes_at)
        left = _send(users, f"deadline:{round_.id}:{int(when.timestamp())}", "submission_deadline",
                     f"{round_.name} closes soon", f"Your team has not submitted yet. The deadline is {when:%d %b at %H:%M}.", left)
    return BATCH - left
