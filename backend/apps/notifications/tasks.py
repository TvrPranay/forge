from celery import shared_task


@shared_task(name="notifications.deliver", ignore_result=True)
def deliver_notification(note_id):
    from .delivery import deliver
    deliver(note_id)


@shared_task(name="notifications.sweep", ignore_result=True)
def sweep_notifications():
    from .delivery import sweep
    sweep()
