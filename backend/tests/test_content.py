import pytest

from apps.audit.models import AuditLog
from apps.authentication.models import Role
from apps.content.models import EventSetting, Page
from apps.enquiries.models import Enquiry
from conftest import make_user, post, signed_in

pytestmark = pytest.mark.django_db


def site(client, query=""):
    return client.get(f"/api/v1/public/site{query}").json()["data"]


def test_only_confirmed_settings_are_public(client):
    data = site(client)["settings"]
    assert data["fee_inr"] == 400 and (data["team_min"], data["team_max"]) == (2, 5)
    assert data["prize_first_inr"] + data["prize_second_inr"] + data["prize_third_inr"] == 50000
    for hidden in ("venue", "city", "meals", "benefits", "accommodation", "transport"):
        assert hidden not in data
    assert "Hyderabad" not in str(site(client))


def test_admin_confirms_a_setting_and_it_appears(client):
    admin = signed_in(make_user("a@example.com", Role.ADMINISTRATOR))
    row = EventSetting.objects.get(key="city")
    assert admin.patch(f"/api/v1/manage/settings/{row.id}", {"confirmed": True}, format="json").status_code == 200
    assert site(client)["settings"]["city"] == "Hyderabad"
    assert AuditLog.objects.filter(action="content.updated").exists()


def test_setting_values_are_validated():
    admin = signed_in(make_user("a@example.com", Role.ADMINISTRATOR))
    fee = EventSetting.objects.get(key="fee_inr")
    assert admin.patch(f"/api/v1/manage/settings/{fee.id}", {"value": "-5"}, format="json").status_code == 400


def test_draft_preview_publish_archive(client):
    editor = signed_in(make_user("e@example.com", Role.EVENT_MANAGER))
    page = Page.objects.get(slug="rules")
    assert client.get("/api/v1/public/pages/rules").status_code == 404
    assert client.get("/api/v1/public/pages/rules?preview=1").status_code == 404
    assert editor.get("/api/v1/public/pages/rules?preview=1").status_code == 200
    for status, expected in (("published", 200), ("archived", 404)):
        assert editor.patch(f"/api/v1/manage/pages/{page.id}", {"status": status}, format="json").status_code == 200
        assert client.get("/api/v1/public/pages/rules").status_code == expected


def test_management_is_permission_checked():
    manager = signed_in(make_user("r@example.com", Role.REGISTRATION_MANAGER))
    for resource in ("settings", "pages", "sponsors", "enquiries"):
        assert manager.get(f"/api/v1/manage/{resource}").status_code == 403
    participant = signed_in(make_user("p@example.com"))
    assert participant.get("/api/v1/manage/settings").status_code == 403


def test_enquiry_is_stored_and_honeypot_dropped(client):
    body = {"kind": "stall", "name": "N", "email": "n@example.com", "message": "Hello"}
    assert post(client, "/public/enquiries", body).status_code == 201
    assert post(client, "/public/enquiries", {**body, "website_confirm": "spam"}).status_code == 201
    assert post(client, "/public/enquiries", {**body, "email": "bad"}).status_code == 400
    assert Enquiry.objects.count() == 1
