"""Scoring rules. Django alone calculates official scores; AI output is only an input."""
import hashlib
import json
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit.services import record
from apps.authentication.models import Role, User
from apps.submissions.models import Project
from apps.notifications.services import notify

from .models import AIEvaluation, Assignment, Criterion, Evaluation, EvaluationHistory, Result

AI_WEIGHT, HUMAN_WEIGHT = Decimal("0.20"), Decimal("0.80")
TWO = Decimal("0.01")


def fail(message, field="form"):
    raise ValidationError({field: [message]})


def two(value):
    return Decimal(value).quantize(TWO, rounding=ROUND_HALF_UP)


def current_rubric():
    return [{"id": str(c.id), "name": c.name, "description": c.description, "instructions": c.instructions,
             "max_score": c.max_score, "weight": str(c.weight)} for c in Criterion.objects.filter(active=True)]


def rubric_problem(rubric):
    if not rubric:
        return "Add at least one active criterion."
    total = sum(Decimal(c["weight"]) for c in rubric)
    if total != 100:
        return f"Active weights must total 100. They total {total.normalize():f}."
    return None


def require_rubric():
    rubric = current_rubric()
    if problem := rubric_problem(rubric):
        fail(problem, "rubric")
    return rubric


def rubric_hash(rubric):
    return hashlib.sha256(json.dumps(rubric, sort_keys=True).encode()).hexdigest()


def normalise(scores, rubric):
    """Weighted score out of 100 over the criteria that have a score. None if nothing is scored."""
    total = weight = Decimal(0)
    for criterion in rubric:
        value = scores.get(criterion["id"])
        if value is None:
            continue
        w = Decimal(criterion["weight"])
        total += Decimal(str(value)) / criterion["max_score"] * w
        weight += w
    return two(total / weight * 100) if weight else None


def history(project, actor, event, **detail):
    EvaluationHistory.objects.create(project=project, actor=actor, event=event, detail=detail)


def latest_version(project):
    version = project.versions.first()
    if not version:
        fail("This project has not been submitted.")
    return version


def approved(project):
    return Result.objects.filter(project=project, approved_at__isnull=False).exists()


@transaction.atomic
def assign(request, project_id, judge_id, due_at=None):
    project = Project.objects.filter(pk=project_id).first()
    judge = User.objects.filter(pk=judge_id, role=Role.JUDGE, is_active=True).first()
    if not judge:
        fail("Choose an active judge.", "judge")
    latest_version(project)
    if approved(project):
        fail("Final results are approved. Reopen an evaluation before changing judges.")
    item, created = Assignment.objects.get_or_create(project=project, judge=judge, defaults={"due_at": due_at})
    if not created:
        item.due_at = due_at
        item.save(update_fields=["due_at", "updated_at"])
    else:
        Result.objects.filter(project=project).delete()  # the earlier calculation no longer covers every judge
        notify(judge, "judge_assignment", "A project is assigned to you", "Sign in to the judge portal to review it.")
    record("evaluation.assigned", request, target=item.id, judge=judge.id, due=due_at)
    return item


@transaction.atomic
def unassign(request, assignment):
    if Evaluation.objects.filter(assignment=assignment).exists():
        fail("This judge has started scoring, so the assignment stays on record.")
    record("evaluation.unassigned", request, target=assignment.id, judge=assignment.judge_id)
    assignment.delete()


def check_scores(scores, rubric):
    known = {c["id"]: c for c in rubric}
    clean = {}
    for key, entry in scores.items():
        if key not in known or not isinstance(entry, dict):
            fail("Unknown criterion.", "scores")
        score, comment = entry.get("score"), str(entry.get("comment", ""))[:2000]
        if score in (None, ""):
            score = None
        else:
            try:
                score = float(score)
            except (TypeError, ValueError):
                fail(f"{known[key]['name']}: enter a number.", "scores")
            if not 0 <= score <= known[key]["max_score"]:
                fail(f"{known[key]['name']}: use 0 to {known[key]['max_score']}.", "scores")
        clean[key] = {"score": score, "comment": comment}
    return clean


@transaction.atomic
def save_evaluation(request, assignment_id, payload, submit=False):
    judge = request.user
    assignment = Assignment.objects.select_for_update().filter(pk=assignment_id, judge=judge).first()
    if not assignment:
        raise PermissionDenied("That project is not assigned to you.")
    rubric = require_rubric()
    item = Evaluation.objects.filter(assignment=assignment).first() or Evaluation(assignment=assignment)
    if item.state == Evaluation.State.SUBMITTED:
        fail("You have already submitted this evaluation. An evaluation manager can reopen it.")
    if assignment.due_at and timezone.now() > assignment.due_at:
        fail("The deadline for this evaluation has passed.")
    version = latest_version(assignment.project)
    item.scores = check_scores(payload.get("scores") or {}, rubric)
    for field in ("strengths", "weaknesses", "missing_evidence"):
        setattr(item, field, str(payload.get(field, ""))[:4000])
    item.version_number = version.number
    values = {k: v["score"] for k, v in item.scores.items()}
    if submit:
        missing = [c["name"] for c in rubric if values.get(c["id"]) is None]
        if missing:
            fail(f"Score every criterion first: {', '.join(missing)}.", "scores")
        item.state, item.submitted_at, item.rubric = Evaluation.State.SUBMITTED, timezone.now(), rubric
        item.total = normalise(values, rubric)
    item.save()
    if submit:
        history(assignment.project, judge, "evaluation_submitted", judge=judge.full_name, total=str(item.total),
                scores=item.scores, version=version.number)
        record("evaluation.submitted", request, target=item.id, project=assignment.project_id)
    return item


