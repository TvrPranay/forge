from django.conf import settings
from django.db import models

from common.models import BaseModel


def percent(field, name):
    """Database rule: an official score is empty or between 0 and 100."""
    return models.CheckConstraint(condition=models.Q(**{f"{field}__isnull": True}) | models.Q(**{f"{field}__range": (0, 100)}), name=name)


class Criterion(BaseModel):
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    instructions = models.TextField(blank=True)
    max_score = models.PositiveIntegerField(default=100)
    weight = models.DecimalField(max_digits=5, decimal_places=2)
    active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "created_at"]
        constraints = [models.CheckConstraint(condition=models.Q(max_score__gt=0, weight__range=(0, 100)), name="ck_criterion_scale")]


class Assignment(BaseModel):
    project = models.ForeignKey("submissions.Project", on_delete=models.PROTECT, related_name="assignments")
    judge = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assignments")
    due_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["due_at", "created_at"]
        constraints = [models.UniqueConstraint(fields=["project", "judge"], name="uq_assignment")]


class Evaluation(BaseModel):
    """One judge's scoring of one assigned project."""

    class State(models.TextChoices):
        DRAFT = "draft"
        SUBMITTED = "submitted"

    assignment = models.OneToOneField(Assignment, on_delete=models.PROTECT, related_name="evaluation")
    state = models.CharField(max_length=10, choices=State.choices, default=State.DRAFT)
    scores = models.JSONField(default=dict)  # {criterion id: {"score": number, "comment": str}}
    strengths = models.TextField(blank=True)
    weaknesses = models.TextField(blank=True)
    missing_evidence = models.TextField(blank=True)
    rubric = models.JSONField(default=list)  # rubric as it was when submitted
    version_number = models.PositiveIntegerField(default=0)  # submission version that was judged
    total = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)  # normalised to 100
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [percent("total", "ck_evaluation_total")]


class EvaluationHistory(models.Model):
    """Append-only trail of submitted scores, reopenings and result changes."""

    project = models.ForeignKey("submissions.Project", on_delete=models.PROTECT, related_name="score_history")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    event = models.CharField(max_length=40)
    detail = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]


class AIEvaluation(BaseModel):
    class Status(models.TextChoices):
        QUEUED = "queued"
        PROCESSING = "processing"
        COMPLETED = "completed"
        FAILED = "failed"
        REQUIRES_REVIEW = "requires_review"

    project = models.ForeignKey("submissions.Project", on_delete=models.PROTECT, related_name="ai_evaluations")
    version = models.ForeignKey("submissions.SubmissionVersion", on_delete=models.PROTECT, related_name="+")
    rubric = models.JSONField()
    rubric_hash = models.CharField(max_length=64)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.QUEUED)
    report = models.JSONField(null=True, blank=True)
    score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    # A manager must accept an incomplete report before its score can count.
    accepted_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    error = models.CharField(max_length=300, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    usage = models.JSONField(default=dict)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["version", "rubric_hash"], name="uq_ai_job"), percent("score", "ck_ai_score")]


class Result(BaseModel):
    project = models.OneToOneField("submissions.Project", on_delete=models.PROTECT, related_name="result")
    human_score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    ai_score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    calculation = models.JSONField(default=dict)
    adjusted = models.BooleanField(default=False)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [percent("score", "ck_result_score"), percent("human_score", "ck_result_human"), percent("ai_score", "ck_result_ai")]
