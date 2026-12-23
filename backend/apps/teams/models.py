from django.conf import settings
from django.db import models
from django.db.models.functions import Lower

from apps.authentication.base_models import BaseModel


class Team(BaseModel):
    name = models.CharField(max_length=60)
    code = models.CharField(max_length=20, unique=True, null=True, blank=True)  # issued on confirmation
    leader = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="led_team")
    college = models.CharField(max_length=160, blank=True)
    domain = models.CharField(max_length=80, blank=True)
    interests = models.CharField(max_length=240, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(Lower("name"), name="uq_team_name_ci")]
