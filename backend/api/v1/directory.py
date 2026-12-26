"""Views over the directories: search, filter, sort, paginate, edit and export. Definitions: directories.py."""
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
from .directories import DIRECTORIES, activity_row, participant_row
from .staff import Guarded


def spec(request, kind):
    if kind not in DIRECTORIES:
        raise NotFound()
    entry = DIRECTORIES[kind]
    if entry.permission not in capabilities(request.user):
        raise PermissionDenied()
    return entry


def filtered(request, kind):
    directory = spec(request, kind)
    queryset, params = directory.queryset, request.query_params
    rows = queryset()
    if q := params.get("q", "").strip()[:80]:
        condition = Q()
        for field in directory.search:
            condition |= Q(**{f"{field}__icontains": q})
        rows = rows.filter(pk__in=queryset().filter(condition).values("pk"))
    for name, lookup in directory.filters.items():
        if value := params.get(name, "").strip()[:80]:
            try:
                rows = rows.filter(pk__in=queryset().filter(**{lookup: value}).values("pk"))
            except (ValueError, ArithmeticError):
                raise ValidationError({name: ["Invalid filter."]}) from None
    if kind == "activity":
        for name, lookup in (("from", "created_at__date__gte"), ("to", "created_at__date__lte")):
            if day := parse_date(params.get(name, "")):
                rows = rows.filter(**{lookup: day})
    order = directory.sorts.get(params.get("sort"), directory.default_sort)
    return rows.order_by(order, "pk"), directory.row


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
        directory = spec(request, kind)
        if kind == "activity":
            raise NotFound()
        return get_object_or_404(directory.queryset(), pk=pk), directory.row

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
