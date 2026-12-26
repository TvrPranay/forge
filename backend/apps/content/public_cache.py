"""Short-lived copy of the public site content, so a burst of visitors does not become a burst of queries."""
import logging

from django.core.cache import cache
from django.db import transaction
from django.db.models.signals import post_delete, post_save

logger = logging.getLogger("forge.content")
KEY = "public:site:v1"  # raise the version when the shape of the data changes
TTL = 60  # also the longest a bulk update that sends no signal can stay hidden


def get_or_build(build):
    """The site must stay up without Redis, so a cache failure only costs speed."""
    try:
        data = cache.get(KEY)
    except Exception:
        logger.exception("Site cache is not readable")
        return build()
    if data is None:
        data = build()
        try:
            cache.set(KEY, data, TTL)
        except Exception:
            logger.exception("Site cache is not writable")
    return data


def _drop():
    try:
        cache.delete(KEY)
    except Exception:
        logger.exception("Could not clear the site cache")


def _changed(**kwargs):
    transaction.on_commit(_drop)


def connect(*models):
    for model in models:
        for signal in (post_save, post_delete):
            signal.connect(_changed, sender=model, dispatch_uid=f"public-site:{model._meta.label}")
