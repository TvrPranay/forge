"""Pass verification, check-in and scheduled notifications."""
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.announcements.models import Announcement
from apps.audit.models import AuditLog
from apps.notifications.models import Notification
from apps.notifications.scheduled import dispatch
from apps.participants import checkin
from apps.participants.models import Participant
from apps.payments.models import Payment
from apps.submissions.models import SubmissionRound
from conftest import make_user, signed_in
from test_submissions import confirmed_team

pytestmark = pytest.mark.django_db


def team_members():
    _, team, *_ = confirmed_team()
    return team.members.select_related("user")


def desk_for(role):
    return signed_in(make_user(f"{role}@example.com", role))


def test_only_authorised_staff_can_check_in():
    member = team_members().first()
    url = f"/api/v1/manage/checkin/{member.id}"
    assert APIClient().post(url).status_code == 403
    assert signed_in(member.user).post(url).status_code == 403
    assert desk_for("submission_manager").post(url).status_code == 403
    assert desk_for("judge").post("/api/v1/manage/checkin/lookup", {"token": member.qr_token}, format="json").status_code == 403
    assert not Participant.objects.exclude(checked_in_at=None).exists()


def test_scan_confirm_duplicate_and_undo():
    desk = desk_for("event_manager")
    member = team_members().first()
    found = desk.post("/api/v1/manage/checkin/lookup", {"token": member.qr_token}, format="json").json()["data"]
    assert found["eligible"] and found["participant_id"] == member.public_id and found["checked_in_at"] is None
    assert desk.post(f"/api/v1/manage/checkin/{member.id}").status_code == 200
    again = desk.post(f"/api/v1/manage/checkin/{member.id}")
    assert again.status_code == 409
    member.refresh_from_db()
    assert member.checked_in_at and member.checked_in_by
    assert AuditLog.objects.filter(action="checkin.confirmed").count() == 1
    assert desk.get("/api/v1/manage/checkin").json()["data"]["checked_in"] == 1
    assert desk.post(f"/api/v1/manage/checkin/{member.id}/undo", {"reason": "Wrong person"}, format="json").status_code == 200
    member.refresh_from_db()
    assert member.checked_in_at is None


def test_invalid_or_unpaid_pass_is_refused():
    desk = desk_for("registration_manager")
    assert desk.post("/api/v1/manage/checkin/lookup", {"token": "forged-token"}, format="json").status_code == 404
    member = team_members().first()
    Payment.objects.update(status="refunded")
    assert desk.post(f"/api/v1/manage/checkin/{member.id}").status_code == 400


def test_pass_returns_backend_generated_qr():
    member = team_members().first()
    data = signed_in(member.user).get("/api/v1/participant/pass").json()["data"]["pass"]
    assert data["qr_image"].startswith("data:image/png;base64,") and "qr_token" not in data
    assert checkin.pass_url(member.qr_token).endswith(f"/checkin#{member.qr_token}")


def test_announcements_and_deadlines_notify_once():
    Announcement.objects.create(title="Gates open", body="Bring your pass.", status="published")
    now = timezone.now()
    SubmissionRound.objects.create(name="Final", opens_at=now, closes_at=now + timezone.timedelta(hours=3), published=True)
    people = team_members().count()
    assert dispatch() == people * 2
    assert dispatch() == 0
    assert Notification.objects.filter(kind="announcement").count() == people
