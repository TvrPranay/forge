"""Operational directories: search, filter, sort, paginate and export real records."""
import csv
import io

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.announcements.services import live
from apps.audit.models import AuditLog
from apps.audit.services import record
from apps.authentication.models import Role, User
from apps.content.models import EventSetting
from apps.evaluation.models import Evaluation
from apps.participants.models import Participant
from apps.payments.models import Payment
from apps.registrations import services as registrations
from apps.submissions.models import Project, SubmissionRound
from apps.support.models import Ticket
from apps.teams.models import Team
from integrations import razorpay
from permissions.roles import capabilities

from .auth import PHONE
from .staff import Guarded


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


TEAM_RELATED = ["registration__payments", "members", "projects"]

# kind: capability, queryset, row, search fields, filters, sorts (first is default)
DIRECTORIES = {
    "participants": ("participants.view", lambda: Participant.objects.select_related("team", "team__registration", "user")
                     .prefetch_related("team__registration__payments"), participant_row,
                     ["full_name", "email", "phone", "public_id", "college", "team__name", "team__code"],
                     {"registration": "team__registration__status", "payment": "team__registration__payments__status"},
                     {"registered": "-created_at", "name": "full_name", "team": "team__name"}),
    "teams": ("teams.view", lambda: Team.objects.select_related("registration").prefetch_related(*TEAM_RELATED), team_row,
              ["name", "code", "college", "members__full_name", "members__email"],
              {"registration": "registration__status", "payment": "registration__payments__status", "submission": "projects__state"},
              {"registered": "-created_at", "name": "name", "code": "code"}),
    "payments": ("payments.view", lambda: Payment.objects.select_related("registration__team__leader"), payment_row,
                 ["order_id", "payment_id", "receipt_number", "registration__reference", "registration__team__name",
                  "registration__team__code", "registration__team__leader__email"],
                 {"status": "status"}, {"created": "-created_at", "amount": "-amount_paise"}),
    "submissions": ("submissions.view", lambda: Project.objects.select_related("team", "round").prefetch_related("versions"),
                    submission_row, ["team__name", "team__code", "data__title"], {"status": "state", "round": "round_id"},
                    {"updated": "-updated_at", "team": "team__name"}),
    "evaluations": ("evaluation.view", lambda: Project.objects.exclude(versions=None).select_related("team", "round", "result")
                    .prefetch_related("assignments__evaluation", "ai_evaluations"), evaluation_row,
                    ["team__name", "team__code", "data__title"], {"round": "round_id"},
                    {"team": "team__name", "score": "-result__score"}),
    "activity": ("audit.view", lambda: AuditLog.objects.select_related("actor"), activity_row,
                 ["action", "target", "actor__email"],
                 {"user": "actor__email__iexact", "role": "actor__role", "action": "action", "module": "action__startswith"},
                 {"at": "-id"}),
}


def spec(request, kind):
    if kind not in DIRECTORIES:
        raise NotFound()
    entry = DIRECTORIES[kind]
    if entry[0] not in capabilities(request.user):
        raise PermissionDenied()
    return entry


def filtered(request, kind):
    _, queryset, row, search, filters, sorts = spec(request, kind)
    params, rows = request.query_params, queryset()
    if q := params.get("q", "").strip()[:80]:
        condition = Q()
        for field in search:
            condition |= Q(**{f"{field}__icontains": q})
        rows = rows.filter(pk__in=queryset().filter(condition).values("pk"))
    for name, lookup in filters.items():
        if value := params.get(name, "").strip()[:80]:
            try:
                rows = rows.filter(pk__in=queryset().filter(**{lookup: value}).values("pk"))
            except (ValueError, ArithmeticError):
                raise ValidationError({name: ["Invalid filter."]}) from None
    if kind == "activity":
        for name, lookup in (("from", "created_at__date__gte"), ("to", "created_at__date__lte")):
            if day := parse_date(params.get(name, "")):
                rows = rows.filter(**{lookup: day})
    order = sorts.get(params.get("sort"), next(iter(sorts.values())))
    return rows.order_by(order, "pk"), row


