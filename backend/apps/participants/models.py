from django.conf import settings
from django.db import models

from common.models import BaseModel


class Participant(BaseModel):
    team = models.ForeignKey("teams.Team", on_delete=models.CASCADE, related_name="members")
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="participation")
    full_name = models.CharField(max_length=120)
    email = models.EmailField(db_index=True)
    phone = models.CharField(max_length=16)
    college = models.CharField(max_length=160, blank=True)
    course = models.CharField(max_length=120, blank=True)
    year = models.CharField(max_length=20, blank=True)
    is_leader = models.BooleanField(default=False)
    # Set only once the registration is paid for.
    public_id = models.CharField(max_length=24, unique=True, null=True, blank=True)
    qr_token = models.CharField(max_length=64, unique=True, null=True, blank=True)

    checked_in_at = models.DateTimeField(null=True, blank=True, db_index=True)
    checked_in_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["-is_leader", "created_at"]
        constraints = [models.UniqueConstraint(fields=["team", "email"], name="uq_participant_team_email"),
                       models.UniqueConstraint(fields=["team"], condition=models.Q(is_leader=True), name="uq_team_one_leader")]
