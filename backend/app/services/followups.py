from datetime import UTC, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import select, or_
from ..config import settings
from ..database import now, Session
from ..models import Customer, Lead, Followup, Escalation, Conversation
from . import sales, email


def business_time(instant):
    local = instant.astimezone(ZoneInfo(settings.timezone))
    if settings.contact_start <= local.hour < settings.contact_end:
        return instant
    if local.hour >= settings.contact_end:
        local += timedelta(days=1)
    return local.replace(
        hour=settings.contact_start, minute=0, second=0, microsecond=0
    ).astimezone(UTC)


def eligible(db, customer, lead):
    if not customer.consent or customer.opted_out_at or lead.stage in sales.CLOSED:
        return False
    return not db.scalar(
        select(Escalation.id).where(
            Escalation.lead_id == lead.id, Escalation.status == "open"
        )
    )


def last_contact(db, customer):
    return db.scalar(
        select(Followup.sent_at)
        .join(Lead)
        .where(Lead.customer_id == customer.id, Followup.status == "sent")
        .order_by(Followup.sent_at.desc())
    )


def schedule(db, profile, lead, suggestion, key):
    if not profile.consent:
        return (
            False,
            "To receive a reminder, turn on follow-ups in Preferences and ask me to remind you.",
        )
    if not eligible(db, profile, lead):
        return False, "Follow-ups are paused for this enquiry."
    jobs = list(db.scalars(select(Followup).where(Followup.lead_id == lead.id)))
    if any(job.status in ("pending", "processing") for job in jobs):
        return False, "A reminder is already queued."
    if sum(job.status in ("sent", "failed") for job in jobs) >= settings.max_attempts:
        return False, "The reminder limit has been reached."
    due = now() + timedelta(hours=suggestion.hours)
    last = last_contact(db, profile)
    if last:
        due = max(due, last + timedelta(hours=settings.min_gap_hours))
    due = business_time(due)
    job = Followup(
        lead_id=lead.id,
        due_at=due,
        channel=profile.preferred_channel,
        reason=suggestion.reason,
        context=suggestion.context,
        idempotency_key=f"reminder-{lead.id}-{key}",
    )
    db.add(job)
    local = due.astimezone(ZoneInfo(settings.timezone))
    return True, f"Reminder scheduled via {job.channel} for {local:%d %b, %H:%M %Z}."


def claim(limit=20):
    with Session.begin() as db:
        current = now()
        due = (Followup.status == "pending") & (Followup.due_at <= current)
        abandoned = (Followup.status == "processing") & (
            Followup.lease_until <= current
        )
        jobs = db.scalars(
            select(Followup)
            .where(or_(due, abandoned))
            .order_by(Followup.due_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        ids = []
        for job in jobs:
            job.status = "processing"
            job.lease_until = current + timedelta(minutes=3)
            ids.append(job.id)
        return ids


def personalize(db, profile, lead, job):
    conversation = db.scalar(
        select(Conversation).where(Conversation.lead_id == lead.id)
    )
    usage = lead.usage or "everyday use"
    budget = f" within the ₹{lead.budget:,.0f} budget" if lead.budget else ""
    topic = conversation.summary or job.context
    return (
        f"Hi {profile.name}, are you still considering a laptop for {usage}{budget}? "
        f"Last discussion: {topic[:250]}\nWould it help to compare the options again? "
        "Return to the demo chat to continue or turn off reminders in Preferences."
    )


def deliver(job_id):
    with Session.begin() as db:
        customer_id = db.scalar(
            select(Lead.customer_id).join(Followup).where(Followup.id == job_id)
        )
        if customer_id is None:
            return
        profile = sales.lock_customer(db, customer_id)
        job = db.scalar(select(Followup).where(Followup.id == job_id).with_for_update())
        if job.status != "processing":
            return
        lead = db.get(Lead, job.lead_id)
        job.lease_until = None
        if not eligible(db, profile, lead):
            job.status = "cancelled"
            return
        current = now()
        due = business_time(max(current, job.due_at))
        last = last_contact(db, profile)
        if last:
            due = business_time(
                max(due, last + timedelta(hours=settings.min_gap_hours))
            )
        if due > current:
            job.status = "pending"
            job.due_at = due
            return
        job.channel = profile.preferred_channel
        job.content = personalize(db, profile, lead, job)
        job.attempts += 1
        try:
            if job.channel == "email":
                email.send_mail(
                    profile.email,
                    "Your laptop shortlist · Simulation",
                    job.content,
                    job.idempotency_key,
                )
        except (OSError, ValueError):
            if job.attempts >= settings.max_attempts:
                job.status = "failed"
                db.add(
                    Escalation(
                        lead_id=lead.id, reason="Sandbox reminder delivery failed"
                    )
                )
            else:
                job.status = "pending"
                job.due_at = business_time(current + timedelta(minutes=2**job.attempts))
            return
        job.sent_at = now()
        job.status = "sent"
