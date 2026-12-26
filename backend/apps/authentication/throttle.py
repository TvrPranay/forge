"""Failed-attempt lockout, shared across workers through the cache."""
import hashlib

from django.core.cache import cache
from rest_framework.exceptions import Throttled

WINDOW = 15 * 60
LIMITS = {"account": 5, "ip": 100}  # many honest people can share one address at a college or venue


def _keys(scope, identifier, ip):
    digest = hashlib.sha256(identifier.lower().encode()).hexdigest()
    return [("account", f"fail:{scope}:a:{digest}"), ("ip", f"fail:{scope}:i:{ip}")]


def check(scope, identifier, ip):
    for kind, key in _keys(scope, identifier, ip):
        if cache.get(key, 0) >= LIMITS[kind]:
            raise Throttled(wait=WINDOW, detail="Too many attempts. Try again later.")


def fail(scope, identifier, ip):
    for _, key in _keys(scope, identifier, ip):
        cache.add(key, 0, WINDOW)
        cache.incr(key)


def clear(scope, identifier, ip):
    cache.delete(_keys(scope, identifier, ip)[0][1])
