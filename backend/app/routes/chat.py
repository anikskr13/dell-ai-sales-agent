import hashlib

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select

from ..agent.graph import run
from ..config import settings
from ..database import get_db
from ..models import Message
from ..schemas import ChatInput, ChatReply
from ..services.sales import lock_customer, owned
from .auth import customer

router = APIRouter()


@router.post("/chat")
def chat(
    body: ChatInput,
    x_demo_failure: bool = Header(False),
    profile=Depends(customer),
    db=Depends(get_db),
) -> ChatReply:
    profile = lock_customer(db, profile.id)
    conversation, lead = owned(db, profile.id, body.conversation_id, lock=True)
    query = select(Message).where(
        Message.conversation_id == conversation.id,
        Message.request_id == body.request_id,
    )
    original = db.scalar(query.where(Message.role == "customer"))
    previous = db.scalar(query.where(Message.role == "assistant"))
    digest = hashlib.sha256(body.model_dump_json().encode()).hexdigest()
    if original and original.input_hash != digest:
        raise HTTPException(409, "Use a new request ID for changed inputs.")
    if previous and not previous.response["retryable"]:
        return previous.response
    if previous and db.scalar(
        select(Message.id).where(
            Message.conversation_id == conversation.id, Message.id > previous.id
        )
    ):
        raise HTTPException(409, "Please send that message again as a new turn.")
    if not original:
        db.add(
            Message(
                conversation_id=conversation.id,
                role="customer",
                request_id=body.request_id,
                content=body.message,
                input_hash=digest,
            )
        )
        db.flush()
    answer = run(
        db, profile, lead, conversation, body, settings.demo_mode and x_demo_failure
    )
    if not previous:
        previous = Message(
            conversation_id=conversation.id,
            role="assistant",
            request_id=body.request_id,
        )
        db.add(previous)
    previous.content = answer["reply"]
    previous.response = answer
    db.commit()
    return answer
