from django.conf import settings
from django.db import models

from common.models import BaseModel

TEXT_FIELDS = ["title", "problem_statement", "description", "solution", "innovation", "tech_stack", "documentation"]
URL_FIELDS = ["github_url", "demo_url", "video_url"]
FIELDS = TEXT_FIELDS + URL_FIELDS
FILE_KINDS = ["presentation", "documentation", "source", "image", "video", "diagram", "other"]


class SubmissionRound(BaseModel):
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    opens_at = models.DateTimeField()
    closes_at = models.DateTimeField()
    required_fields = models.JSONField(default=list, blank=True)
    required_files = models.JSONField(default=list, blank=True)  # file kinds
    allowed_types = models.JSONField(default=list, blank=True)  # extensions
    max_file_mb = models.PositiveIntegerField(default=50)
    allow_edits = models.BooleanField(default=True)
    allow_resubmission = models.BooleanField(default=True)
    published = models.BooleanField(default=False)

    class Meta:
        ordering = ["opens_at"]
        constraints = [models.CheckConstraint(condition=models.Q(closes_at__gt=models.F("opens_at")), name="ck_round_window")]


class Project(BaseModel):
    class State(models.TextChoices):
        DRAFT = "draft"
        SUBMITTED = "submitted"
        UNDER_REVIEW = "under_review"
        CHANGES_REQUESTED = "changes_requested"
        RESUBMITTED = "resubmitted"
        ACCEPTED = "accepted"
        REJECTED = "rejected"

    team = models.ForeignKey("teams.Team", on_delete=models.PROTECT, related_name="projects")
    round = models.ForeignKey(SubmissionRound, on_delete=models.PROTECT, related_name="projects")
    data = models.JSONField(default=dict)
    state = models.CharField(max_length=20, choices=State.choices, default=State.DRAFT, db_index=True)
    feedback = models.TextField(blank=True)
    resubmit_until = models.DateTimeField(null=True, blank=True)  # set when changes are requested
    revision = models.PositiveIntegerField(default=0)  # optimistic lock between teammates

    class Meta:
        constraints = [models.UniqueConstraint(fields=["team", "round"], name="uq_project_team_round")]
        ordering = ["-updated_at"]


class ProjectFile(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="files")
    kind = models.CharField(max_length=20)
    name = models.CharField(max_length=160)
    stored_name = models.CharField(max_length=80, unique=True)
    size = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    content_type = models.CharField(max_length=100)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    # Removed from the working draft; kept on disk when a submitted version refers to it.
    removed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]


class SubmissionVersion(BaseModel):
    """Immutable snapshot of what a team submitted."""

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="versions")
    number = models.PositiveIntegerField()
    data = models.JSONField()
    files = models.JSONField()
    status = models.CharField(max_length=20)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["-number"]
        constraints = [models.UniqueConstraint(fields=["project", "number"], name="uq_version_number")]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise RuntimeError("Submitted versions cannot be changed")
        super().save(*args, **kwargs)
