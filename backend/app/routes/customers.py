from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from ..database import get_db
from ..models import Conversation, Followup, Lead, Message
from ..schemas import HistoryItem, InboxItem, LeadView, Preferences, Profile
from ..services import sales
from .auth import customer

router = APIRouter()


@router.post("/leads", status_code=201)
def create_lead(profile=Depends(customer), db=Depends(get_db)) -> LeadView:
    lead = Lead(customer_id=profile.id)
    db.add(lead)
    db.flush()
    db.add(Conversation(lead_id=lead.id))
    db.commit()
    db.refresh(lead)
    return sales.lead_view(db, lead)


@router.get("/leads/{lead_id}")
def lead_details(
    lead_id: int, profile=Depends(customer), db=Depends(get_db)
) -> LeadView:
    lead = db.get(Lead, lead_id)
    if not lead or lead.customer_id != profile.id:
        raise HTTPException(404, "Lead not found.")
    return sales.lead_view(db, lead)


@router.get("/customers/me")
def me(profile=Depends(customer), db=Depends(get_db)) -> Profile:
    query = (
        select(Lead)
        .where(Lead.customer_id == profile.id)
        .order_by(Lead.updated_at.desc())
    )
    return Profile(
        **vars(profile), leads=[sales.lead_view(db, lead) for lead in db.scalars(query)]
    )


@router.patch("/customers/me/preferences")
def change(
    body: Preferences, profile=Depends(customer), db=Depends(get_db)
) -> Preferences:
    profile = sales.lock_customer(db, profile.id)
    sales.preferences(db, profile, body.consent, body.preferred_channel)
    db.commit()
    return body


@router.get("/customers/me/inbox")
def inbox(profile=Depends(customer), db=Depends(get_db)) -> list[InboxItem]:
    query = (
        select(Followup)
        .join(Lead)
        .where(
            Lead.customer_id == profile.id,
            Followup.status == "sent",
            Followup.channel == "inbox",
        )
    )
    return list(db.scalars(query.order_by(Followup.sent_at.desc())))


@router.get("/conversations/{conversation_id}/messages")
def history(
    conversation_id: int, profile=Depends(customer), db=Depends(get_db)
) -> list[HistoryItem]:
    sales.owned(db, profile.id, conversation_id)
    return list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id)
        )
    )
