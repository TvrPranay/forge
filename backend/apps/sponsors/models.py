from django.db import models

from apps.content.publishing import Publishable


class Sponsor(Publishable):
    class Tier(models.TextChoices):
        TITLE = "title", "Title sponsor"
        CO_POWERED = "co_powered", "Co-powered sponsor"
        TECHNOLOGY = "technology", "Technology partner"
        ASSOCIATE = "associate", "Associate partner"
        COMMUNITY = "community", "Community partner"
        MEDIA = "media", "Media partner"

    name = models.CharField(max_length=120)
    tier = models.CharField(max_length=20, choices=Tier.choices)
    logo_url = models.URLField(blank=True)
    website = models.URLField(blank=True)
    description = models.TextField(blank=True)
