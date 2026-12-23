from django.db import models

from apps.content.publishing import Publishable


class ScheduleItem(Publishable):
    day = models.DateField()
    starts_at = models.TimeField(null=True, blank=True)
    ends_at = models.TimeField(null=True, blank=True)
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ["day", "starts_at", "order"]
