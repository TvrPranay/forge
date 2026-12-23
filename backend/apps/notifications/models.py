from django.conf import settings
from django.db import models

from apps.authentication.base_models import BaseModel


class Notification(BaseModel):
    class Status(models.TextChoices):
        QUEUED = "queued"
        SENT = "sent"
        LOGGED = "logged"  # development console only, not delivered
        FAILED = "failed"
        NOT_CONFIGURED = "not_configured"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=40)
    title = models.CharField(max_length=160)
    body = models.TextField()  # never contains links that carry tokens
    email_status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    read_at = models.DateTimeField(null=True, blank=True)
    dedupe_key = models.CharField(max_length=120, null=True, blank=True)  # one delivery per user per event

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "dedupe_key"], name="uq_notification_dedupe")]
