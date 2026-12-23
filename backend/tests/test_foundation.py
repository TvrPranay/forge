import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView

from permissions.base import HasPlatformPermission
from tasks.system import ping


@pytest.mark.django_db
def test_ready_reports_database_and_redis(client):
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json()["data"]["checks"] == {"database": "ok", "redis": "ok"}
    assert response.json()["meta"]["request_id"] == response["X-Request-ID"]


def test_unknown_route_uses_error_envelope(client, settings):
    settings.DEBUG = False
    response = client.get("/api/v1/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_views_are_private_by_default():
    class Private(APIView):
        def get(self, request):
            return Response({})

    assert Private.as_view()(APIRequestFactory().get("/")).status_code == 403


@pytest.mark.django_db
def test_permission_denies_without_declared_permission():
    user = get_user_model().objects.create_user("a@example.com", "x-Long-pass-123")
    request = APIRequestFactory().get("/")
    request.user = user
    assert not HasPlatformPermission().has_permission(request, object())


@pytest.mark.django_db
def test_email_is_unique_ignoring_case():
    User = get_user_model()
    User.objects.create_user("a@example.com", "x-Long-pass-123")
    with pytest.raises(IntegrityError):
        User.objects.create(email="A@example.com")


def test_ping_task():
    assert ping() == "pong"
