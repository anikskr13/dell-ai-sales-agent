from celery import Celery
from .config import settings
from .services import followups

app = Celery("sales", broker=settings.redis_url)
app.conf.update(
    timezone=settings.timezone,
    task_ignore_result=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={"due-reminders": {"task": "sales.dispatch", "schedule": 15.0}},
)


@app.task(name="sales.dispatch")
def dispatch():
    for job_id in followups.claim():
        deliver.delay(job_id)


@app.task(name="sales.deliver", acks_late=True)
def deliver(job_id):
    followups.deliver(job_id)
