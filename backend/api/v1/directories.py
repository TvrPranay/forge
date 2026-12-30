"""What each administrator directory contains. The views in directory.py work for any entry here.

To add a directory: write its row function and one `Directory`. No view changes.
"""
from collections.abc import Callable
from dataclasses import dataclass, field

from django.db.models import QuerySet
from django.utils import timezone

from apps.audit.models import AuditLog
from apps.participants.models import Participant
from apps.payments.models import Payment
from apps.submissions.models import Project
from apps.teams.models import Team


@dataclass(frozen=True)
class Directory:
    permission: str
    queryset: Callable[[], QuerySet]
    row: Callable
    search: list[str]
    sorts: dict[str, str]  # the first is the default
    filters: dict[str, str] = field(default_factory=dict)

    @property
    def default_sort(self):
        return next(iter(self.sorts.values()))


def iso(value):
    return timezone.localtime(value).isoformat(timespec="seconds") if value else ""


def registration_of(team):
    return getattr(team, "registration", None)


def paid_status(team):
    reg = registration_of(team)
    if not reg:
        return ""
    statuses = [p.status for p in reg.payments.all()]
    return "successful" if "successful" in statuses else (statuses[0] if statuses else "")


def participant_row(p):
    return {"id": str(p.id), "participant_id": p.public_id or "", "name": p.full_name, "email": p.email, "phone": p.phone,
            "college": p.college, "course": p.course, "year": p.year, "team": p.team.name, "team_code": p.team.code or "",
            "leader": p.is_leader, "registration": registration_of(p.team).status if registration_of(p.team) else "",
            "payment": paid_status(p.team), "account": "none" if not p.user else "active" if p.user.is_active else "deactivated",
            "account_id": str(p.user_id or ""), "checked_in": iso(p.checked_in_at), "registered": iso(p.created_at)}


def latest_project(team):
    projects = list(team.projects.all())
    return max(projects, key=lambda p: p.updated_at) if projects else None


def team_row(t):
    reg, project = registration_of(t), latest_project(t)
    members = list(t.members.all())
    return {"id": str(t.id), "team_code": t.code or "", "name": t.name,
            "leader": next((m.full_name for m in members if m.is_leader), ""), "members": len(members),
            "college": t.college, "domain": t.domain, "registration": reg.status if reg else "",
            "registration_id": (reg.reference or "") if reg else "", "payment": paid_status(t),
            "project": project.data.get("title", "") if project else "",
            "submission": project.state if project else "not started", "registered": iso(t.created_at)}


def payment_row(p):
    reg = p.registration
    team = reg.team
    return {"id": str(p.id), "transaction": p.payment_id or "", "order": p.order_id, "registration_id": reg.reference or "",
            "team_code": team.code or "", "team": team.name, "leader": team.leader.full_name, "email": team.leader.email,
            "amount_inr": p.amount_paise / 100, "status": p.status, "receipt": p.receipt_number or "",
            "created": iso(p.created_at), "paid": iso(p.paid_at)}


def submission_row(p):
    version = next(iter(p.versions.all()), None)
    return {"id": str(p.id), "team_code": p.team.code or "", "team": p.team.name, "round": p.round.name,
            "title": p.data.get("title", ""), "status": p.state, "version": version.number if version else 0,
            "submitted": iso(version.created_at) if version else "", "updated": iso(p.updated_at)}


def evaluation_row(p):
    result = getattr(p, "result", None)
    assigned = list(p.assignments.all())
    done = sum(1 for a in assigned if getattr(a, "evaluation", None) and a.evaluation.state == "submitted")
    ai = next(iter(p.ai_evaluations.all()), None)
    number = lambda v: "" if v is None else float(v)
    return {"id": str(p.id), "team_code": p.team.code or "", "team": p.team.name, "title": p.data.get("title", ""),
            "round": p.round.name, "judges": f"{done}/{len(assigned)}", "ai_status": ai.status if ai else "not requested",
            "ai_score": number(result.ai_score) if result else "", "human_score": number(result.human_score) if result else "",
            "final_score": number(result.score) if result else "",
            "approval": "approved" if result and result.approved_at else "pending",
            "adjusted": bool(result and result.adjusted)}


def activity_row(e):
    return {"id": e.id, "at": iso(e.created_at), "user": e.actor.email if e.actor else "", "role": e.actor.role if e.actor else "",
            "action": e.action, "module": e.action.split(".")[0], "target": e.target, "ip": e.ip or "",
            "details": ", ".join(f"{k}={v}" for k, v in e.metadata.items())}


def participants():
    return (Participant.objects.select_related("team", "team__registration", "user")
            .prefetch_related("team__registration__payments"))


def teams():
    return Team.objects.select_related("registration").prefetch_related("registration__payments", "members", "projects")


def payments():
    return Payment.objects.select_related("registration__team__leader")


def submissions():
    return Project.objects.select_related("team", "round").prefetch_related("versions")


def evaluations():
    return (Project.objects.exclude(versions=None).select_related("team", "round", "result")
            .prefetch_related("assignments__evaluation", "ai_evaluations"))


def activity():
    return AuditLog.objects.select_related("actor")


DIRECTORIES = {
    "participants": Directory(
        "participants.view", participants, participant_row,
        search=["full_name", "email", "phone", "public_id", "college", "team__name", "team__code"],
        filters={"registration": "team__registration__status", "payment": "team__registration__payments__status"},
        sorts={"registered": "-created_at", "name": "full_name", "team": "team__name"}),
    "teams": Directory(
        "teams.view", teams, team_row,
        search=["name", "code", "college", "members__full_name", "members__email"],
        filters={"registration": "registration__status", "payment": "registration__payments__status", "submission": "projects__state"},
        sorts={"registered": "-created_at", "name": "name", "code": "code"}),
    "payments": Directory(
        "payments.view", payments, payment_row,
        search=["order_id", "payment_id", "receipt_number", "registration__reference", "registration__team__name",
                "registration__team__code", "registration__team__leader__email"],
        filters={"status": "status"},
        sorts={"created": "-created_at", "amount": "-amount_paise"}),
    "submissions": Directory(
        "submissions.view", submissions, submission_row,
        search=["team__name", "team__code", "data__title"],
        filters={"status": "state", "round": "round_id"},
        sorts={"updated": "-updated_at", "team": "team__name"}),
    "evaluations": Directory(
        "evaluation.view", evaluations, evaluation_row,
        search=["team__name", "team__code", "data__title"],
        filters={"round": "round_id"},
        sorts={"team": "team__name", "score": "-result__score"}),
    "activity": Directory(
        "audit.view", activity, activity_row,
        search=["action", "target", "actor__email"],
        filters={"user": "actor__email__iexact", "role": "actor__role", "action": "action", "module": "action__startswith"},
        sorts={"at": "-id"}),
}
