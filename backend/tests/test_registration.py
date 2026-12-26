import hashlib
import hmac
import json
import re

import pytest
from django.core import mail

from apps.authentication.models import User
from apps.content.models import EventSetting
from apps.participants.models import Participant
from apps.payments.models import Payment
from apps.registrations import services
from apps.registrations.models import Registration
from conftest import make_user, post, signed_in
from integrations import razorpay
from test_submissions import confirmed_team

pytestmark = pytest.mark.django_db
SECRET, HOOK = "test-key-secret", "test-hook-secret"


@pytest.fixture(autouse=True)
def event(settings):
    EventSetting.objects.filter(key="registration_open").update(value="true")
    settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET, settings.RAZORPAY_WEBHOOK_SECRET = "rzp_test_x", SECRET, HOOK


@pytest.fixture
def gateway(monkeypatch):
    """Stands in for Razorpay's servers in tests only."""
    orders = []
    monkeypatch.setattr(razorpay, "create_order", lambda amount, receipt: orders.append(amount) or {"id": f"order_{len(orders)}"})
    remote = {}
    monkeypatch.setattr(razorpay, "fetch_payment", lambda pid: remote[pid])
    return orders, remote


def person(n):
    return {"full_name": f"Member {n}", "email": f"m{n}@example.com", "phone": f"98765432{n:02d}",
            "college": "C", "course": "CSE", "year": "3rd year"}


def draft(size, name="Nexus"):
    leader = {k: v for k, v in person(1).items() if k != "email"}
    return {"name": name, "college": "C", "leader": leader, "members": [person(n) for n in range(2, size + 1)]}


def put(client, body):
    return client.put("/api/v1/registration", body, format="json")


def leader(email="lead@example.com"):
    return signed_in(make_user(email))


def hook(client, event, entity, event_id, secret=HOOK):
    raw = json.dumps({"event": event, "payload": {event.split(".")[0]: {"entity": entity}}}).encode()
    signature = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return client.post("/api/v1/payments/webhook", raw, content_type="application/json",
                       HTTP_X_RAZORPAY_SIGNATURE=signature, HTTP_X_RAZORPAY_EVENT_ID=event_id)


@pytest.mark.parametrize("size,total", [(2, 80000), (3, 120000), (4, 160000), (5, 200000)])
def test_fee_is_calculated_by_the_server(gateway, size, total):
    client = leader()
    assert put(client, draft(size)).json()["data"]["quote"]["amount_paise"] == total
    assert client.post("/api/v1/registration/checkout").json()["data"]["amount_paise"] == total


def test_team_size_and_data_validation(gateway):
    client = leader()
    assert put(client, draft(6)).status_code == 400
    assert put(client, draft(1)).status_code == 200
    assert client.post("/api/v1/registration/checkout").status_code == 400
    bad = draft(3)
    bad["members"][1] = dict(bad["members"][0])
    assert put(client, bad).status_code == 400
    bad = draft(2)
    bad["members"][0]["phone"] = "abc"
    assert put(client, bad).status_code == 400


def test_closed_registration_and_anonymous_access(client):
    EventSetting.objects.filter(key="registration_open").update(value="false")
    assert put(leader(), draft(2)).status_code == 400
    assert client.get("/api/v1/registration").status_code == 403
    assert client.get("/api/v1/participant/dashboard").status_code == 403


def test_missing_gateway_keys_never_confirm(settings):
    settings.RAZORPAY_KEY_ID = ""
    client = leader()
    put(client, draft(2))
    response = client.post("/api/v1/registration/checkout")
    assert response.status_code == 503 and response.json()["error"]["code"] == "payments_unavailable"
    assert not Payment.objects.exists() and Registration.objects.get().status == "draft"


def test_refresh_reuses_the_open_order(gateway):
    client = leader()
    put(client, draft(2))
    first = client.post("/api/v1/registration/checkout").json()["data"]["order_id"]
    assert client.post("/api/v1/registration/checkout").json()["data"]["order_id"] == first
    assert Payment.objects.count() == 1


def test_duplicate_participants_across_teams(gateway):
    a = leader()
    put(a, draft(2))
    a.post("/api/v1/registration/checkout")
    b = leader("other@example.com")
    other = draft(2, "Other")
    other["leader"]["phone"] = "9000000000"
    assert put(b, other).status_code == 400


