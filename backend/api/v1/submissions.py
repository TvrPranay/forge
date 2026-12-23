"""Participant workspace and the one download path for private files."""
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.announcements.services import visible_to
from apps.audit.services import record
from apps.participants.models import Participant
from apps.submissions import files as storage
from apps.submissions import services
from apps.submissions.models import FIELDS, FILE_KINDS, Project, ProjectFile, SubmissionRound
from permissions.base import IsParticipant, staff_session_ok
from permissions.roles import capabilities


def file_row(f):
    return {"id": str(f.id), "kind": f.kind, "name": f.name, "size": f.size, "uploaded_at": f.created_at}


def version_row(v):
    return {"number": v.number, "status": v.status, "at": v.created_at, "by": v.submitted_by.full_name,
            "data": v.data, "files": v.files}


def round_row(r):
    return {"id": str(r.id), "name": r.name, "description": r.description, "opens_at": r.opens_at, "closes_at": r.closes_at,
            "window": services.window(r), "required_fields": r.required_fields, "required_files": r.required_files,
            "allowed_types": r.allowed_types or list(storage.TYPES), "max_file_mb": r.max_file_mb}


def project_row(p):
    return {"id": str(p.id), "state": p.state, "data": p.data, "feedback": p.feedback, "resubmit_until": p.resubmit_until,
            "revision": p.revision, "updated_at": p.updated_at,
            "files": [file_row(f) for f in services.live_files(p)],
            "versions": [version_row(v) for v in p.versions.select_related("submitted_by")]}


class WorkspaceView(APIView):
    permission_classes = [IsParticipant]

    def get(self, request):
        me = services.membership(request.user)
        rounds = list(SubmissionRound.objects.filter(published=True))
        wanted = request.query_params.get("round")
        # Default to the open round, else the next upcoming, else the latest.
        current = (next((r for r in rounds if str(r.id) == wanted), None)
                   or next((r for r in rounds if services.window(r) == "open"), None)
                   or next((r for r in rounds if services.window(r) == "upcoming"), None)
                   or (rounds[-1] if rounds else None))
        project = Project.objects.filter(team=me.team, round=current).first() if current else None
        return Response({
            "team": {"name": me.team.name, "code": me.team.code},
            "server_time": timezone.now(),
            "rounds": [{"id": str(r.id), "name": r.name, "window": services.window(r)} for r in rounds],
            "round": round_row(current) if current else None,
            "project": project_row(project) if project else None,
            "lock_reason": services.lock_reason(project, current) if current else None,
            "announcements": [{"id": str(a.id), "title": a.title, "body": a.body} for a in visible_to(request.user)[:5]],
        })


class DraftSerializer(serializers.Serializer):
    round = serializers.UUIDField()
    revision = serializers.IntegerField(required=False)
    data = serializers.DictField()


class ProjectView(APIView):
    permission_classes = [IsParticipant]

    def put(self, request):
        s = DraftSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        unknown = set(d["data"]) - set(FIELDS)
        if unknown:
            raise ValidationError({"data": [f"Unknown fields: {', '.join(sorted(unknown))}"]})
        return Response(project_row(services.save_draft(request.user, d["round"], d["data"], d.get("revision"))))


class RoundSerializer(serializers.Serializer):
    round = serializers.UUIDField()


class SubmitView(APIView):
    permission_classes = [IsParticipant]

    def post(self, request):
        s = RoundSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        version = services.submit(request.user, s.validated_data["round"])
        return Response(version_row(version), status=201)


class UploadSerializer(serializers.Serializer):
    round = serializers.UUIDField()
    kind = serializers.ChoiceField(FILE_KINDS)
    file = serializers.FileField(max_length=300, allow_empty_file=True)


class FilesView(APIView):
    permission_classes = [IsParticipant]
    parser_classes = [MultiPartParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "upload"

    def post(self, request):
        s = UploadSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        return Response(file_row(services.add_file(request.user, d["round"], d["kind"], d["file"])), status=201)


class FileView(APIView):
    """Team members, submission staff and assigned judges only. Always sent as an attachment."""

    def get(self, request, pk):
        item = get_object_or_404(ProjectFile.objects.select_related("project"), pk=pk)
        if not may_download(request, item):
            raise NotFound()
        record("submission.file_downloaded", request, target=item.id)
        return send_file(item)

    def delete(self, request, pk):
        if "participant.portal" not in capabilities(request.user):
            raise PermissionDenied()
        services.remove_file(request.user, pk)
        return Response(status=204)


def may_download(request, item):
    user = request.user
    if not user.is_staff_member:
        return Participant.objects.filter(user=user, team_id=item.project.team_id).exists()
    if not staff_session_ok(request):
        return False
    submitted = any(str(item.pk) in {f["id"] for f in v.files} for v in item.project.versions.all())
    if not submitted:
        return False
    if "submissions.view" in capabilities(user):
        return True
    from apps.evaluation.models import Assignment
    return Assignment.objects.filter(judge=user, project_id=item.project_id).exists()


def send_file(item):
    path = storage.private_path(item.stored_name)
    if not path.is_file():
        raise NotFound("The stored file is missing.")
    response = FileResponse(open(path, "rb"), as_attachment=True, filename=item.name, content_type="application/octet-stream")
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response
