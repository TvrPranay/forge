from django.conf import settings
from django.db import models

from apps.authentication.base_models import BaseModel


class Ticket(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tickets")
    subject = models.CharField(max_length=160)
    message = models.TextField(max_length=4000)
    reply = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=[("open", "Open"), ("closed", "Closed")], default="open")

    class Meta:
        ordering = ["-created_at"]
