import time

from django.contrib.auth import login, logout
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import exceptions, permissions, serializers
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from common.net import client_ip
from apps.audit.models import AuditLog
from apps.audit.services import record
from apps.authentication import email_otp, services, throttle, totp
from apps.authentication.models import EmailChallenge, Role, User
from apps.notifications.services import notify
from permissions.roles import capabilities

PHONE = r"^\+?[0-9]{10,15}$"
_DUMMY_HASH = make_password("timing-equaliser-not-a-real-password")


def profile(user, request):
    return {"id": str(user.id), "email": user.email, "full_name": user.full_name, "phone": user.phone,
            "role": user.role, "capabilities": sorted(capabilities(user)),
            "mfa": request.session.get("mfa") is True}


def check_new_password(password, user=None, minimum=10):
    try:
        if len(password) < minimum:
            raise DjangoValidationError(f"Use at least {minimum} characters.")
        validate_password(password, user)
    except DjangoValidationError as error:
        raise serializers.ValidationError({"password": error.messages}) from None


@method_decorator(csrf_protect, name="dispatch")
class PublicView(APIView):
    """Unauthenticated endpoints still require a CSRF token."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def data(self, serializer_class):
        serializer = serializer_class(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data


class CsrfView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = []

    def get(self, request):
        return Response({"csrf_token": get_token(request)})


class SignupSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=120)
    email = serializers.EmailField()
    phone = serializers.RegexField(PHONE)
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    accept_terms = serializers.BooleanField()

    def validate_accept_terms(self, value):
        if not value:
            raise serializers.ValidationError("Accept the terms to continue.")
        return value


class SignupView(PublicView):
    def post(self, request):
        data = self.data(SignupSerializer)
        email = data["email"].lower()
        check_new_password(data["password"], User(email=email, full_name=data["full_name"]))
        with transaction.atomic():
            existing = User.objects.filter(email=email).first()
            if existing:
                # Same response either way, so sign-up cannot be used to discover accounts.
                if existing.is_active and not existing.is_staff_member and not existing.has_usable_password():
                    services.send_activation(existing)
                elif existing.is_active and not existing.is_staff_member:
                    services.send_password_link(existing, kind="account_exists", title="You already have a FORGE account",
                                                body="Someone tried to sign up with your email. Use this link to reset your password.")
            else:
                user = User.objects.create_user(email, data["password"], full_name=data["full_name"], phone=data["phone"])
                record("account.created", request, actor=user, target=user.id)
                services.send_verification(user)
        return Response({"message": "Check your email to verify your account."}, status=202)


class TokenSerializer(serializers.Serializer):
    token = serializers.CharField()


class VerifyEmailView(PublicView):
    def post(self, request):
        user = services.user_from_verification(self.data(TokenSerializer)["token"])
        if not user:
            raise serializers.ValidationError({"token": ["This link is invalid or has expired."]})
        if not user.email_verified_at:
            user.email_verified_at = timezone.now()
            user.save(update_fields=["email_verified_at", "updated_at"])
            record("account.email_verified", request, actor=user, target=user.id)
        return Response({"message": "Email verified. You can sign in."})


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResendVerificationView(PublicView):
    def post(self, request):
        user = User.objects.filter(email=self.data(EmailSerializer)["email"].lower(), is_active=True, email_verified_at=None).first()
        if user:
            services.send_verification(user)
        return Response({"message": "If that account needs verification, a link has been sent."}, status=202)


class CredentialsSerializer(EmailSerializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    remember = serializers.BooleanField(default=False)


def authenticate_password(request, data, staff):
    email, ip = data["email"].lower(), client_ip(request)
    scope = "staff" if staff else "participant"
    throttle.check(scope, email, ip)
    user = User.objects.filter(email=email).first()
    ok = user.check_password(data["password"]) if user else check_password(data["password"], _DUMMY_HASH) and False
    if not (ok and user.is_active and user.is_staff_member == staff):
        throttle.fail(scope, email, ip)
        record("auth.login_failed", request, actor=None, target=user.id if user else "", portal=scope)
        try:
            throttle.check(scope, email, ip)
        except exceptions.Throttled:
            record("auth.locked_out", request, actor=None, target=user.id if user else "", portal=scope)
        raise exceptions.AuthenticationFailed("Email or password is incorrect.", code="invalid_credentials")
    throttle.clear(scope, email, ip)
    return user


def open_session(request, user, mfa=False, remember=True):
    login(request, user)  # rotates the session key and CSRF token
    request.session["mfa"] = mfa
    request.session["started"] = request.session["seen"] = time.time()
    if not remember:
        request.session.set_expiry(0)
    record("auth.login", request, actor=user, target=user.id)


class LoginView(PublicView):
    def post(self, request):
        data = self.data(CredentialsSerializer)
        user = authenticate_password(request, data, staff=False)
        if not user.email_verified_at:
            services.send_verification(user)
            raise exceptions.PermissionDenied("Verify your email first. We have sent a new link.", code="email_not_verified")
        open_session(request, user, remember=data["remember"])
        return Response(profile(user, request))


class StaffLoginView(PublicView):
    """Step one. No session is authenticated until MFA succeeds."""

    def post(self, request):
        user = authenticate_password(request, self.data(CredentialsSerializer), staff=True)
        logout(request)
        request.session["pending"] = {"id": str(user.id), "at": time.time(), "v": user.session_version}
        return Response({"mfa": "required" if user.mfa_enabled else "enrol"})


def pending_user(request):
    pending = request.session.get("pending")
    if pending and time.time() - pending["at"] < 600:
        user = User.objects.filter(pk=pending["id"], is_active=True, session_version=pending["v"]).first()
        if user and user.is_staff_member:
            return user
    raise exceptions.NotAuthenticated("Sign in again.")


class MfaEnrolView(PublicView):
    def post(self, request):
        user = pending_user(request)
        if user.mfa_enabled:
            raise exceptions.PermissionDenied("MFA is already set up.")
        secret = totp.new_secret()
        request.session["enrol_secret"] = totp.encrypt(secret)
        return Response({"secret": secret, "otpauth_uri": totp.otpauth_uri(secret, user.email)})


class CodeSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=20)


class MfaVerifyView(PublicView):
    def post(self, request):
        user = pending_user(request)
        code = self.data(CodeSerializer)["code"].strip().replace(" ", "")
        ip = client_ip(request)
        throttle.check("mfa", user.email, ip)
        recovery_codes = None
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=user.pk)
            if user.mfa_enabled:
                step = totp.matching_step(totp.decrypt(user.mfa_secret), code, after=user.mfa_last_step)
                used = None if step else next((h for h in user.mfa_recovery if check_password(code, h)), None)
                if step:
                    user.mfa_last_step = step
                elif used:
                    user.mfa_recovery = [h for h in user.mfa_recovery if h != used]
                    record("mfa.recovery_used", request, actor=user, target=user.id)
                valid = bool(step or used)
            else:
                stored = request.session.get("enrol_secret")
                step = totp.matching_step(totp.decrypt(stored), code) if stored else None
                valid = bool(step)
                if valid:
                    recovery_codes = [totp.new_secret()[:12] for _ in range(8)]
                    user.mfa_secret, user.mfa_enabled, user.mfa_last_step = stored, True, step
                    user.mfa_recovery = [make_password(c) for c in recovery_codes]
                    record("mfa.enabled", request, actor=user, target=user.id)
            if valid:
                user.save()
        if not valid:
            throttle.fail("mfa", user.email, ip)
            record("mfa.failed", request, actor=user, target=user.id)
            raise exceptions.AuthenticationFailed("That code is not valid.", code="invalid_code")
        throttle.clear("mfa", user.email, ip)
        request.session.pop("enrol_secret", None)
        # Layer three: no session is authenticated until the emailed code is also verified.
        pending = request.session["pending"]
        pending.update(totp=True, at=time.time())
        request.session["pending"] = pending
        body = {"mfa": "email", "email": mask(user.email), "recovery_codes": recovery_codes}
        try:
            pending["challenge"] = str(email_otp.issue(user).id)
            request.session["pending"] = pending
        except email_otp.EmailUnavailable:
            record("mfa.email_unavailable", request, actor=user, target=user.id)
            if not recovery_codes:
                raise
            body["mfa"] = "email_unavailable"  # still show the codes: they cannot be shown again
        return Response(body)


def mask(email):
    name, _, domain = email.partition("@")
    return f"{name[:2]}***@{domain}"


def second_layer_done(request):
    user = pending_user(request)
    if not request.session["pending"].get("totp"):
        raise exceptions.NotAuthenticated("Sign in again.")
    return user


class EmailResendView(PublicView):
    def post(self, request):
        user = second_layer_done(request)
        pending = request.session["pending"]
        previous = EmailChallenge.objects.filter(pk=pending.get("challenge"), user=user).first()
        pending.update(challenge=str(email_otp.issue(user, previous).id), at=time.time())
        request.session["pending"] = pending
        return Response({"message": "A new code is on its way."})


class EmailVerifyView(PublicView):
    def post(self, request):
        user = second_layer_done(request)
        code = self.data(CodeSerializer)["code"].strip().replace(" ", "")
        ip = client_ip(request)
        throttle.check("email_otp", user.email, ip)
        if not email_otp.redeem(request.session["pending"].get("challenge"), user, code):
            throttle.fail("email_otp", user.email, ip)
            record("mfa.email_failed", request, actor=user, target=user.id)
            raise exceptions.AuthenticationFailed("That code is not valid.", code="invalid_code")
        throttle.clear("email_otp", user.email, ip)
        request.session.pop("pending", None)
        user.email_verified_at = user.email_verified_at or timezone.now()
        user.save(update_fields=["email_verified_at", "updated_at"])
        announce_login(request, user, ip)
        open_session(request, user, mfa=True, remember=False)
        return Response(profile(user, request))


def announce_login(request, user, ip):
    known = AuditLog.objects.filter(actor=user, action="auth.login")
    unfamiliar = known.exists() and not known.filter(ip=ip).exists()
    if unfamiliar:
        record("auth.suspicious_login", request, actor=user, target=user.id, reason="new network address")
    notify(user, "staff_login", "New FORGE staff sign-in" + (" from an unfamiliar address" if unfamiliar else ""),
           f"Your account signed in from {ip or 'an unknown address'}. If this was not you, change your password and "
           "tell a super administrator.")


class ForgotPasswordView(PublicView):
    def post(self, request):
        user = User.objects.filter(email=self.data(EmailSerializer)["email"].lower(), is_active=True).first()
        if user and user.has_usable_password():
            services.send_password_link(user)
            record("password.reset_requested", request, actor=user, target=user.id)
        elif user and not user.is_staff_member:
            # Added by a team leader and never activated: a reset link would not help them.
            services.send_activation(user)
            record("account.activation_resent", request, actor=user, target=user.id)
        return Response({"message": "If that email has an account, a link has been sent."}, status=202)


class ResetSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    code = serializers.CharField(required=False, allow_blank=True)


class ResetPasswordView(PublicView):
    """Also used to activate an invited account (first password)."""

    def post(self, request):
        data = self.data(ResetSerializer)
        user = services.user_from_password_link(data["uid"], data["token"])
        if not user:
            raise serializers.ValidationError({"token": ["This link is invalid or has expired."]})
        if user.mfa_enabled:
            # Email access alone must not reset a staff password.
            throttle.check("mfa", user.email, client_ip(request))
            step = totp.matching_step(totp.decrypt(user.mfa_secret), data.get("code", ""), after=user.mfa_last_step)
            if not step:
                throttle.fail("mfa", user.email, client_ip(request))
                raise serializers.ValidationError({"code": ["Enter the code from your authenticator."]})
            user.mfa_last_step = step
        check_new_password(data["password"], user, 12 if user.is_staff_member else 10)
        first = not user.has_usable_password()
        user.set_password(data["password"])
        user.email_verified_at = user.email_verified_at or timezone.now()
        user.session_version += 1
        user.save()
        record("account.activated" if first else "password.reset", request, actor=user, target=user.id)
        return Response({"message": "Password saved. You can sign in."})


class Authenticated(APIView):
    permission_classes = [permissions.IsAuthenticated]


class LogoutView(Authenticated):
    def post(self, request):
        record("auth.logout", request, target=request.user.id)
        logout(request)
        return Response(status=204)


class LogoutAllView(Authenticated):
    def post(self, request):
        request.user.revoke_sessions()
        record("auth.logout_all", request, target=request.user.id)
        logout(request)
        return Response(status=204)


class ProfileSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=120, required=False)
    phone = serializers.RegexField(PHONE, required=False)


class MeView(Authenticated):
    def get(self, request):
        return Response(profile(request.user, request))

    def patch(self, request):
        serializer = ProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(request.user, field, value)
        request.user.save()
        return Response(profile(request.user, request))


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(trim_whitespace=False)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class ChangePasswordView(Authenticated):
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data, user = serializer.validated_data, request.user
        throttle.check("change", user.email, client_ip(request))
        if not user.check_password(data["current_password"]):
            throttle.fail("change", user.email, client_ip(request))
            raise serializers.ValidationError({"current_password": ["Incorrect password."]})
        check_new_password(data["password"], user, 12 if user.is_staff_member else 10)
        mfa = request.session.get("mfa", False)
        user.set_password(data["password"])
        user.session_version += 1
        user.save()
        record("password.changed", request, target=user.id)
        open_session(request, user, mfa=mfa)
        return Response({"message": "Password changed. Other sessions were signed out."})


class DeactivateView(Authenticated):
    def post(self, request):
        user = request.user
        if user.role != Role.PARTICIPANT or not user.check_password(request.data.get("password", "")):
            raise serializers.ValidationError({"password": ["Incorrect password."]})
        user.is_active = False
        user.session_version += 1
        user.save()
        record("account.deactivated", request, target=user.id, by="self")
        logout(request)
        return Response(status=204)
