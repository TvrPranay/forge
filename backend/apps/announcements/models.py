from django.db import models

from apps.content.publishing import Publishable


class Announcement(Publishable):
    class Audience(models.TextChoices):
        PARTICIPANTS = "participants", "All participants"
        TEAM_LEADERS = "team_leaders", "Team leaders"
        TEAMS = "teams", "Selected teams"
        JUDGES = "judges", "Judges"

    title = models.CharField(max_length=160)
    body = models.TextField()
    category = models.CharField(max_length=40, blank=True)
    priority = models.CharField(max_length=10, default="normal", choices=[(p, p) for p in ("low", "normal", "high", "urgent")])
    audience = models.CharField(max_length=20, choices=Audience.choices, default=Audience.PARTICIPANTS)
    team_codes = models.CharField(max_length=600, blank=True)  # comma separated, for selected teams
    publish_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
