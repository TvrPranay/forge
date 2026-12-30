from django.conf import settings
from django.db import models

from common.models import BaseModel


class Notification(BaseModel):
    class Status(models.TextChoices):
        QUEUED = "queued"
        SENT = "sent"
        LOGGED = "logged"  # development console only, not delivered
        FAILED = "failed"
        NOT_CONFIGURED = "not_configured"

    class Action(models.TextChoices):
        """Which link the email carries. The link itself is built when the email is sent and never stored."""

        NONE = ""
        PORTAL = "portal"
        VERIFY_EMAIL = "verify_email"
        ACTIVATE = "activate"
        RESET_PASSWORD = "reset_password"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=40)
    title = models.CharField(max_length=160)
    body = models.TextField()  # never contains links that carry tokens
    email_status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED)
    action = models.CharField(max_length=20, choices=Action.choices, blank=True, default=Action.NONE)
    email_attempts = models.PositiveSmallIntegerField(default=0)
    # When the email may next be (re)tried. Empty once it is finished, whatever the outcome.
    email_due_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    dedupe_key = models.CharField(max_length=120, null=True, blank=True)  # one delivery per user per event

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "dedupe_key"], name="uq_notification_dedupe")]
        indexes = [models.Index(fields=["email_due_at"], name="ix_notification_due",
                                condition=models.Q(email_due_at__isnull=False))]
