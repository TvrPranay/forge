"""Behaviour that only matters with many visitors or two people acting at the same moment."""
import threading
import time

import pytest
from django.core.cache import cache
from django.db import connection

from apps.content.models import EventSetting, Faq
from apps.participants.models import Participant
from apps.registrations import services
from apps.registrations.models import Registration
from apps.teams.models import Team
from conftest import make_user, post, signed_in
from integrations import razorpay

SITE = "/api/v1/public/site"


@pytest.mark.django_db
def test_site_content_is_cached_and_refreshed_on_edit(client, django_assert_num_queries, django_capture_on_commit_callbacks):
    before = len(client.get(SITE).json()["data"]["faqs"])
    with django_assert_num_queries(0):
        assert client.get(SITE).status_code == 200
    with django_capture_on_commit_callbacks(execute=True):
        faq = Faq.objects.create(category="rules", question="New?", answer="Yes", status="published")
    assert len(client.get(SITE).json()["data"]["faqs"]) == before + 1
    with django_capture_on_commit_callbacks(execute=True):
        faq.delete()
    assert len(client.get(SITE).json()["data"]["faqs"]) == before


@pytest.mark.django_db
def test_drafts_never_enter_the_shared_copy(client):
    Faq.objects.create(category="rules", question="Secret draft", answer="x", status="draft")
    editor = signed_in(make_user("ed@example.com", "event_manager"))
    assert "Secret draft" in editor.get(f"{SITE}?preview=1").content.decode()
    assert "Secret draft" not in client.get(SITE).content.decode()


@pytest.mark.django_db
def test_site_works_when_the_cache_is_down(client, monkeypatch):
    def down(*args, **kwargs):
        raise ConnectionError
    for name in ("get", "set"):
        monkeypatch.setattr(cache, name, down)
    assert client.get(SITE).status_code == 200


@pytest.mark.django_db
def test_rate_limit_ignores_addresses_written_by_the_client(client, settings, monkeypatch):
    from rest_framework.settings import api_settings
    from rest_framework.throttling import ScopedRateThrottle
    monkeypatch.setattr(api_settings, "NUM_PROXIES", 1)
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"auth": "3/min"})
    codes = [post(client, "/auth/login", {}, HTTP_X_FORWARDED_FOR=f"1.1.1.{i}, 9.9.9.9").status_code for i in range(4)]
    assert codes == [400, 400, 400, 429]


@pytest.mark.django_db
def test_registration_manager_can_deactivate_a_participant():
    person = make_user("p1@example.com")
    desk = signed_in(make_user("rm@example.com", "registration_manager"))
    assert desk.patch(f"/api/v1/manage/accounts/{person.pk}", {"is_active": False}, format="json").status_code == 200
    judge = make_user("judge@example.com", "judge")
    assert desk.patch(f"/api/v1/manage/accounts/{judge.pk}", {"is_active": False}, format="json").status_code == 403


def together(*jobs):
    """Run each job in its own thread and database connection; returns results or exceptions in order."""
    out = [None] * len(jobs)

    def run(i, job):
        try:
            out[i] = job()
        except Exception as error:
            out[i] = error
        finally:
            connection.close()
    threads = [threading.Thread(target=run, args=pair) for pair in enumerate(jobs)]
    [t.start() for t in threads]
    [t.join(30) for t in threads]
    return out


def person(n, email=None):
    data = {"full_name": f"P{n}", "phone": f"98765432{n:02d}", "college": "C", "course": "X", "year": "1"}
    return {**data, "email": email} if email else data


@pytest.fixture
def open_event(monkeypatch):
    # These tests commit for real and the database is emptied afterwards, so the settings are created here.
    for key, kind, value in (("registration_open", "boolean", "true"), ("fee_inr", "integer", "400"),
                             ("team_min", "integer", "2"), ("team_max", "integer", "5")):
        EventSetting.objects.update_or_create(key=key, defaults={"label": key, "kind": kind, "value": value, "confirmed": True})

    def slow_order(amount, receipt):
        time.sleep(0.4)  # keeps both checkouts open at once
        return {"id": f"order_{receipt[:30]}"}
    monkeypatch.setattr(razorpay, "create_order", slow_order)


@pytest.mark.django_db(transaction=True, serialized_rollback=True)
def test_two_teams_cannot_reserve_the_same_person(open_event):
    leaders = [make_user(f"l{i}@example.com") for i in (1, 2)]
    for i, user in enumerate(leaders):
        services.save_draft(user, {"name": f"T{i}", "college": "C", "leader": person(i), "members": [person(9, "mate@example.com")]})
    results = together(*[lambda u=u: services.checkout(u) for u in leaders])
    assert sum(isinstance(r, Exception) for r in results) == 1, results
    assert "Already registered" in str(next(r for r in results if isinstance(r, Exception)))
    assert Registration.objects.filter(status="payment_pending").count() == 1


@pytest.mark.django_db(transaction=True, serialized_rollback=True)
def test_double_click_creates_one_team(open_event):
    user = make_user("l@example.com")
    draft = {"name": "T", "college": "C", "leader": person(1), "members": [person(2, "m@example.com")]}
    results = together(*[lambda: services.save_draft(user, draft)] * 4)
    assert not [r for r in results if isinstance(r, Exception)], results
    assert Team.objects.count() == 1 and Participant.objects.count() == 2


@pytest.mark.django_db(transaction=True, serialized_rollback=True)
def test_leaders_who_name_each_other_do_not_deadlock(open_event):
    a, b = make_user("a@example.com"), make_user("b@example.com")
    jobs = []
    for _ in range(5):
        for i, (me, other) in enumerate(((a, b), (b, a))):
            draft = {"name": f"T{i}", "college": "C", "leader": person(i), "members": [person(5 + i, other.email)]}
            jobs += [lambda me=me, d=draft: services.save_draft(me, d), lambda me=me: services.checkout(me)]
    results = together(*jobs)
    assert not [r for r in results if "deadlock" in str(r).lower()], results
    assert Registration.objects.filter(status="payment_pending").count() <= 1
