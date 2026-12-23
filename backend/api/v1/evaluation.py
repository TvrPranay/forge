"""Judge workspace, evaluation administration and the authenticated AI-service channel."""
import hashlib
import hmac
import json
import time

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import permissions, serializers
from rest_framework.exceptions import AuthenticationFailed, NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.announcements.services import visible_to
from apps.audit.services import record
from apps.authentication.models import Role, User
from apps.evaluation import ai, services
from apps.evaluation.models import AIEvaluation, Assignment, Result
from apps.submissions import services as submissions
from apps.submissions.models import Project, ProjectFile

from .staff import Guarded
from .submissions import project_row, send_file, version_row


def valid(serializer_class, request):
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def evaluation_row(item):
    if not item:
        return None
    return {"state": item.state, "scores": item.scores, "strengths": item.strengths, "weaknesses": item.weaknesses,
            "missing_evidence": item.missing_evidence, "total": item.total, "submitted_at": item.submitted_at,
            "version": item.version_number}


def ai_row(job):
    return {"id": str(job.id), "status": job.status, "score": job.score, "report": job.report, "error": job.error,
            "version": job.version.number, "attempts": job.attempts, "usage": job.usage, "finished_at": job.finished_at,
            "accepted": bool(job.accepted_by_id), "ai_generated": True}


def team_head(project):
    return {"project_id": str(project.id), "team": project.team.name, "team_code": project.team.code,
            "title": project.data.get("title", ""), "round": project.round.name, "status": project.state}


class JudgeDashboardView(Guarded):
    required_permission = "evaluation.score"

    def get(self, request):
        rows = []
        for a in Assignment.objects.filter(judge=request.user).select_related("project__team", "project__round", "evaluation"):
            item = getattr(a, "evaluation", None)
            rows.append({"id": str(a.id), **team_head(a.project), "due_at": a.due_at,
                         "state": item.state if item else "not_started"})
        done = sum(1 for r in rows if r["state"] == "submitted")
        return Response({"assignments": rows, "completed": done, "pending": len(rows) - done,
                         "announcements": [{"id": str(a.id), "title": a.title, "body": a.body} for a in visible_to(request.user)[:5]]})


class JudgeAssignmentView(Guarded):
    required_permission = "evaluation.score"

    def mine(self, request, pk):
        return get_object_or_404(Assignment.objects.select_related("project__team", "project__round", "evaluation"),
                                 pk=pk, judge=request.user)

    def get(self, request, pk):
        a = self.mine(request, pk)
        project = a.project
        version = services.latest_version(project)
        rubric = services.current_rubric()
        job = AIEvaluation.objects.filter(version=version).exclude(status__in=ai.ACTIVE).first()
        return Response({
            **team_head(project), "due_at": a.due_at, "rubric": rubric, "rubric_problem": services.rubric_problem(rubric),
            "submission": version_row(version),
            "versions": [{"number": v.number, "at": v.created_at, "status": v.status} for v in project.versions.all()],
            "feedback": project.feedback,
            "ai": ai_row(job) if job and job.report else None,
            "evaluation": evaluation_row(getattr(a, "evaluation", None)),
        })

    def put(self, request, pk):
        self.mine(request, pk)
        item = services.save_evaluation(request, pk, request.data, submit=request.data.get("submit") is True)
        return Response(evaluation_row(item))


class EvaluationAdminView(Guarded):
    required_permission = "evaluation.view"

    def get(self, request, pk):
        ai.expire_stale()
        project = get_object_or_404(Project.objects.select_related("team", "round"), pk=pk)
        rubric = services.current_rubric()
        assignments = [{"id": str(a.id), "judge_id": str(a.judge_id), "judge": a.judge.full_name or a.judge.email,
                        "due_at": a.due_at, "evaluation": evaluation_row(getattr(a, "evaluation", None))}
                       for a in project.assignments.select_related("judge", "evaluation")]
        totals = [float(a["evaluation"]["total"]) for a in assignments if a["evaluation"] and a["evaluation"]["total"] is not None]
        result = Result.objects.filter(project=project).first()
        data = project_row(project)
        return Response({
            **team_head(project), "rubric": rubric, "rubric_problem": services.rubric_problem(rubric),
            "submission": data["versions"][0] if data["versions"] else None,
            "assignments": assignments,
            "spread": round(max(totals) - min(totals), 2) if len(totals) > 1 else None,
            "ai": [ai_row(j) for j in project.ai_evaluations.select_related("version")],
            "result": None if not result else {
                "score": result.score, "ai_score": result.ai_score, "human_score": result.human_score,
                "adjusted": result.adjusted, "approved_at": result.approved_at, "calculation": result.calculation},
            "history": [{"at": h.created_at, "by": h.actor.email if h.actor else None, "event": h.event, "detail": h.detail}
                        for h in project.score_history.select_related("actor")[:50]],
            "judges": [{"id": str(u.id), "name": u.full_name or u.email}
                       for u in User.objects.filter(role=Role.JUDGE, is_active=True).order_by("full_name")],
        })


