import io
import zipfile
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.authentication.models import Role, User
from apps.participants.models import Participant
from apps.payments.models import Payment
from apps.registrations import services as registrations
from apps.registrations.models import Registration
from apps.submissions.models import Project, SubmissionRound, SubmissionVersion
from apps.teams.models import Team
from conftest import make_user, signed_in

pytestmark = pytest.mark.django_db


def confirmed_team(name="Nexus", pay=True):
    """A team built through the same confirmation service real payments use."""
    slug = "".join(c for c in name.lower() if c.isalnum())
    leader = make_user(f"lead-{slug}@example.com")
    team = Team.objects.create(name=name, leader=leader)
    for i, email in enumerate([leader.email, f"mate-{slug}@example.com"]):
        Participant.objects.create(team=team, full_name=f"{name} {i}", email=email, phone="9999999999", is_leader=i == 0,
                                   user=leader if i == 0 else make_user(email))
    registration = Registration.objects.create(team=team, status="payment_pending", fee_paise=40000, amount_paise=80000)
    payment = Payment.objects.create(registration=registration, order_id=f"order_{slug}", amount_paise=80000)
    if pay:
        registrations.confirm_payment(payment.order_id, f"pay_{slug}", 80000)
    team.refresh_from_db()
    return registration, team, leader, payment


def open_round(**extra):
    now = timezone.now()
    values = {"name": "Round 1", "opens_at": now - timedelta(hours=1), "closes_at": now + timedelta(hours=1),
              "published": True, "required_fields": ["title", "description"], "required_files": ["documentation"],
              "allowed_types": ["pdf", "zip"], "max_file_mb": 1, **extra}
    return SubmissionRound.objects.create(**values)


def upload(client, round_, name, content, kind="documentation"):
    handle = io.BytesIO(content)
    handle.name = name
    return client.post("/api/v1/participant/project/files", {"round": str(round_.pk), "kind": kind, "file": handle}, format="multipart")


def draft(client, round_, **data):
    return client.put("/api/v1/participant/project", {"round": str(round_.pk), "data": data}, format="json")


def submit(client, round_):
    return client.post("/api/v1/participant/project/submit", {"round": str(round_.pk)}, format="json")


PDF = b"%PDF-1.4\n%test"


def submitted_project(name="Nexus"):
    _, team, leader, _ = confirmed_team(name)
    round_ = SubmissionRound.objects.first() or open_round()
    client = signed_in(leader)
    draft(client, round_, title=f"{name} mesh", description="Distributed consensus routing.",
          github_url="https://github.com/octo/mesh")
    assert upload(client, round_, "doc.pdf", PDF).status_code == 201
    assert submit(client, round_).status_code == 201
    return Project.objects.get(team=team), round_, client, leader


def test_draft_submit_versions_and_history():
    _, team, leader, _ = confirmed_team()
    round_ = open_round()
    client = signed_in(leader)
    assert draft(client, round_, title="Mesh").status_code == 200
    assert client.get("/api/v1/participant/workspace").json()["data"]["project"]["data"]["title"] == "Mesh"
    blocked = submit(client, round_).json()["error"]["details"]
    assert "description" in blocked and "files" in blocked
    assert draft(client, round_, github_url="http://evil.example").status_code == 400
    draft(client, round_, description="v1")
    upload(client, round_, "doc.pdf", PDF)
    assert submit(client, round_).json()["data"]["number"] == 1
    draft(client, round_, description="v2")
    assert submit(client, round_).json()["data"]["status"] == "resubmitted"
    assert [v.data["description"] for v in SubmissionVersion.objects.order_by("number")] == ["v1", "v2"]
    with pytest.raises(RuntimeError):
        SubmissionVersion.objects.first().save()


def test_stale_revision_is_not_silently_overwritten():
    _, _, leader, _ = confirmed_team()
    round_ = open_round()
    client = signed_in(leader)
    draft(client, round_, title="one")
    stale = client.put("/api/v1/participant/project", {"round": str(round_.pk), "revision": 0, "data": {"title": "two"}}, format="json")
    assert stale.status_code == 409


