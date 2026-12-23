"""Staff-only pass verification and check-in."""
from rest_framework import serializers
from rest_framework.response import Response

from apps.audit.services import record
from apps.participants import checkin
from apps.participants.models import Participant

from .staff import Guarded


class Lookup(serializers.Serializer):
    token = serializers.CharField(max_length=64, required=False, allow_blank=True)
    participant_id = serializers.CharField(max_length=24, required=False, allow_blank=True)


class Reason(serializers.Serializer):
    reason = serializers.CharField(min_length=5, max_length=300)


class Desk(Guarded):
    required_permission = "checkin.manage"


class SummaryView(Desk):
    def get(self, request):
        eligible = Participant.objects.filter(team__registration__status="confirmed")
        recent = eligible.exclude(checked_in_at=None).select_related("team", "checked_in_by").order_by("-checked_in_at")[:10]
        return Response({
            "eligible": eligible.count(), "checked_in": eligible.exclude(checked_in_at=None).count(),
            "recent": [{"name": p.full_name, "participant_id": p.public_id, "team": p.team.name, "at": p.checked_in_at,
                        "by": p.checked_in_by.full_name if p.checked_in_by else None} for p in recent],
        })


class LookupView(Desk):
    def post(self, request):
        serializer = Lookup(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if not data.get("token") and not data.get("participant_id"):
            raise serializers.ValidationError({"participant_id": ["Scan a pass or enter a participant ID."]})
        item = checkin.find(data.get("token", ""), data.get("participant_id", "").strip())
        record("checkin.lookup", request, target=item.id, by="qr" if data.get("token") else "id")
        return Response(checkin.describe(item))


class ConfirmView(Desk):
    def post(self, request, pk):
        return Response(checkin.describe(checkin.confirm(request, pk)))


class UndoView(Desk):
    def post(self, request, pk):
        serializer = Reason(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(checkin.describe(checkin.undo(request, pk, serializer.validated_data["reason"])))
