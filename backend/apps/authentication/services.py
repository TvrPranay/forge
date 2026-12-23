from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from apps.notifications.services import notify

from .models import User

VERIFY_SALT = "forge.verify-email"


def link(path):
    return f"{settings.FRONTEND_URL}{path}"


def send_verification(user):
    token = signing.dumps(str(user.id), salt=VERIFY_SALT)
    notify(user, "email_verification", "Verify your FORGE 2027 email",
           "Confirm your email address to continue. The link expires in 24 hours.",
           link(f"/verify-email?token={token}"))


def user_from_verification(token):
    try:
        return User.objects.get(pk=signing.loads(token, salt=VERIFY_SALT, max_age=86400), is_active=True)
    except (signing.BadSignature, User.DoesNotExist, ValueError):
        return None


def send_password_link(user, path="/reset-password", kind="password_reset", title="Reset your FORGE password",
                       body="Use this link to set a new password. It works once and expires in one hour."):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    notify(user, kind, title, body, link(f"{path}?uid={uid}&token={default_token_generator.make_token(user)}"))


def user_from_password_link(uid, token):
    try:
        user = User.objects.get(pk=urlsafe_base64_decode(uid).decode(), is_active=True)
    except Exception:
        return None
    return user if default_token_generator.check_token(user, token) else None