class AssignSerializer(serializers.Serializer):
    judge = serializers.UUIDField()
    due_at = serializers.DateTimeField(required=False, allow_null=True)


class TargetSerializer(serializers.Serializer):
    assignment = serializers.UUIDField()
    reason = serializers.CharField(min_length=5, max_length=500, required=False)


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=5, max_length=500)


class AdjustSerializer(ReasonSerializer):
    score = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)


class EvaluationActionView(Guarded):
    @property
    def required_permission(self):
        return "evaluation.approve" if self.kwargs["action"] in ("approve", "adjust") else "evaluation.manage"

    def post(self, request, pk, action):
        project = get_object_or_404(Project, pk=pk)
        if action == "assign":
            d = valid(AssignSerializer, request)
            services.assign(request, pk, d["judge"], d.get("due_at"))
        elif action in ("unassign", "reopen"):
            d = valid(TargetSerializer, request)
            assignment = get_object_or_404(Assignment, pk=d["assignment"], project=project)
            if action == "unassign":
                services.unassign(request, assignment)
            else:
                services.reopen(request, assignment, valid(ReasonSerializer, request)["reason"])
        elif action == "ai":
            ai.request_evaluation(project, request)
        elif action == "accept-ai":
            reason = valid(ReasonSerializer, request)["reason"]
            job = AIEvaluation.objects.filter(project=project, status="requires_review").exclude(score=None).first()
            if not job:
                services.fail("There is no incomplete AI report with a score to accept.")
            job.accepted_by = request.user
            job.save()
            services.history(project, request.user, "ai_report_accepted", score=str(job.score), reason=reason)
            record("evaluation.ai_accepted", request, target=job.id, reason=reason)
        elif action == "flag":
            reason = valid(ReasonSerializer, request)["reason"]
            services.history(project, request.user, "flagged_incomplete", reason=reason)
            record("evaluation.flagged", request, target=project.id, reason=reason)
        elif action == "calculate":
            services.calculate(request, pk)
        elif action == "adjust":
            d = valid(AdjustSerializer, request)
            services.adjust(request, pk, d["score"], d["reason"])
        elif action == "approve":
            services.approve(request, pk)
        else:
            raise NotFound()
        return Response({"message": "Done."})


class ReviewSerializer(serializers.Serializer):
    state = serializers.CharField()
    feedback = serializers.CharField(required=False, allow_blank=True, max_length=4000)
    resubmit_until = serializers.DateTimeField(required=False, allow_null=True)


class ReviewView(Guarded):
    required_permission = "submissions.manage"

    def post(self, request, pk):
        d = valid(ReviewSerializer, request)
        submissions.review(request, pk, d["state"], d.get("feedback", ""), d.get("resubmit_until"))
        return Response({"message": "Review saved."})


class Service(APIView):
    """Calls from the AI service only. No sessions, no cookies."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_classes = []


class CallbackView(Service):
    def post(self, request):
        raw = request.body
        stamp = request.headers.get("x-forge-timestamp", "")
        expected = hmac.new(settings.AI_AGENT_SERVICE_TOKEN.encode(), stamp.encode() + b"." + raw, hashlib.sha256).hexdigest()
        if (not settings.AI_AGENT_SERVICE_TOKEN or not stamp.isdigit() or abs(time.time() - int(stamp)) > 300
                or not hmac.compare_digest(expected, request.headers.get("x-forge-signature", ""))):
            raise AuthenticationFailed("Invalid service signature.")
        try:
            body = json.loads(raw)
            applied = ai.receive(body["job_id"], body)
        except (ValueError, KeyError, TypeError):
            raise serializers.ValidationError({"form": ["Malformed callback."]}) from None
        return Response({"applied": applied})


class JobFileView(Service):
    def get(self, request, job_id, pk):
        token = settings.AI_AGENT_SERVICE_TOKEN
        if not token or not hmac.compare_digest(request.headers.get("authorization", "").encode(), f"Bearer {token}".encode()):
            raise AuthenticationFailed("Invalid service token.")
        job = get_object_or_404(AIEvaluation.objects.select_related("version"), pk=job_id, status__in=ai.ACTIVE)
        if str(pk) not in {f["id"] for f in job.version.files}:
            raise NotFound()
        return send_file(get_object_or_404(ProjectFile, pk=pk))
