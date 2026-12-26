from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.services import record
from apps.authentication import services
from apps.authentication.models import Role, User
from apps.notifications.services import notify
from permissions.base import HasPlatformPermission
from permissions.roles import ALL, NOT_GRANTABLE, capabilities

STAFF_ROLES = [r for r in Role.values if r != Role.PARTICIPANT]


class Guarded(APIView):
    permission_classes = [HasPlatformPermission]


def row(user):
    return {"id": str(user.id), "email": user.email, "full_name": user.full_name, "role": user.role,
            "is_active": user.is_active, "mfa_enabled": user.mfa_enabled, "activated": user.has_usable_password(),
            "extra_permissions": user.extra_permissions, "denied_permissions": user.denied_permissions,
            "permissions": sorted(capabilities(user))}


class InviteSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=120)
    role = serializers.ChoiceField(STAFF_ROLES)


class StaffView(Guarded):
    required_permission = "staff.manage"

    def get(self, request):
        return Response([row(u) for u in User.objects.exclude(role=Role.PARTICIPANT).order_by("email")])

    def post(self, request):
        serializer = InviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if User.objects.filter(email=data["email"].lower()).exists():
            raise serializers.ValidationError({"email": ["That email already has an account."]})
        with transaction.atomic():
            user = User.objects.create_user(data["email"], None, full_name=data["full_name"], role=data["role"],
                                            email_verified_at=timezone.now())
            record("staff.created", request, target=user.id, role=user.role)
            services.send_password_link(user, services.Action.ACTIVATE, "staff_invite", "Your FORGE staff account",
                                        "Set your password, then enrol an authenticator app at first sign-in.")
        return Response(row(user), status=201)


class AccountSerializer(serializers.Serializer):
    role = serializers.ChoiceField(STAFF_ROLES, required=False)
    is_active = serializers.BooleanField(required=False)
    reset_mfa = serializers.BooleanField(required=False)
    revoke_sessions = serializers.BooleanField(required=False)
    resend_invite = serializers.BooleanField(required=False)
    extra_permissions = serializers.ListField(child=serializers.ChoiceField(sorted(ALL - NOT_GRANTABLE)), required=False)
    denied_permissions = serializers.ListField(child=serializers.ChoiceField(sorted(ALL)), required=False)


class AccountView(Guarded):
    """Role, activation and MFA changes. Participants can only be activated or deactivated."""

    @property
    def required_permission(self):
        target = User.objects.filter(pk=self.kwargs["pk"]).values_list("role", flat=True).first()
        return "participants.manage" if target == Role.PARTICIPANT else "staff.manage"

    def patch(self, request, pk):
        serializer = AccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = get_object_or_404(User, pk=pk)
        if user.pk == request.user.pk:
            raise serializers.ValidationError({"detail": ["You cannot change your own access."]})
        if user.role == Role.PARTICIPANT and set(data) - {"is_active", "revoke_sessions"}:
            raise serializers.ValidationError({"role": ["Participant roles cannot be changed."]})
        if "role" in data and data["role"] != user.role:
            record("role.changed", request, target=user.id, before=user.role, after=data["role"])
            user.role = data["role"]
        if "is_active" in data and data["is_active"] != user.is_active:
            user.is_active = data["is_active"]
            record("account.activated" if user.is_active else "account.deactivated", request, target=user.id)
        if data.get("reset_mfa"):
            user.mfa_enabled, user.mfa_secret, user.mfa_recovery = False, "", []
            record("mfa.reset", request, target=user.id)
        for field in ("extra_permissions", "denied_permissions"):
            if field in data and data[field] != getattr(user, field):
                record("permissions.changed", request, target=user.id, list=field, after=", ".join(data[field]))
                setattr(user, field, data[field])
        if data.get("revoke_sessions"):
            record("sessions.revoked", request, target=user.id)
        if data.get("resend_invite") and user.is_active and not user.has_usable_password():
            services.send_password_link(user, services.Action.ACTIVATE, "staff_invite", "Your FORGE staff account",
                                        "Set your password, then enrol an authenticator app at first sign-in.")
        user.session_version += 1  # any access change ends existing sessions
        user.save()
        if user.role != Role.PARTICIPANT:
            notify(user, "security", "Your FORGE staff access was changed",
                   "An administrator changed your access. If you did not expect this, contact a Super Admin.")
        return Response(row(user))


class AuditView(Guarded):
    required_permission = "audit.view"

    def get(self, request):
        entries = AuditLog.objects.select_related("actor")
        if action := request.query_params.get("action"):
            entries = entries.filter(action=action)
        return Response([{"id": e.id, "at": e.created_at, "actor": e.actor.email if e.actor else None, "action": e.action,
                          "target": e.target, "ip": e.ip, "metadata": e.metadata} for e in entries[:200]])
