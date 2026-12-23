from django.db.models import Q
from django.utils import timezone

from apps.participants.models import Participant

from .models import Announcement


def live():
    now = timezone.now()
    return (Announcement.objects.filter(status="published")
            .filter(Q(publish_at=None) | Q(publish_at__lte=now))
            .filter(Q(expires_at=None) | Q(expires_at__gt=now)))


def visible_to(user):
    if user.role == "judge":
        return list(live().filter(audience="judges"))
    me = Participant.objects.select_related("team__registration").filter(user=user).first()
    if not me or me.team.registration.status != "confirmed":
        return []
    out = []
    for a in live().exclude(audience="judges"):
        codes = {c.strip().upper() for c in a.team_codes.split(",") if c.strip()}
        if a.audience == "participants" or (a.audience == "team_leaders" and me.is_leader) or (
                a.audience == "teams" and (me.team.code or "").upper() in codes):
            out.append(a)
    return out
