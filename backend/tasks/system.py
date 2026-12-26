"""Jobs that combine several domains. A job that belongs to one domain lives in that app's tasks.py."""
from celery import shared_task


@shared_task(name="system.ping")
def ping() -> str:
    """Proves a worker is consuming the queue."""
    return "pong"


@shared_task(name="notifications.dispatch")
def dispatch_notifications() -> int:
    from .broadcasts import dispatch
    return dispatch()
