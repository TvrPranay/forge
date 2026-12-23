"""Jobs for the independent AI service. Its output is validated here and never trusted blindly."""
import json
import logging
from datetime import timedelta
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.audit.services import record

from .models import AIEvaluation
from .services import latest_version, normalise, require_rubric, rubric_hash

logger = logging.getLogger("forge.ai")
ACTIVE = ("queued", "processing")
STALE_AFTER = timedelta(minutes=15)


def expire_stale():
    AIEvaluation.objects.filter(status__in=ACTIVE, updated_at__lt=timezone.now() - STALE_AFTER).update(
        status="failed", error="Timed out waiting for the AI service. Retry the job.", updated_at=timezone.now())


@transaction.atomic
def request_evaluation(project, request=None):
    """One job per submission version and rubric. Asking again retries only a failed or incomplete job."""
    expire_stale()
    rubric, version = require_rubric(), latest_version(project)
    job, created = AIEvaluation.objects.select_for_update().get_or_create(
        version=version, rubric_hash=rubric_hash(rubric), defaults={"project": project, "rubric": rubric})
    if not created:
        if job.status not in ("failed", "requires_review"):
            return job
        job.status, job.error, job.report, job.score, job.accepted_by = "queued", "", None, None, None
        job.save()
    record("evaluation.ai_requested", request, target=job.id, project=project.id, version=version.number)
    transaction.on_commit(lambda: enqueue(job.id))
    return job


def enqueue(job_id):
    from tasks.system import run_ai_evaluation
    try:
        run_ai_evaluation.delay(str(job_id))
    except Exception:
        logger.exception("Could not queue AI job %s", job_id)
        AIEvaluation.objects.filter(pk=job_id).update(status="failed", error="The job queue is not available.")


class Retryable(Exception):
    pass


def payload(job):
    base = settings.BACKEND_INTERNAL_URL
    version = job.version
    return {
        "job_id": str(job.id), "callback_url": f"{base}/api/v1/internal/ai/callback", "rubric": job.rubric,
        "project": {k: v for k, v in version.data.items() if v},
        "files": [{"name": f["name"], "kind": f["kind"], "size": f["size"],
                   "url": f"{base}/api/v1/internal/ai/jobs/{job.id}/files/{f['id']}"} for f in version.files],
    }


def send(job_id):
    """Hand one job to the AI service. Raises Retryable for temporary failures."""
    job = AIEvaluation.objects.select_related("version").filter(pk=job_id, status="queued").first()
    if not job:
        return
    job.attempts += 1
    job.started_at = timezone.now()
    job.status = "processing"
    job.save()
    request = Request(f"{settings.AI_AGENT_URL}/api/v1/evaluations", data=json.dumps(payload(job)).encode(), headers={
        "Authorization": f"Bearer {settings.AI_AGENT_SERVICE_TOKEN}", "Content-Type": "application/json",
        "X-Request-ID": job.id.hex})
    try:
        with urlopen(request, timeout=10):
            return
    except HTTPError as error:
        try:
            detail = json.load(error)["error"]
        except Exception:
            detail = {}
        if detail.get("code") == "provider_not_configured" or 400 <= error.code < 500 and error.code != 429:
            fail_job(job.id, detail.get("message") or f"The AI service rejected the request ({error.code}).")
            return
    except (URLError, TimeoutError, OSError):
        pass
    AIEvaluation.objects.filter(pk=job.pk, status="processing").update(status="queued", updated_at=timezone.now())
    raise Retryable()


def fail_job(job_id, message):
    AIEvaluation.objects.filter(pk=job_id, status__in=ACTIVE).update(
        status="failed", error=message[:300], finished_at=timezone.now(), updated_at=timezone.now())


@transaction.atomic
def receive(job_id, body):
    """Apply a callback once. Late or repeated callbacks change nothing."""
    job = AIEvaluation.objects.select_for_update().filter(pk=job_id, status__in=ACTIVE).first()
    if not job:
        return False
    job.finished_at = timezone.now()
    job.usage = body.get("usage") or {}
    if body.get("status") != "completed":
        job.status, job.error = "failed", str(body.get("error") or "The AI service reported a failure.")[:300]
        job.save()
        return True
    report = body.get("report") or {}
    by_id = {c.get("criterion_id"): c for c in report.get("criteria", []) if isinstance(c, dict)}
    scores, criteria, incomplete = {}, [], False
    for c in job.rubric:
        item = dict(by_id.get(c["id"]) or {"missing_evidence": ["The AI returned nothing for this criterion."]})
        score = item.get("suggested_score")
        if not isinstance(score, (int, float)) or isinstance(score, bool) or not 0 <= score <= c["max_score"] or not item.get("evidence"):
            score, incomplete = None, True  # no traceable evidence means no score
        item.update(criterion_id=c["id"], name=c["name"], max_score=c["max_score"], suggested_score=score)
        scores[c["id"]] = score
        criteria.append(item)
    flags = [str(f)[:300] for f in report.get("flags", [])][:20]
    job.report = {"criteria": criteria, "summary": str(report.get("summary", ""))[:4000], "flags": flags,
                  "limitations": [str(x)[:300] for x in report.get("limitations", [])][:40],
                  "model": str(report.get("model", ""))[:80], "provider": str(report.get("provider", ""))[:40],
                  "ai_generated": True, "human_approved": False}
    job.score = normalise(scores, job.rubric)
    job.status = "requires_review" if incomplete or flags or job.score is None else "completed"
    job.save()
    record("evaluation.ai_completed", target=job.id, status=job.status, score=job.score)
    return True
