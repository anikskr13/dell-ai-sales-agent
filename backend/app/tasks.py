from datetime import timedelta

from celery import Celery
from celery.schedules import crontab

from .config import settings
from .database import now
from .services import followups, reports

app = Celery("sales", broker=settings.redis_url)
app.conf.update(
    timezone=settings.timezone,
    task_ignore_result=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "due-reminders": {"task": "sales.dispatch", "schedule": 15.0},
        "daily-report": {"task": "sales.daily", "schedule": crontab(hour=8, minute=0)},
        "retry-reports": {"task": "sales.reports", "schedule": 60.0},
    },
)


@app.task(name="sales.dispatch")
def dispatch():
    for job_id in followups.claim():
        deliver.delay(job_id)


@app.task(name="sales.deliver", acks_late=True)
def deliver(job_id):
    followups.deliver(job_id)


@app.task(name="sales.daily")
def daily():
    reports.generate(now().astimezone(reports.ZONE).date() - timedelta(days=1))
    reports.deliver_pending()


@app.task(name="sales.reports")
def retry_reports():
    # A sleeping free web service may miss the 08:00 tick.
    local = now().astimezone(reports.ZONE)
    if local.hour >= 8:
        reports.generate(local.date() - timedelta(days=1))
    reports.deliver_pending()