@transaction.atomic
def reopen(request, assignment, reason):
    item = Evaluation.objects.select_for_update().filter(assignment=assignment, state="submitted").first()
    if not item:
        fail("There is no submitted evaluation to reopen.")
    history(assignment.project, request.user, "evaluation_reopened", judge=assignment.judge.full_name,
            previous_total=str(item.total), reason=reason)
    item.state, item.total, item.submitted_at = Evaluation.State.DRAFT, None, None
    item.save()
    _discard_result(assignment.project, request.user)
    notify(assignment.judge, "evaluation_reopened", "An evaluation was reopened for you", reason)
    record("evaluation.reopened", request, target=item.id, reason=reason)


def _discard_result(project, actor):
    result = Result.objects.filter(project=project).first()
    if result:
        history(project, actor, "result_withdrawn", score=str(result.score), approved=bool(result.approved_at))
        result.delete()


def usable_ai(project, version, rubric):
    job = AIEvaluation.objects.filter(version=version, rubric_hash=rubric_hash(rubric)).first()
    if job and job.score is not None and (job.status == "completed" or (job.status == "requires_review" and job.accepted_by_id)):
        return job
    return None


def human_part(project, version, rubric):
    assignments = list(project.assignments.select_related("evaluation", "judge"))
    if not assignments:
        fail("Assign at least one judge.")
    totals = []
    for a in assignments:
        item = getattr(a, "evaluation", None)
        if not item or item.state != "submitted":
            fail(f"Waiting for {a.judge.full_name} to submit.")
        if item.version_number != version.number or rubric_hash(item.rubric) != rubric_hash(rubric):
            fail(f"{a.judge.full_name} scored an older submission or rubric. Reopen that evaluation.")
        totals.append({"judge": a.judge.full_name, "total": item.total})
    return two(sum(t["total"] for t in totals) / len(totals)), totals


@transaction.atomic
def calculate(request, project_id):
    project = Project.objects.select_for_update().get(pk=project_id)
    if approved(project):
        fail("Results are already approved.")
    rubric, version = require_rubric(), latest_version(project)
    human, totals = human_part(project, version, rubric)
    job = usable_ai(project, version, rubric)
    if not job:
        fail("A completed (or accepted) AI evaluation is needed for the 20% AI share. "
             "If AI cannot be run, record a manual adjustment with a reason.")
    score = two(job.score * AI_WEIGHT + human * HUMAN_WEIGHT)
    calculation = {"formula": "0.20 × AI + 0.80 × mean human", "ai": str(job.score), "human": str(human),
                   "judges": [{"judge": t["judge"], "total": str(t["total"])} for t in totals],
                   "score": str(score), "version": version.number, "rubric": rubric, "ai_job": str(job.id)}
    previous = Result.objects.filter(project=project).first()
    result, _ = Result.objects.update_or_create(project=project, defaults={
        "human_score": human, "ai_score": job.score, "score": score, "calculation": calculation, "adjusted": False})
    history(project, request.user, "score_calculated", previous=str(previous.score) if previous else None,
            score=str(score), ai=str(job.score), human=str(human))
    record("evaluation.calculated", request, target=project.id, score=score)
    return result


@transaction.atomic
def adjust(request, project_id, score, reason):
    project = Project.objects.select_for_update().get(pk=project_id)
    rubric, version = require_rubric(), latest_version(project)
    human, _ = human_part(project, version, rubric)
    job = usable_ai(project, version, rubric)
    result = Result.objects.filter(project=project).first() or Result(project=project, calculation={})
    previous = result.score
    result.human_score, result.ai_score = human, job.score if job else None
    result.score, result.adjusted, result.approved_by, result.approved_at = two(score), True, None, None
    result.calculation = {**result.calculation, "adjustment": {
        "previous": None if previous is None else str(previous), "new": str(two(score)), "reason": reason,
        "by": request.user.email, "at": timezone.now().isoformat()}, "version": version.number}
    result.save()
    history(project, request.user, "score_adjusted", previous=None if previous is None else str(previous),
            score=str(result.score), reason=reason)
    record("evaluation.adjusted", request, target=project.id, previous=previous, updated=result.score, reason=reason)
    return result


@transaction.atomic
def approve(request, project_id):
    project = Project.objects.select_for_update().get(pk=project_id)
    result = Result.objects.filter(project=project).first()
    if not result or result.score is None:
        fail("Calculate the score before approving it.")
    version = latest_version(project)
    if result.calculation.get("version") != version.number:
        fail("The project was resubmitted after this calculation. Calculate again.")
    if result.approved_at:
        return result
    result.approved_by, result.approved_at = request.user, timezone.now()
    result.save()
    history(project, request.user, "result_approved", score=str(result.score))
    record("evaluation.approved", request, target=project.id, score=result.score)
    for assignment in project.assignments.select_related("judge"):
        notify(assignment.judge, "evaluation_update", "Results approved", "An organiser approved the result for a project you evaluated.")
    return result
