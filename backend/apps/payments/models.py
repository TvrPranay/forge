from django.db import models

from apps.authentication.base_models import BaseModel


class Payment(BaseModel):
    """Financial record: never deleted."""

    class Status(models.TextChoices):
        PENDING = "pending"
        SUCCESSFUL = "successful"
        FAILED = "failed"
        CANCELLED = "cancelled"
        REFUNDED = "refunded"

    registration = models.ForeignKey("registrations.Registration", on_delete=models.PROTECT, related_name="payments")
    order_id = models.CharField(max_length=64, unique=True)
    payment_id = models.CharField(max_length=64, unique=True, null=True, blank=True)
    amount_paise = models.PositiveIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    receipt_number = models.CharField(max_length=32, unique=True, null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


class WebhookEvent(models.Model):
    event_id = models.CharField(max_length=80, primary_key=True)
    received_at = models.DateTimeField(auto_now_add=True)
