from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response

from apps.announcements.services import visible_to
from apps.audit.services import record
from apps.content.services import settings_map
from apps.notifications.services import notify
from apps.participants import checkin
from apps.participants.models import Participant
from apps.payments.models import Payment
from apps.schedules.models import ScheduleItem
from apps.support.models import Ticket

from .registration import Participant as Base


def mine(user):
    return Participant.objects.select_related("team", "team__registration").filter(user=user).first()


class DashboardView(Base):
    def get(self, request):
        me = mine(request.user)
        team = me.team if me else None
        registration = team.registration if team else None
        confirmed = bool(registration and registration.status == "confirmed")
        payment = Payment.objects.filter(registration=registration).first() if registration else None
        now = timezone.localtime()
        upcoming = ScheduleItem.objects.filter(status="published", day__gte=now.date())[:6]
        return Response({
            "name": request.user.full_name,
            "registration": registration.status if registration else None,
            "payment": payment.status if payment else None,
            "is_leader": bool(me and me.is_leader),
            "team": None if not team else {
                "name": team.name, "code": team.code,
                # Teammates see names only; contact details stay with the leader.
                "members": [{"id": str(m.id), "full_name": m.full_name, "is_leader": m.is_leader, "public_id": m.public_id,
                             "college": m.college, "course": m.course, "year": m.year,
                             "email": m.email if me.is_leader or m.pk == me.pk else None}
                            for m in team.members.all()],
            },
            "pass_issued": bool(confirmed and me.qr_token),
            "event_start": settings_map().get("start_date"),
            "announcements": [{"id": str(a.id), "title": a.title, "body": a.body, "created_at": a.created_at} for a in visible_to(request.user)[:10]],
            "schedule": list(upcoming.values("id", "day", "starts_at", "ends_at", "title", "location")),
            "notifications": list(request.user.notifications.values("id", "title", "body", "created_at", "read_at")[:20]),
        })


class MemberSerializer(serializers.Serializer):
    college = serializers.CharField(max_length=160, required=False)
    course = serializers.CharField(max_length=120, required=False)
    year = serializers.CharField(max_length=20, required=False)


class MemberView(Base):
    """A leader may correct study details. Names, emails and credentials are not editable here."""

    def patch(self, request, pk):
        me = mine(request.user)
        member = me and me.is_leader and Participant.objects.filter(pk=pk, team=me.team).first()
        if not member:
            return Response({"error": {"code": "permission_denied", "message": "Only your team leader can do that."}}, status=403)
        serializer = MemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for key, value in serializer.validated_data.items():
            setattr(member, key, value)
        member.save()
        if member.user_id and member.pk != me.pk:
            notify(member.user, "team_update", "Your study details were updated", "Your team leader updated your college or course details.")
        record("team.member_updated", request, target=member.id)
        return Response({"message": "Saved."})


class PassView(Base):
    def get(self, request):
        me = mine(request.user)
        if not me or me.team.registration.status != "confirmed" or not me.qr_token:
            return Response({"pass": None})
        members = list(me.team.members.all())
        data = settings_map()
        return Response({"pass": {
            "name": me.full_name, "participant_id": me.public_id, "team": me.team.name, "team_code": me.team.code,
            "registration": me.team.registration.reference, "role": "Team leader" if me.is_leader else "Team member",
            "position": next(i for i, m in enumerate(members, 1) if m.pk == me.pk), "size": len(members),
            "college": me.college, "course": me.course, "qr_image": checkin.qr_data_url(me.qr_token), "checked_in_at": me.checked_in_at,
            "start_date": data.get("start_date"), "end_date": data.get("end_date"),
        }})


class NotificationsReadView(Base):
    def post(self, request):
        request.user.notifications.filter(read_at=None).update(read_at=timezone.now())
        return Response(status=204)


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ["id", "subject", "message", "reply", "status", "created_at"]
        read_only_fields = ["id", "reply", "status", "created_at"]


class TicketsView(Base):
    def get(self, request):
        return Response(TicketSerializer(request.user.tickets.all()[:50], many=True).data)

    def post(self, request):
        serializer = TicketSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if request.user.tickets.filter(status="open").count() >= 10:
            raise serializers.ValidationError({"form": ["You already have 10 open requests."]})
        serializer.save(user=request.user)
        return Response(serializer.data, status=201)
