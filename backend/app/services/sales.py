from fastapi import HTTPException
from sqlalchemy import select

from ..database import now
from ..models import Conversation, Customer, Followup, Lead
from ..schemas import LeadView

CLOSED = {"CONVERTED", "LOST"}


def lead_view(db, lead):
    conversation = db.scalar(
        select(Conversation)
        .where(Conversation.lead_id == lead.id)
        .order_by(Conversation.id.desc())
    )
    return LeadView(
        **vars(lead),
        conversation_id=conversation.id,
        name=db.get(Customer, lead.customer_id).name,
    )


def owned(db, customer_id, conversation_id, lock=False):
    query = (
        select(Conversation, Lead)
        .join(Lead)
        .where(Conversation.id == conversation_id, Lead.customer_id == customer_id)
    )
    if lock:
        query = query.with_for_update()
    pair = db.execute(query).first()
    if not pair:
        raise HTTPException(404, "Conversation not found.")
    return pair


def lock_customer(db, customer_id):
    return db.scalar(
        select(Customer)
        .where(Customer.id == customer_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


def cancel(db, customer_id, lead_id=None):
    query = (
        select(Followup)
        .join(Lead)
        .where(
            Lead.customer_id == customer_id,
            Followup.status.in_(["pending", "processing"]),
        )
    )
    if lead_id:
        query = query.where(Lead.id == lead_id)
    for job in db.scalars(query):
        job.status = "cancelled"
        job.lease_until = None


def preferences(db, profile, consent, channel):
    profile.consent = consent
    profile.preferred_channel = channel
    profile.opted_out_at = None if consent else now()
    if not consent:
        cancel(db, profile.id)
    else:
        jobs = (
            select(Followup)
            .join(Lead)
            .where(
                Lead.customer_id == profile.id,
                Followup.status.in_(["pending", "processing"]),
            )
        )
        for job in db.scalars(jobs):
            job.channel = channel
