"""Public images and video for sponsors, gallery and startups."""
from pathlib import Path

from django.conf import settings
from django.http import FileResponse
from rest_framework import permissions, serializers
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import record
from apps.submissions import files as storage
from permissions.base import staff_session_ok
from permissions.roles import capabilities

ALLOWED = ["png", "jpg", "jpeg", "webp", "mp4", "webm"]


class FileSerializer(serializers.Serializer):
    file = serializers.FileField(max_length=300, allow_empty_file=True)


class UploadView(APIView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        user = request.user
        if not (user.is_authenticated and staff_session_ok(request)
                and {"gallery.manage", "sponsors.manage", "content.manage"} & capabilities(user)):
            raise PermissionDenied()
        serializer = FileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        meta = storage.store(serializer.validated_data["file"], settings.PUBLIC_MEDIA_ROOT, ALLOWED, 100)
        record("media.uploaded", request, target=meta["stored_name"], size=meta["size"])
        return Response({"url": f"{settings.FRONTEND_URL}/api/v1/public/media/{meta['stored_name']}"}, status=201)


class PublicMediaView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = []

    def get(self, request, name):
        path = Path(settings.PUBLIC_MEDIA_ROOT) / Path(name).name
        ext = storage.extension(path.name)
        if ext not in ALLOWED or not path.is_file():
            raise NotFound()
        response = FileResponse(open(path, "rb"), content_type=storage.TYPES[ext])
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "public, max-age=86400"
        return response