def test_full_flow_callback_webhooks_and_activation(client, gateway, django_capture_on_commit_callbacks):
    _, remote = gateway
    lead = leader()
    put(lead, draft(3))
    order = lead.post("/api/v1/registration/checkout").json()["data"]
    body = {"order_id": order["order_id"], "payment_id": "pay_abc123", "signature": "0" * 64}
    assert lead.post("/api/v1/payments/verify", body, format="json").status_code == 400
    body["signature"] = hmac.new(SECRET.encode(), f"{order['order_id']}|pay_abc123".encode(), hashlib.sha256).hexdigest()
    remote["pay_abc123"] = {"order_id": order["order_id"], "status": "authorized", "amount": 120000}
    assert lead.post("/api/v1/payments/verify", body, format="json").status_code == 202
    assert Registration.objects.get().status == "payment_pending" and User.objects.count() == 1
    assert lead.get("/api/v1/participant/pass").json()["data"]["pass"] is None

    remote["pay_abc123"]["status"] = "captured"
    with django_capture_on_commit_callbacks(execute=True):
        assert lead.post("/api/v1/payments/verify", body, format="json").status_code == 200
    entity = {"id": "pay_abc123", "order_id": order["order_id"], "amount": 120000}
    for event_id in ("evt_1", "evt_1", "evt_2"):
        assert hook(client, "payment.captured", entity, event_id).status_code == 200
    registration = Registration.objects.get()
    assert registration.status == "confirmed" and registration.team.code == "FRG-27-0101"
    assert Payment.objects.filter(status="successful").count() == 1 and User.objects.count() == 3
    tokens = list(Participant.objects.values_list("qr_token", flat=True))
    assert len(set(tokens)) == 3 and all(len(t) > 30 for t in tokens)

    invite = next(m for m in mail.outbox if m.to == ["m2@example.com"])
    uid, token = re.search(r"uid=([\w-]+)&token=(\S+)", invite.body).groups()
    assert post(client, "/auth/password/reset", {"uid": uid, "token": token, "password": "Member-Passw0rd!"}).status_code == 200
    assert post(client, "/auth/login", {"email": "m2@example.com", "password": "Member-Passw0rd!"}).status_code == 200
    data = client.get("/api/v1/participant/dashboard").json()["data"]
    assert data["team"]["code"] == "FRG-27-0101" and data["pass_issued"]
    assert [m["email"] for m in data["team"]["members"] if m["email"]] == ["m2@example.com"]
    leader_member = Participant.objects.get(is_leader=True)
    client.credentials(HTTP_X_CSRFTOKEN=client.get("/api/v1/auth/csrf").json()["data"]["csrf_token"])
    assert client.patch(f"/api/v1/participant/members/{leader_member.id}", {"year": "4th"}, format="json").status_code == 403
    assert put(lead, draft(2)).status_code == 400  # locked after confirmation

    assert hook(client, "refund.processed", {"id": "rfnd_1", "payment_id": "pay_abc123", "amount": 120000}, "evt_r").status_code == 200
    assert Registration.objects.get().status == "cancelled"


def test_failed_payment_and_forged_webhook(client, gateway):
    lead = leader()
    put(lead, draft(2))
    order = lead.post("/api/v1/registration/checkout").json()["data"]["order_id"]
    entity = {"id": "pay_x1234", "order_id": order, "amount": 80000}
    assert hook(client, "payment.captured", entity, "e1", secret="wrong").status_code == 400
    assert hook(client, "payment.failed", entity, "e2").status_code == 200
    assert Registration.objects.get().status == "payment_pending" and User.objects.count() == 1
    assert hook(client, "payment.captured", {**entity, "amount": 100}, "e3").status_code == 400
    assert Payment.objects.get().status == "pending"
    assert lead.get("/api/v1/payments/receipt").json()["data"]["receipt"] is None


def test_payment_on_a_superseded_order_is_kept_for_review(client, gateway):
    lead = leader()
    put(lead, draft(2))
    old = lead.post("/api/v1/registration/checkout").json()["data"]["order_id"]
    put(lead, draft(3))
    assert hook(client, "payment.captured", {"id": "pay_old12", "order_id": old, "amount": 80000}, "e9").status_code == 200
    assert Registration.objects.get().status == "draft"
    assert Payment.objects.get(order_id=old).status == "successful"


def test_a_student_can_give_up_a_draft_and_join_a_friend(gateway):
    mate, friend = leader("mate@example.com"), leader("friend@example.com")
    assert put(mate, draft(2, "Solo")).status_code == 200
    joint = {**draft(1, "Joint"), "members": [{**person(7), "email": "mate@example.com"}]}
    assert "they can delete it" in put(friend, joint).content.decode()
    assert mate.delete("/api/v1/registration").json()["data"]["team"] is None
    assert put(friend, joint).status_code == 200
    assert not Registration.objects.filter(team__name="Solo").exists()
    assert mate.delete("/api/v1/registration").status_code == 400


def test_giving_up_after_checkout_keeps_the_payment_record(client, gateway):
    lead = leader()
    put(lead, draft(2))
    order = lead.post("/api/v1/registration/checkout").json()["data"]["order_id"]
    assert lead.delete("/api/v1/registration").json()["data"]["status"] == "cancelled"
    assert Payment.objects.get().status == "cancelled" and not Participant.objects.exists()
    entity = {"id": "pay_late1", "order_id": order, "amount": 80000}
    assert hook(client, "payment.captured", entity, "late").status_code == 200
    assert Registration.objects.get().status == "cancelled" and Payment.objects.get().status == "successful"
    assert put(lead, draft(3)).json()["data"]["status"] == "draft"  # they may start again


def test_only_the_leader_can_give_up_and_never_a_confirmed_team():
    _, team, lead, _ = confirmed_team()
    mate = team.members.get(is_leader=False).user
    assert signed_in(mate).delete("/api/v1/registration").status_code == 400
    assert signed_in(lead).delete("/api/v1/registration").status_code == 400
    assert Participant.objects.count() == 2


def test_members_of_a_refunded_team_can_join_or_start_another(gateway):
    _, team, _, payment = confirmed_team()
    mate = team.members.get(is_leader=False).user
    payment.refresh_from_db()
    services.mark_refunded(payment.payment_id)
    friend = leader("friend@example.com")
    assert put(friend, {**draft(1, "Next"), "members": [{**person(7), "email": mate.email}]}).status_code == 200
    order = friend.post("/api/v1/registration/checkout").json()["data"]
    services.confirm_payment(order["order_id"], "pay_next1", order["amount_paise"])
    assert Participant.objects.get(user=mate).team.name == "Next"

    _, other, _, payment = confirmed_team("Second")
    mate = other.members.get(is_leader=False).user
    payment.refresh_from_db()
    services.mark_refunded(payment.payment_id)
    assert put(signed_in(mate), {**draft(1, "Own")}).json()["data"]["is_leader"]
