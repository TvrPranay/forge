"""Time-based notifications. Safe to run repeatedly: each event reaches a person once."""
from datetime import timedelta

from django.utils import timezone

from apps.announcements.services import live
from apps.authentication.models import Role, User
from apps.submissions.models import SubmissionRound

from .models import Notification
from .services import notify

BATCH = 100  # per run, so a large audience cannot exceed the task time limit


def _recipients(announcement):
    if announcement.audience == "judges":
        return User.objects.filter(role=Role.JUDGE, is_active=True)
    users = User.objects.filter(is_active=True, participation__team__registration__status="confirmed")
    if announcement.audience == "team_leaders":
        return users.filter(participation__is_leader=True)
    if announcement.audience == "teams":
        codes = [c.strip().upper() for c in announcement.team_codes.split(",") if c.strip()]
        return users.filter(participation__team__code__in=codes)
    return users


def _send(users, key, kind, title, body, left):
    done = Notification.objects.filter(dedupe_key=key).values("user_id")
    for user in users.exclude(pk__in=done)[:left]:
        notify(user, kind, title, body, key=key)
        left -= 1
    return left


def dispatch():
    left, now = BATCH, timezone.now()
    for item in live():
        if left <= 0:
            break
        left = _send(_recipients(item), f"announcement:{item.id}", "announcement", item.title, item.body, left)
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
