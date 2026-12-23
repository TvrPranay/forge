from django.db import models

from apps.content.publishing import Publishable


class Album(Publishable):
    title = models.CharField(max_length=120)
    event = models.CharField(max_length=120, blank=True)
    year = models.PositiveIntegerField()


class Media(Publishable):
    class Kind(models.TextChoices):
        PHOTO = "photo"
        VIDEO = "video"

    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name="items")
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.PHOTO)
    url = models.URLField()
    thumbnail_url = models.URLField(blank=True)
    caption = models.CharField(max_length=240, blank=True)
    category = models.CharField(max_length=60, blank=True)
    featured = models.BooleanField(default=False)
