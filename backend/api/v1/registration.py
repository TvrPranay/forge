import json

from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.payments.models import Payment, WebhookEvent
from apps.registrations import services
from apps.teams.models import Team
from integrations import razorpay
from permissions.base import IsParticipant

from .auth import PHONE


class Person(serializers.Serializer):
    full_name = serializers.CharField(max_length=120)
    phone = serializers.RegexField(PHONE)
    college = serializers.CharField(max_length=160)
    course = serializers.CharField(max_length=120)
    year = serializers.CharField(max_length=20)


class Member(Person):
    email = serializers.EmailField()


class Draft(serializers.Serializer):
    name = serializers.CharField(max_length=60, min_length=2)
    college = serializers.CharField(max_length=160)
    domain = serializers.CharField(max_length=80, required=False, allow_blank=True)
    interests = serializers.CharField(max_length=240, required=False, allow_blank=True)
    leader = Person()
    members = Member(many=True, required=False, max_length=10)


class Participant(APIView):
    permission_classes = [IsParticipant]


def state(user):
    data = services.settings_map()
    team = services.team_for(user)
    registration = team.registration if team else None
    return {
        "open": bool(data.get("registration_open")), "fee_inr": data.get("fee_inr"),
        "team_min": data.get("team_min"), "team_max": data.get("team_max"),
        "payments_available": razorpay.configured(),
        "status": registration.status if registration else None,
        "is_leader": not team or team.leader_id == user.id,
        "team": None if not team else {
            "name": team.name, "code": team.code, "college": team.college, "domain": team.domain, "interests": team.interests,
            "members": [{"full_name": m.full_name, "email": m.email, "phone": m.phone, "college": m.college,
                         "course": m.course, "year": m.year, "is_leader": m.is_leader}
                        for m in team.members.all()] if team.leader_id == user.id else [],
        },
        "quote": services.quote(team) if team else None,
    }


class DraftView(Participant):
    def get(self, request):
        return Response(state(request.user))

    def put(self, request):
        serializer = Draft(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.save_draft(request.user, serializer.validated_data)
        return Response(state(request.user))

    def delete(self, request):
        services.discard_draft(request.user)
        return Response(state(request.user))


class CheckoutView(Participant):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "checkout"

    def post(self, request):
        payment = services.checkout(request.user)
        return Response({"order_id": payment.order_id, "amount_paise": payment.amount_paise, "currency": "INR",
                         "key_id": settings.RAZORPAY_KEY_ID, "name": request.user.full_name,
                         "email": request.user.email, "phone": request.user.phone})


class VerifySerializer(serializers.Serializer):
    order_id = serializers.CharField(max_length=64)
    payment_id = serializers.RegexField(r"^[A-Za-z0-9_]{5,64}$")
    signature = serializers.CharField(max_length=128)


class VerifyView(Participant):
    """The browser's success callback is a hint; the signature and the gateway decide."""

    def post(self, request):
        serializer = VerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        payment = get_object_or_404(Payment, order_id=d["order_id"], registration__team__leader=request.user)
        if not razorpay.valid_signature(f"{payment.order_id}|{d['payment_id']}".encode(), d["signature"], settings.RAZORPAY_KEY_SECRET):
            raise serializers.ValidationError({"form": ["Payment could not be verified."]})
        remote = razorpay.fetch_payment(d["payment_id"])
        if remote.get("order_id") != payment.order_id or remote.get("status") != "captured":
            return Response({"status": "pending"}, status=202)
        services.confirm_payment(payment.order_id, d["payment_id"], remote.get("amount"))
        return Response({"status": "confirmed"})


@method_decorator(csrf_exempt, name="dispatch")
class WebhookView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]  # authenticated by HMAC signature
    throttle_classes = []

    def post(self, request):
        raw = request.body
        if not razorpay.valid_signature(raw, request.headers.get("X-Razorpay-Signature", ""), settings.RAZORPAY_WEBHOOK_SECRET):
            return Response({"error": {"code": "invalid_signature", "message": "Invalid signature."}}, status=400)
        try:
            body = json.loads(raw)
            event = body["event"]
            entity = body["payload"]["refund" if event.startswith("refund.") else "payment"]["entity"]
        except (ValueError, KeyError, TypeError):
            return Response({"error": {"code": "invalid_payload", "message": "Invalid payload."}}, status=400)
        event_id = request.headers.get("X-Razorpay-Event-Id") or f"{event}:{entity.get('id')}"
        with transaction.atomic():  # a failure rolls the marker back so the gateway retries
            _, fresh = WebhookEvent.objects.get_or_create(event_id=event_id[:80])
            if fresh:
                known = Payment.objects.filter(order_id=entity.get("order_id")).exists()
                if event == "payment.captured" and known:
                    services.confirm_payment(entity["order_id"], entity["id"], entity["amount"])
                elif event == "payment.failed" and known:
                    services.mark_failed(entity["order_id"])
                elif event == "refund.processed":
                    payment = Payment.objects.filter(payment_id=entity.get("payment_id")).first()
                    if payment and entity.get("amount") == payment.amount_paise:
                        services.mark_refunded(entity["payment_id"])
        return Response({"received": True})


class ReceiptView(Participant):
    def get(self, request):
        team = Team.objects.filter(members__user=request.user).first()
        payment = team and Payment.objects.filter(registration__team=team, status__in=["successful", "refunded"],
                                                  registration__status__in=["confirmed", "cancelled"]).first()
        if not payment:
            return Response({"receipt": None})
        return Response({"receipt": {"number": payment.receipt_number, "status": payment.status, "amount_paise": payment.amount_paise,
                                     "paid_at": payment.paid_at, "reference": payment.registration.reference,
                                     "team": team.name, "team_code": team.code, "transaction": payment.payment_id,
                                     "participants": team.members.count(), "fee_paise": payment.registration.fee_paise}})
