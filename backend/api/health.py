import logging

from django.core.cache import cache
from django.db import connection
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger("forge.health")


def check_database():
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()


def check_redis():
    cache.set("health:ping", "1", 5)
    if cache.get("health:ping") != "1":
        raise RuntimeError("Redis read-back failed")


class _PublicView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = []


class LiveView(_PublicView):
    def get(self, request):
        return Response({"status": "ok", "checks": {}})


class ReadyView(_PublicView):
    def get(self, request):
        checks = {}
        for name, check in (("database", check_database), ("redis", check_redis)):
            try:
                check()
                checks[name] = "ok"
            except Exception:
                logger.exception("Health check failed: %s", name)
                checks[name] = "failed"
        healthy = all(v == "ok" for v in checks.values())
        # A degraded result is still a valid report; 503 tells orchestrators to wait.
        return Response({"status": "ok" if healthy else "degraded", "checks": checks}, status=200 if healthy else 503)
