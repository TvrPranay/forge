"""Rules that must hold whichever screen, job or script changes the data."""
import logging
from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.announcements.audiences import RULES
from apps.announcements.models import Announcement
from apps.announcements.services import recipients, visible_to
from apps.authentication.models import User
from apps.evaluation.models import Criterion, Result
from apps.notifications.models import Notification
from apps.participants.models import Participant
from apps.submissions.models import Project, SubmissionRound
from apps.support.models import Ticket
from conftest import make_user, signed_in
from test_submissions import confirmed_team

pytestmark = pytest.mark.django_db


def test_every_audience_has_a_rule():
    assert set(RULES) == set(Announcement.Audience.values)


@pytest.mark.parametrize("audience", Announcement.Audience.values)
def test_people_who_are_emailed_are_exactly_those_who_can_see_it(audience):
    _, team, *_ = confirmed_team()
    make_user("judge@example.com", "judge")
    make_user("alone@example.com")
    item = Announcement.objects.create(title="T", body="B", status="published", audience=audience, team_codes=f"X, {team.code.lower()}")
    emailed = set(recipients(item))
    assert emailed and emailed == {u for u in User.objects.all() if item in visible_to(u)}


def test_selected_teams_leaves_other_teams_out():
    confirmed_team()
    item = Announcement.objects.create(title="T", body="B", status="published", audience="teams", team_codes="OTHER")
    assert not recipients(item).exists()


def refused(create):
    with pytest.raises(IntegrityError), transaction.atomic():
        create()


def test_database_refuses_impossible_records():
    _, team, *_ = confirmed_team()
    now = timezone.now()
    refused(lambda: SubmissionRound.objects.create(name="R", opens_at=now, closes_at=now - timedelta(hours=1)))
    refused(lambda: Participant.objects.create(team=team, full_name="Second leader", email="x@example.com", phone="1", is_leader=True))
    refused(lambda: Criterion.objects.create(name="C", weight=10, max_score=0))
    round_ = SubmissionRound.objects.create(name="R", opens_at=now, closes_at=now + timedelta(hours=1))
    project = Project.objects.create(team=team, round=round_)
    refused(lambda: Result.objects.create(project=project, score=101))
    Result.objects.create(project=project, score=100)


def test_support_reply_reaches_the_person_once():
    ticket = Ticket.objects.create(user=make_user(), subject="Wi-Fi", message="Help")
    desk = signed_in(make_user("rm@example.com", "registration_manager"))
    url = f"/api/v1/manage/support/{ticket.pk}"
    assert desk.patch(url, {"reply": "Use FORGE-5G", "subject": "Changed"}, format="json").status_code == 200
    assert desk.patch(url, {"status": "closed"}, format="json").status_code == 200
    ticket.refresh_from_db()
    assert (ticket.subject, ticket.status) == ("Wi-Fi", "closed")  # the person's own words are not editable
    assert Notification.objects.filter(kind="support_reply", user=ticket.user).count() == 1


def test_request_log_has_timing_but_no_personal_data(client, caplog):
    with caplog.at_level(logging.INFO, logger="forge.request"):
        client.get("/api/v1/public/pages/about?email=someone@example.com")
    line = caplog.records[-1].getMessage()
    assert "route=api/v1/public/pages/<slug:slug> status=200 ms=" in line and "someone" not in line
