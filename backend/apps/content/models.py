from django.db import models

from apps.authentication.base_models import BaseModel

from .publishing import Publishable


class EventSetting(BaseModel):
    """Every event fact. Only `confirmed` values are ever shown to the public."""

    class Kind(models.TextChoices):
        TEXT = "text"
        INTEGER = "integer"
        BOOLEAN = "boolean"
        DATE = "date"
        URL = "url"

    key = models.SlugField(max_length=60, unique=True)
    label = models.CharField(max_length=120)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.TEXT)
    value = models.TextField(blank=True)
    confirmed = models.BooleanField(default=False)

    class Meta:
        ordering = ["key"]


class Page(Publishable):
    slug = models.SlugField(max_length=60, unique=True)
    title = models.CharField(max_length=120)
    summary = models.CharField(max_length=240, blank=True)
    body = models.TextField(blank=True)  # plain text; "## " starts a sub-heading


class Faq(Publishable):
    class Category(models.TextChoices):
        REGISTRATION = "registration", "Registration"
        EXPERIENCE = "experience", "Event experience"
        TRAVEL = "travel", "Travel and facilities"
        PRIZES = "prizes", "Prizes and recognition"
        RULES = "rules", "Rules and submissions"

    category = models.CharField(max_length=20, choices=Category.choices)
    question = models.CharField(max_length=240)
    answer = models.TextField()


class Experience(Publishable):
    title = models.CharField(max_length=80)
    summary = models.TextField()
    is_guaranteed = models.BooleanField(default=False)  # false: shown as "planned"


class Showcase(Publishable):
    """Confirmed startups and industry representatives."""

    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    logo_url = models.URLField(blank=True)
    website = models.URLField(blank=True)
