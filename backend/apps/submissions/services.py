"""Submission rules. All time checks use the server clock."""
import re
from urllib.parse import urlparse

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError

from apps.audit.services import record
from apps.notifications.services import notify
from apps.participants.models import Participant

from . import files as storage
from .models import FIELDS, TEXT_FIELDS, URL_FIELDS, Project, ProjectFile, SubmissionRound, SubmissionVersion

State = Project.State
MAX_FILES = 30


class Conflict(APIException):
    status_code = 409
    default_code = "conflict"
    default_detail = "A teammate saved this project after you opened it. Reload to see their changes."


def membership(user):
    me = Participant.objects.select_related("team", "team__registration").filter(user=user).first()
    if not me or not hasattr(me.team, "registration") or me.team.registration.status != "confirmed":
        raise PermissionDenied("The project workspace opens once your registration is confirmed.")
    return me


def window(round_):
    now = timezone.now()
    return "upcoming" if now < round_.opens_at else "open" if now <= round_.closes_at else "closed"


def lock_reason(project, round_):
    """Why the team cannot change this project right now, or None."""
    state = project.state if project else State.DRAFT
    if state == State.CHANGES_REQUESTED and project.resubmit_until and timezone.now() <= project.resubmit_until:
        return None
    phase = window(round_)
    if phase != "open":
        return "This submission window has not opened yet." if phase == "upcoming" else "This submission window is closed."
    if state in (State.ACCEPTED, State.REJECTED):
        return "A final decision has been recorded for this project."
    if state == State.UNDER_REVIEW:
        return "Your submission is under review."
    if state == State.CHANGES_REQUESTED:
        return None
    if project and project.versions.exists() and not (round_.allow_edits and round_.allow_resubmission):
        return "Changes after submission are not allowed in this round."
    return None


def get_round(round_id):
    round_ = SubmissionRound.objects.filter(pk=round_id, published=True).first()
    if not round_:
        raise ValidationError({"round": ["That submission round does not exist."]})
    return round_


def editable_project(user, round_id):
    """Row-locked project for a write, after membership and deadline checks."""
    me = membership(user)
    round_ = get_round(round_id)
    project = Project.objects.select_for_update().filter(team=me.team, round=round_).first()
    reason = lock_reason(project, round_)
    if reason:
        raise PermissionDenied(reason, code="submission_locked")
    if not project:
        project, _ = Project.objects.get_or_create(team=me.team, round=round_)
        project = Project.objects.select_for_update().get(pk=project.pk)
    return project, round_


def valid_url(value, github=False):
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.hostname or "." not in parsed.hostname or parsed.username:
        return False
    if github:
        return parsed.hostname == "github.com" and bool(re.match(r"^/[\w.-]+/[\w.-]+/?$", parsed.path))
    return True


def clean_data(data):
    out, errors = {}, {}
    for key in FIELDS:
        if key not in data:
            continue
        value = str(data[key] or "").strip()
        if key in TEXT_FIELDS and len(value) > (160 if key == "title" else 8000):
            errors[key] = ["Too long."]
        if key in URL_FIELDS and value and (len(value) > 300 or not valid_url(value, key == "github_url")):
            errors[key] = ["Use a https://github.com/owner/repository address." if key == "github_url" else "Use a full https:// address."]
        out[key] = value
    if errors:
        raise ValidationError(errors)
    return out


@transaction.atomic
def save_draft(user, round_id, data, revision=None):
    project, _ = editable_project(user, round_id)
    if revision is not None and int(revision) != project.revision:
        raise Conflict()
    project.data = {**project.data, **clean_data(data)}
    project.revision += 1
    project.save()
    return project


def live_files(project):
    return project.files.filter(removed_at=None)


@transaction.atomic
def add_file(user, round_id, kind, upload):
    project, round_ = editable_project(user, round_id)
    if live_files(project).count() >= MAX_FILES:
        raise ValidationError({"file": [f"A project can hold at most {MAX_FILES} files."]})
    allowed = [a.lower() for a in round_.allowed_types] or list(storage.TYPES)
    meta = storage.store(upload, storage.private_path("x").parent, allowed, round_.max_file_mb)
    item = ProjectFile.objects.create(project=project, kind=kind, uploaded_by=user, **meta)
    record("submission.file_uploaded", actor=user, target=item.id, team=project.team_id, size=item.size)
    return item


@transaction.atomic
def remove_file(user, file_id):
    item = ProjectFile.objects.filter(pk=file_id, removed_at=None).select_related("project").first()
    if not item or item.project.team_id != membership(user).team_id:
        raise ValidationError({"file": ["That file does not exist."]})
    editable_project(user, item.project.round_id)
    item.removed_at = timezone.now()
    item.save(update_fields=["removed_at", "updated_at"])
    record("submission.file_removed", actor=user, target=item.id)


def missing(project, round_):
    problems = {}
    for key in {"title", *round_.required_fields}:
        if key in FIELDS and not (project.data.get(key) or "").strip():
            problems[key] = ["Required before you can submit."]
    kinds = set(live_files(project).values_list("kind", flat=True))
    lacking = [k for k in round_.required_files if k not in kinds]
    if lacking:
        problems["files"] = [f"Upload the required files: {', '.join(lacking)}."]
    return problems


@transaction.atomic
def submit(user, round_id):
    project, round_ = editable_project(user, round_id)
    had_version = project.versions.exists()
    if had_version and project.state != State.CHANGES_REQUESTED and not round_.allow_resubmission:
        raise PermissionDenied("Resubmission is not allowed in this round.")
    if problems := missing(project, round_):
        raise ValidationError(problems)
    state = State.RESUBMITTED if had_version else State.SUBMITTED
    last = project.versions.first()
    version = SubmissionVersion.objects.create(
        project=project, number=(last.number + 1) if last else 1, data=project.data, status=state, submitted_by=user,
        files=[{"id": str(f.id), "kind": f.kind, "name": f.name, "size": f.size, "sha256": f.sha256} for f in live_files(project)],
    )
    project.state, project.resubmit_until = state, None
    project.revision += 1
    project.save()
    record("submission.submitted", actor=user, target=project.id, version=version.number, round=round_.id)
    for member in project.team.members.exclude(user=None).select_related("user"):
        notify(member.user, "submission", f"Project submitted: version {version.number}",
               f"{project.team.name} submitted \"{project.data.get('title', '')}\" for {round_.name}.")
    return version


@transaction.atomic
def review(request, project_id, state, feedback="", resubmit_until=None):
    """Organiser decision. Never alters what the team submitted."""
    project = Project.objects.select_for_update().filter(pk=project_id).first()
    if not project or not project.versions.exists():
        raise ValidationError({"state": ["Only submitted projects can be reviewed."]})
    if state not in (State.UNDER_REVIEW, State.CHANGES_REQUESTED, State.ACCEPTED, State.REJECTED):
        raise ValidationError({"state": ["Choose a review status."]})
    if state == State.CHANGES_REQUESTED:
        if not feedback.strip():
            raise ValidationError({"feedback": ["Say what needs to change."]})
        if not resubmit_until or resubmit_until <= timezone.now():
            raise ValidationError({"resubmit_until": ["Set a future resubmission deadline."]})
    record("submission.reviewed", request, target=project.id, before=project.state, after=state)
    project.state, project.feedback = state, feedback.strip()
    project.resubmit_until = resubmit_until if state == State.CHANGES_REQUESTED else None
    project.save()
    for member in project.team.members.exclude(user=None).select_related("user"):
        notify(member.user, "submission_review", "Your project status changed",
               f"Status: {state.replace('_', ' ')}. {feedback}".strip())
    return project
