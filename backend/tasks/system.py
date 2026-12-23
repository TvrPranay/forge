from celery import shared_task


@shared_task(name="system.ping")
def ping() -> str:
    """Proves a worker is consuming the queue."""
    return "pong"


@shared_task(name="notifications.dispatch")
def dispatch_notifications() -> int:
    from apps.notifications.scheduled import dispatch
    return dispatch()


@shared_task(bind=True, max_retries=3, default_retry_delay=20)
def run_ai_evaluation(self, job_id):
    from apps.evaluation import ai
    try:
        ai.send(job_id)
    except ai.Retryable:
        if self.request.retries >= self.max_retries:
            ai.fail_job(job_id, "The AI service could not be reached. Retry the job later.")
            return
        raise self.retry() from None
