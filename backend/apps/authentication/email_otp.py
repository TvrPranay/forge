"""Emailed one-time codes for staff sign-in. Sent directly so the code is never written to the database or audit log."""
import logging
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, AuthenticationFailed, Throttled

from .models import EmailChallenge


class EmailUnavailable(APIException):
    status_code = 503
    default_code = "email_unavailable"
    default_detail = "The verification email could not be sent, so sign-in cannot continue. Contact the server operator."


def _deliver(user, code):
    if settings.EMAIL_BACKEND.endswith("smtp.EmailBackend") and not settings.EMAIL_HOST:
        raise EmailUnavailable()
    minutes = settings.STAFF_EMAIL_OTP_TTL // 60
    try:
        send_mail("Your FORGE sign-in code",
                  f"Your sign-in code is {code}\n\nIt expires in {minutes} minutes. If you did not try to sign in, "
                  "change your password now.", settings.DEFAULT_FROM_EMAIL, [user.email])
    except Exception:
        logging.getLogger("forge.auth").exception("Could not send a sign-in code")
        raise EmailUnavailable() from None


def issue(user, previous=None):
    """Create a new code, replacing any earlier one. `previous` makes this a resend."""
    now = timezone.now()
    if previous:
        wait = settings.STAFF_EMAIL_OTP_COOLDOWN - (now - previous.sent_at).total_seconds()
        if wait > 0 or previous.sends >= settings.STAFF_EMAIL_OTP_MAX_SENDS:
            raise Throttled(wait=max(wait, 0) or None, detail="Please wait before asking for another code."
                            if wait > 0 else "No more codes can be sent. Start sign-in again.")
    code = f"{secrets.randbelow(10 ** 6):06d}"
    with transaction.atomic():
        EmailChallenge.objects.filter(user=user, consumed_at=None).update(consumed_at=now)
        challenge = EmailChallenge.objects.create(
            user=user, code_hash=make_password(code), sent_at=now, sends=previous.sends + 1 if previous else 1,
            expires_at=now + timedelta(seconds=settings.STAFF_EMAIL_OTP_TTL))
        _deliver(user, code)
    return challenge


def redeem(challenge_id, user, code):
    """True once, for the right unexpired code. Every attempt is counted."""
    with transaction.atomic():
        challenge = EmailChallenge.objects.select_for_update().filter(pk=challenge_id, user=user).first()
        if not challenge or challenge.consumed_at or timezone.now() > challenge.expires_at:
            raise AuthenticationFailed("That code has expired. Request a new one.", code="code_expired")
        if challenge.attempts >= settings.STAFF_EMAIL_OTP_ATTEMPTS:
            raise Throttled(detail="Too many attempts. Request a new code.")
        challenge.attempts += 1
        ok = check_password(code, challenge.code_hash)
        if ok:
            challenge.consumed_at = timezone.now()
        challenge.save()
    return ok