class Permitted(Guarded):
    """Any staff session; each directory then checks its own capability."""

    required_permission = "dashboard.view"


class DirectoryView(Permitted):
    def get(self, request, kind):
        rows, row = filtered(request, kind)
        try:
            page = max(1, int(request.query_params.get("page", 1)))
            size = min(100, max(5, int(request.query_params.get("page_size", 15))))
        except ValueError:
            raise ValidationError({"page": ["Invalid page."]}) from None
        total = rows.count()
        return Response({"total": total, "page": page, "page_size": size,
                         "rows": [row(item) for item in rows[(page - 1) * size:page * size]]})


def safe_cell(value):
    text = "" if value is None else str(value)
    # Spreadsheet programs treat these prefixes as formulas.
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


class ExportView(Permitted):
    def get(self, request, kind):
        if "exports.run" not in capabilities(request.user):
            raise PermissionDenied()
        name = {"registrations": "teams"}.get(kind, kind)
        rows, row = filtered(request, name)
        out = io.StringIO()
        writer = None
        count = 0
        for item in rows[:20000]:
            data = row(item)
            data.pop("account_id", None)
            if writer is None:
                writer = csv.DictWriter(out, fieldnames=list(data))
                writer.writeheader()
            writer.writerow({k: safe_cell(v) for k, v in data.items()})
            count += 1
        record("export.created", request, target=kind, rows=count)
        response = HttpResponse("\ufeff" + out.getvalue(), content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="forge-{kind}-{timezone.localdate()}.csv"'
        response["Cache-Control"] = "private, no-store"
        return response


class DashboardView(Permitted):
    def get(self, request):
        can = capabilities(request.user)
        stats = {}
        if "registrations.view" in can or "teams.view" in can:
            stats.update(registrations=Team.objects.filter(registration__status="confirmed").count(),
                         teams=Team.objects.count(),
                         participants=Participant.objects.filter(team__registration__status="confirmed").count(),
                         checked_in=Participant.objects.exclude(checked_in_at=None).count())
        if "payments.view" in can:
            counts = {r["status"]: r["n"] for r in Payment.objects.values("status").annotate(n=Count("id"))}
            paid = Payment.objects.filter(status="successful").aggregate(total=Sum("amount_paise"))["total"] or 0
            stats.update(payments_successful=counts.get("successful", 0), payments_pending=counts.get("pending", 0),
                         payments_failed=counts.get("failed", 0), amount_inr=paid / 100)
        if "submissions.view" in can:
            stats.update(submitted_projects=Project.objects.exclude(versions=None).count(),
                         pending_reviews=Project.objects.filter(state__in=["submitted", "resubmitted", "under_review"]).count())
        if "evaluation.view" in can:
            stats["pending_evaluations"] = Project.objects.exclude(versions=None).exclude(result__approved_at__isnull=False).count()
        if "support.manage" in can:
            stats["open_tickets"] = Ticket.objects.filter(status="open").count()
        now = timezone.now()
        deadlines = [{"label": f"{r.name} closes", "at": r.closes_at} for r in
                     SubmissionRound.objects.filter(published=True, closes_at__gt=now).order_by("closes_at")[:5]]
        activity = []
        if "audit.view" in can:
            activity = [activity_row(e) for e in AuditLog.objects.select_related("actor")[:8]]
        return Response({
            "stats": stats, "deadlines": deadlines, "activity": activity,
            "announcements": [{"title": a.title, "audience": a.audience} for a in live()[:5]],
            "active_announcements": live().count(),
            "pending_settings": EventSetting.objects.filter(confirmed=False).count() if "settings.manage" in can else None,
            "judge_evaluations_submitted": Evaluation.objects.filter(state="submitted").count() if "evaluation.view" in can else None,
        })


class ParticipantEdit(serializers.Serializer):
    full_name = serializers.CharField(max_length=120, required=False)
    phone = serializers.RegexField(PHONE, required=False)
    college = serializers.CharField(max_length=160, required=False, allow_blank=True)
    course = serializers.CharField(max_length=120, required=False, allow_blank=True)
    year = serializers.CharField(max_length=20, required=False, allow_blank=True)
    account_active = serializers.BooleanField(required=False)


class TeamEdit(serializers.Serializer):
    name = serializers.CharField(max_length=60, required=False)
    college = serializers.CharField(max_length=160, required=False, allow_blank=True)
    domain = serializers.CharField(max_length=80, required=False, allow_blank=True)


class RecordView(Permitted):
    def find(self, request, kind, pk):
        _, queryset, row, *_ = spec(request, kind)
        if kind == "activity":
            raise NotFound()
        return get_object_or_404(queryset(), pk=pk), row

    def get(self, request, kind, pk):
        item, row = self.find(request, kind, pk)
        data = {"record": row(item)}
        if kind == "teams":
            data["members"] = [participant_row(m) for m in item.members.all()]
        if kind == "payments":
            data["history"] = [activity_row(e) for e in AuditLog.objects.filter(target=str(item.id))[:20]]
        if kind == "submissions":
            # Organisers see what was submitted. Unsubmitted work stays with the team.
            data["project"] = {"feedback": item.feedback,
                               "versions": [{"number": v.number, "status": v.status, "at": v.created_at, "data": v.data,
                                             "files": v.files, "by": v.submitted_by.full_name}
                                            for v in item.versions.select_related("submitted_by")]}
        return Response(data)

    @transaction.atomic
    def patch(self, request, kind, pk):
        needed = {"participants": "participants.manage", "teams": "teams.manage"}.get(kind)
        if not needed:
            raise PermissionDenied()
        if needed not in capabilities(request.user):
            raise PermissionDenied()
        item, row = self.find(request, kind, pk)
        serializer = (ParticipantEdit if kind == "participants" else TeamEdit)(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        active = data.pop("account_active", None)
        if "name" in data and Team.objects.exclude(pk=item.pk).filter(name__iexact=data["name"]).exists():
            raise ValidationError({"name": ["Another team has that name."]})
        for key, value in data.items():
            setattr(item, key, value)
        item.save()
        if active is not None:
            user = item.user
            if not user or user.role != Role.PARTICIPANT:
                raise ValidationError({"account_active": ["This person has no participant account."]})
            User.objects.filter(pk=user.pk).update(is_active=active, session_version=user.session_version + 1)
            user.is_active = active
            record("account.activated" if active else "account.deactivated", request, target=user.id)
        if data:
            record(f"{kind[:-1]}.updated", request, target=item.id, **data)
        return Response({"record": row(self.find(request, kind, pk)[0])})


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=5, max_length=300)


class ReconcileView(Guarded):
    """A payment becomes successful only if the gateway itself reports a captured payment for the order."""

    required_permission = "payments.reconcile"

    def post(self, request, pk):
        serializer = ReasonSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = get_object_or_404(Payment, pk=pk)
        record("payment.reconcile_requested", request, target=payment.id, reason=serializer.validated_data["reason"])
        captured = next((p for p in razorpay.fetch_order_payments(payment.order_id)
                         if p.get("status") == "captured" and p.get("order_id") == payment.order_id), None)
        if not captured:
            record("payment.reconcile_result", request, target=payment.id, result="no captured payment")
            return Response({"message": "The gateway has no captured payment for this order. Nothing changed."})
        updated = registrations.confirm_payment(payment.order_id, captured["id"], captured["amount"])
        record("payment.reconcile_result", request, target=payment.id, result=updated.status)
        return Response({"message": f"Verified with the gateway. Status: {updated.status}."})
