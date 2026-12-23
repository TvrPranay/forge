import hashlib
import hmac
import json
import time
from decimal import Decimal

import pytest

from apps.audit.models import AuditLog
from apps.authentication.models import Role
from apps.evaluation import ai
from apps.evaluation.models import AIEvaluation, Assignment, Criterion, EvaluationHistory, Result
from conftest import make_user, signed_in
from test_submissions import submitted_project

pytestmark = pytest.mark.django_db
TOKEN = "s" * 40


@pytest.fixture(autouse=True)
def service(settings, monkeypatch):
    settings.AI_AGENT_SERVICE_TOKEN = TOKEN
    monkeypatch.setattr(ai, "enqueue", lambda job_id: None)


def setup():
    a = Criterion.objects.create(name="Innovation", weight=60, max_score=10, order=1)
    b = Criterion.objects.create(name="Technical", weight=40, max_score=50, order=2)
    project, *_ = submitted_project()
    judge = make_user("judge@example.com", Role.JUDGE)
    manager = signed_in(make_user("m@example.com", Role.EVALUATION_MANAGER))
    return project, str(a.pk), str(b.pk), judge, manager


def act(manager, project, action, body=None):
    return manager.post(f"/api/v1/manage/evaluation/{project.pk}/{action}", body or {}, format="json")


def callback(client, job, criteria, secret=TOKEN, **extra):
    raw = json.dumps({"job_id": str(job.id), "status": "completed", "report": {"criteria": criteria, **extra}}).encode()
    stamp = str(int(time.time()))
    signature = hmac.new(secret.encode(), stamp.encode() + b"." + raw, hashlib.sha256).hexdigest()
    return client.generic("POST", "/api/v1/internal/ai/callback", raw, content_type="application/json",
                          HTTP_X_FORGE_TIMESTAMP=stamp, HTTP_X_FORGE_SIGNATURE=signature)


def criterion(cid, score):
    return {"criterion_id": cid, "suggested_score": score, "evidence": [{"source": "submission:title", "quote": "Nexus mesh"}]}


def score(client, assignment, a, b, x, y, submit=True):
    return client.put(f"/api/v1/judge/assignments/{assignment.pk}",
                      {"scores": {a: {"score": x}, b: {"score": y}}, "submit": submit}, format="json")


def test_full_20_80_flow_with_approval(client):
    project, a, b, judge, manager = setup()
    assert act(manager, project, "assign", {"judge": str(judge.pk)}).status_code == 200
    assignment = Assignment.objects.get()
    judging = signed_in(judge)
    assert judging.get("/api/v1/judge/dashboard").json()["data"]["pending"] == 1
    assert score(judging, assignment, a, b, 11, 10).status_code == 400
    assert score(judging, assignment, a, b, 9, None).status_code == 400
    assert score(judging, assignment, a, b, 9, None, submit=False).status_code == 200
    assert score(judging, assignment, a, b, 9, 30).status_code == 200  # 0.9*60 + 0.6*40 = 78
    assert score(judging, assignment, a, b, 10, 50).status_code == 400  # no second submission
    assert act(manager, project, "calculate").status_code == 400  # no AI yet

    assert act(manager, project, "ai").status_code == 200
    assert act(manager, project, "ai").status_code == 200
    job = AIEvaluation.objects.get()  # idempotent
    criteria = [criterion(a, 5), criterion(b, 45)]  # 0.5*60 + 0.9*40 = 66
    assert callback(client, job, criteria, secret="wrong").status_code == 403
    job.refresh_from_db()
    assert job.status == "queued"
    assert callback(client, job, criteria).json()["data"]["applied"] is True
    assert callback(client, job, [criterion(a, 10), criterion(b, 50)]).json()["data"]["applied"] is False
    job.refresh_from_db()
    assert (job.status, job.score) == ("completed", Decimal("66.00"))
    assert job.report["ai_generated"] and not job.report["human_approved"]

    assert act(manager, project, "calculate").status_code == 200
    result = Result.objects.get()
    assert result.score == Decimal("75.60") and result.approved_at is None  # 0.2*66 + 0.8*78
    assert act(manager, project, "adjust", {"score": "80", "reason": ""}).status_code == 400
    assert act(manager, project, "approve").status_code == 200
    assert act(manager, project, "calculate").status_code == 400
    assert act(manager, project, "adjust", {"score": "80", "reason": "Live demo verified by the panel"}).status_code == 200
    result = Result.objects.get()
    assert result.score == 80 and result.approved_at is None  # adjustments need fresh approval
    assert result.calculation["adjustment"]["previous"] == "75.60"
    assert act(manager, project, "reopen", {"assignment": str(assignment.pk), "reason": "Scored the wrong demo"}).status_code == 200
    assert not Result.objects.exists()
    assert EvaluationHistory.objects.filter(event="score_adjusted").exists()
    assert AuditLog.objects.filter(action="evaluation.approved").exists()


def test_judges_see_only_their_own_work():
    project, a, b, judge, manager = setup()
    act(manager, project, "assign", {"judge": str(judge.pk)})
    other = signed_in(make_user("k@example.com", Role.JUDGE))
    url = f"/api/v1/judge/assignments/{Assignment.objects.get().pk}"
    assert other.get(url).status_code == 404
    assert other.put(url, {"scores": {}}, format="json").status_code == 404
    assert other.get("/api/v1/manage/dashboard").status_code == 403
    assert other.get(f"/api/v1/manage/evaluation/{project.pk}").status_code == 403
    judging = signed_in(judge)
    assert judging.get(f"/api/v1/files/{project.files.get().pk}").status_code == 200
    assert act(judging, project, "approve").status_code == 403


def test_rubric_must_total_100():
    project, *_, manager = setup()
    Criterion.objects.filter(name="Technical").update(weight=30)
    assert "100" in str(act(manager, project, "ai").json()["error"]["details"])


def test_missing_evidence_is_not_scored_and_needs_a_human(client):
    project, a, b, judge, manager = setup()
    act(manager, project, "ai")
    job = AIEvaluation.objects.get()
    callback(client, job, [criterion(a, 5), {"criterion_id": b, "suggested_score": 40, "evidence": []}])
    job.refresh_from_db()
    assert job.status == "requires_review" and job.report["criteria"][1]["suggested_score"] is None
    assert job.score == Decimal("50.00")
    act(manager, project, "assign", {"judge": str(judge.pk)})
    score(signed_in(judge), Assignment.objects.get(), a, b, 8, 40)
    assert act(manager, project, "calculate").status_code == 400
    assert act(manager, project, "accept-ai", {"reason": "Repository is private"}).status_code == 200
    assert act(manager, project, "calculate").status_code == 200


def test_failed_jobs_retry_and_the_agent_gets_only_its_files(client, settings, monkeypatch):
    project, *_, manager = setup()
    act(manager, project, "ai")
    job = AIEvaluation.objects.get()
    settings.AI_AGENT_URL = "http://127.0.0.1:1"
    with pytest.raises(ai.Retryable):
        ai.send(job.id)
    url = f"/api/v1/internal/ai/jobs/{job.id}/files/{project.files.get().pk}"
    assert client.get(url).status_code == 403
    assert client.get(url, HTTP_AUTHORIZATION=f"Bearer {TOKEN}").status_code == 200
    ai.fail_job(job.id, "boom")
    assert client.get(url, HTTP_AUTHORIZATION=f"Bearer {TOKEN}").status_code == 404
    act(manager, project, "ai")
    job.refresh_from_db()
    assert job.status == "queued" and AIEvaluation.objects.count() == 1
