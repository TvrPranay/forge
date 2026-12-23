"""Event check-in. Eligibility is decided here; the QR code carries only a random token."""
import base64
import io

import qrcode
from django.db import transaction
from django.utils import timezone
from qrcode.image.pure import PyPNGImage
from rest_framework.exceptions import APIException, NotFound, ValidationError

from apps.audit.services import record
from apps.authentication.services import link
from apps.notifications.services import notify

from .models import Participant


class AlreadyCheckedIn(APIException):
    status_code = 409
    default_code = "already_checked_in"


def pass_url(token):
    # The token sits in the fragment, so it never appears in web server or proxy logs.
    return link(f"/checkin#{token}")


def qr_data_url(token):
    code = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=4)
    code.add_data(pass_url(token))
    out = io.BytesIO()
    code.make_image(image_factory=PyPNGImage).save(out)
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def _queryset():
    return Participant.objects.select_related("team", "team__registration", "user", "checked_in_by")


def find(token="", participant_id=""):
    item = None
    if token:
        item = _queryset().filter(qr_token=token).first()
    elif participant_id:
        item = _queryset().filter(public_id__iexact=participant_id).first()
    if not item:
        raise NotFound("No participant matches that pass. It may have been cancelled.")
    return item


def problems(item):
    registration = getattr(item.team, "registration", None)
    out = []
    if not registration or registration.status != "confirmed":
        out.append("The team's registration is not confirmed.")
    elif not registration.payments.filter(status="successful").exists():
        out.append("No verified payment is on record for this team.")
    if not item.qr_token:
        out.append("No pass has been issued.")
    if item.user and not item.user.is_active:
        out.append("This participant account is deactivated.")
    return out


def describe(item):
    issues = problems(item)
    return {
        "id": str(item.id), "participant_id": item.public_id, "name": item.full_name, "college": item.college,
        "course": item.course, "team": item.team.name, "team_code": item.team.code, "leader": item.is_leader,
        "eligible": not issues, "problems": issues,
        "checked_in_at": item.checked_in_at, "checked_in_by": item.checked_in_by.full_name if item.checked_in_by else None,
    }


@transaction.atomic
def confirm(request, pk):
    # Row lock: two desks scanning the same pass cannot both succeed.
    item = Participant.objects.select_for_update().filter(pk=pk).first()
    if not item:
        raise NotFound()
    if item.checked_in_at:
        raise AlreadyCheckedIn(f"Already checked in on {timezone.localtime(item.checked_in_at):%d %b at %H:%M}.")
    if issues := problems(item):
        raise ValidationError({"participant": issues})
    item.checked_in_at, item.checked_in_by = timezone.now(), request.user
    item.save(update_fields=["checked_in_at", "checked_in_by", "updated_at"])
    record("checkin.confirmed", request, target=item.id)
    if item.user:
        notify(item.user, "checkin", "You are checked in", "Your FORGE 2027 entry pass was checked in at the venue.")
    return find(participant_id=item.public_id)


@transaction.atomic
def undo(request, pk, reason):
    item = Participant.objects.select_for_update().filter(pk=pk).first()
    if not item or not item.checked_in_at:
        raise ValidationError({"participant": ["This participant is not checked in."]})
    record("checkin.undone", request, target=item.id, reason=reason, was=item.checked_in_at.isoformat())
    item.checked_in_at, item.checked_in_by = None, None
    item.save(update_fields=["checked_in_at", "checked_in_by", "updated_at"])
    return find(participant_id=item.public_id)
