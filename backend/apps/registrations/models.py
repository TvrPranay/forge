from django.db import models

from apps.authentication.base_models import BaseModel


class Registration(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft"
        PAYMENT_PENDING = "payment_pending"
        CONFIRMED = "confirmed"
        CANCELLED = "cancelled"

    team = models.OneToOneField("teams.Team", on_delete=models.CASCADE, related_name="registration")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True)
    reference = models.CharField(max_length=24, unique=True, null=True, blank=True)
    fee_paise = models.PositiveIntegerField(default=0)  # snapshot at checkout
    amount_paise = models.PositiveIntegerField(default=0)
    confirmed_at = models.DateTimeField(null=True, blank=True)


class Counter(models.Model):
    """Row-locked sequence for human-readable team numbers."""

    name = models.CharField(max_length=20, primary_key=True)
    value = models.PositiveIntegerField(default=100)
