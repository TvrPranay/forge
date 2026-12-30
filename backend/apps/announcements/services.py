from django.db.models import Q
from django.utils import timezone

from apps.participants.models import Participant

from .audiences import RULES
from .models import Announcement


def live():
    now = timezone.now()
    return (Announcement.objects.filter(status="published")
            .filter(Q(publish_at=None) | Q(publish_at__lte=now))
            .filter(Q(expires_at=None) | Q(expires_at__gt=now)))


def recipients(announcement):
    return RULES[announcement.audience].recipients(announcement)


def visible_to(user):
    membership = Participant.objects.select_related("team__registration").filter(user=user).first()
    return [a for a in live() if RULES[a.audience].includes(a, user, membership)]
