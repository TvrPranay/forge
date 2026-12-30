from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from apps.notifications.links import link_for
from apps.notifications.models import Notification
from apps.notifications.services import notify

from .models import Role, User

Action = Notification.Action
VERIFY_SALT = "forge.verify-email"
ACTIVATE_SALT = "forge.activate"
ACTIVATION_MAX_AGE = 7 * 86400  # a teammate may not open the email the same day


def link(path):
    return f"{settings.FRONTEND_URL}{path}"


@link_for(Action.PORTAL)
def portal_link(user):
    return link("/participant")


@link_for(Action.VERIFY_EMAIL)
def verification_link(user):
    return link(f"/verify-email?token={signing.dumps(str(user.id), salt=VERIFY_SALT)}")


def _password_link(user, path):
    token = _activation_token(user) if _awaiting_activation(user) else default_token_generator.make_token(user)
    return link(f"{path}?uid={urlsafe_base64_encode(force_bytes(user.pk))}&token={token}")


@link_for(Action.ACTIVATE)
def activation_link(user):
    return _password_link(user, "/activate")


@link_for(Action.RESET_PASSWORD)
def password_reset_link(user):
    return _password_link(user, "/reset-password")


def send_verification(user):
    notify(user, "email_verification", "Verify your FORGE 2027 email",
           "Confirm your email address to continue. The link expires in 24 hours.",
           Action.VERIFY_EMAIL)


def user_from_verification(token):
    try:
        return User.objects.get(pk=signing.loads(token, salt=VERIFY_SALT, max_age=86400), is_active=True)
    except (signing.BadSignature, User.DoesNotExist, ValueError):
        return None


def _awaiting_activation(user):
    """Participants added by their team leader. Staff invitations keep the short one-hour link."""
    return user.role == Role.PARTICIPANT and not user.has_usable_password()


def _activation_fingerprint(user):
    # An unusable password is a random marker that changes when a password is set, so the link works once.
    return salted_hmac(ACTIVATE_SALT, f"{user.pk}:{user.password}", algorithm="sha256").hexdigest()


def _activation_token(user):
    return signing.dumps(_activation_fingerprint(user), salt=ACTIVATE_SALT)


def _activation_token_valid(user, token):
    try:
        value = signing.loads(token, salt=ACTIVATE_SALT, max_age=ACTIVATION_MAX_AGE)
    except signing.BadSignature:
        return False
    return constant_time_compare(value, _activation_fingerprint(user))


def send_activation(user, body="Set your own password to activate your account."):
    notify(user, "account_activation", "Activate your FORGE 2027 account",
           f"{body} The link works once and expires in 7 days.", Action.ACTIVATE)


def send_password_link(user, action=Action.RESET_PASSWORD, kind="password_reset", title="Reset your FORGE password",
                       body="Use this link to set a new password. It works once and expires in one hour."):
    notify(user, kind, title, body, action)


def user_from_password_link(uid, token):
    try:
        user = User.objects.get(pk=urlsafe_base64_decode(uid).decode(), is_active=True)
    except Exception:
        return None
    if _awaiting_activation(user):
        return user if _activation_token_valid(user, token) else None
    return user if default_token_generator.check_token(user, token) else None
