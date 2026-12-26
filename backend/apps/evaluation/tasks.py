from celery import shared_task


@shared_task(name="evaluation.expire_stale", ignore_result=True)
def expire_stale_ai_jobs():
    from .ai import expire_stale
    expire_stale()


@shared_task(name="evaluation.run_ai", bind=True, max_retries=3, default_retry_delay=20)
def run_ai_evaluation(self, job_id):
    from . import ai
    try:
        ai.send(job_id)
    except ai.Retryable:
        if self.request.retries >= self.max_retries:
            ai.fail_job(job_id, "The AI service could not be reached. Retry the job later.")
            return
        raise self.retry() from None
