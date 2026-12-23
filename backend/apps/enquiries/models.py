from django.db import models

from apps.authentication.base_models import BaseModel


class Enquiry(BaseModel):
    class Kind(models.TextChoices):
        SPONSORSHIP = "sponsorship"
        STALL = "stall"
        GENERAL = "general"

    class Status(models.TextChoices):
        NEW = "new"
        IN_PROGRESS = "in_progress"
        CLOSED = "closed"

    kind = models.CharField(max_length=20, choices=Kind.choices)
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=16, blank=True)
    organisation = models.CharField(max_length=160, blank=True)
    message = models.TextField(max_length=4000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW)

    class Meta:
        ordering = ["-created_at"]