@pytest.mark.parametrize("name,content", [
    ("run.exe", b"MZ"), ("fake.pdf", b"<html>"), ("empty.pdf", b""), ("big.pdf", PDF + b"0" * (1024 * 1024 + 1)),
    ("notes.docx", b"PK\x03\x04junk"),
])
def test_invalid_files_are_rejected(name, content):
    _, _, leader, _ = confirmed_team()
    round_ = open_round()
    assert upload(signed_in(leader), round_, name, content).status_code == 400


@pytest.mark.parametrize("entry,data", [("../../etc/passwd", b"x"), ("bomb.txt", b"0" * (20 * 1024 * 1024))])
def test_unsafe_archives_are_rejected(entry, data):
    _, _, leader, _ = confirmed_team()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(entry, data)
    assert upload(signed_in(leader), open_round(), "s.zip", buffer.getvalue(), "source").status_code == 400


def test_server_side_windows_and_changes_requested():
    project, round_, client, _ = submitted_project()
    SubmissionRound.objects.update(closes_at=timezone.now() - timedelta(seconds=1))
    assert draft(client, round_, title="late").status_code == 403
    assert submit(client, round_).status_code == 403
    assert upload(client, round_, "late.pdf", PDF).status_code == 403
    admin = signed_in(make_user("s@example.com", Role.SUBMISSION_MANAGER))
    url = f"/api/v1/manage/projects/{project.pk}/review"
    assert admin.post(url, {"state": "changes_requested"}, format="json").status_code == 400
    later = (timezone.now() + timedelta(hours=2)).isoformat()
    assert admin.post(url, {"state": "changes_requested", "feedback": "Add a demo", "resubmit_until": later}, format="json").status_code == 200
    assert submit(client, round_).json()["data"]["number"] == 2


def test_upcoming_round_and_no_resubmission():
    _, _, leader, _ = confirmed_team()
    round_ = open_round(allow_resubmission=False, required_files=[])
    client = signed_in(leader)
    draft(client, round_, title="t", description="d")
    assert submit(client, round_).status_code == 201
    assert draft(client, round_, title="again").status_code == 403
    SubmissionRound.objects.update(opens_at=timezone.now() + timedelta(hours=1), closes_at=timezone.now() + timedelta(hours=2))
    assert client.get("/api/v1/participant/workspace").json()["data"]["round"]["window"] == "upcoming"


def test_team_permissions_and_private_downloads(client):
    project, round_, leader_client, _ = submitted_project()
    file_id = project.files.get().pk
    url = f"/api/v1/files/{file_id}"
    response = leader_client.get(url)
    assert response.status_code == 200 and response["Content-Disposition"].startswith("attachment")
    assert signed_in(User.objects.get(email="mate-nexus@example.com")).get(url).status_code == 200
    _, _, rival, _ = confirmed_team("Rival")
    rival_client = signed_in(rival)
    assert rival_client.get(url).status_code == 404
    assert rival_client.delete(url).status_code == 400
    assert client.get(url).status_code == 403
    assert signed_in(make_user("j@example.com", Role.JUDGE)).get(url).status_code == 404
    _, _, unpaid, _ = confirmed_team("Unpaid", pay=False)
    assert signed_in(unpaid).get("/api/v1/participant/workspace").status_code == 403


def test_removed_file_stays_in_history():
    project, round_, client, _ = submitted_project()
    file_id = str(project.files.get().pk)
    assert client.delete(f"/api/v1/files/{file_id}").status_code == 204
    assert project.versions.get().files[0]["id"] == file_id
    assert client.get(f"/api/v1/files/{file_id}").status_code == 200


def test_organisers_cannot_read_unsubmitted_work():
    _, team, leader, _ = confirmed_team()
    round_ = open_round()
    member = signed_in(leader)
    draft(member, round_, title="secret", description="not ready")
    file_id = upload(member, round_, "doc.pdf", PDF).json()["data"]["id"]
    staff = signed_in(make_user("s@example.com", Role.SUBMISSION_MANAGER))
    assert staff.get(f"/api/v1/files/{file_id}").status_code == 404
    record = staff.get(f"/api/v1/manage/directory/submissions/{Project.objects.get().pk}").json()["data"]["project"]
    assert record["versions"] == [] and "data" not in record and "files" not in record
