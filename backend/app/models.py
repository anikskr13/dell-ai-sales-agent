from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)

from .database import Base, now


class Timestamped(Base):
    __abstract__ = True
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime(timezone=True), default=now, nullable=False)


class User(Timestamped):
    __tablename__ = "users"
    email = Column(String(254), unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False, default="customer")
    __table_args__ = (CheckConstraint("role in ('customer','admin')"),)


class Customer(Timestamped):
    __tablename__ = "customers"
    user_id = Column(ForeignKey("users.id"), unique=True, nullable=False)
    name = Column(String(80), nullable=False)
    email = Column(String(254), nullable=False)
    consent = Column(Boolean, default=False, nullable=False)
    preferred_channel = Column(String, default="inbox", nullable=False)
    opted_out_at = Column(DateTime(timezone=True))
    __table_args__ = (CheckConstraint("preferred_channel in ('inbox','email')"),)


class Product(Timestamped):
    __tablename__ = "products"
    sku = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    price_inr = Column(Numeric(12, 2), nullable=False)
    specs = Column(JSON, nullable=False)
    stock_status = Column(String, nullable=False)
    source_url = Column(String, nullable=False)
    verified_at = Column(Date, nullable=False)
    __table_args__ = (
        CheckConstraint("price_inr >= 0"),
        CheckConstraint("stock_status in ('available','unavailable')"),
    )


class KnowledgeChunk(Timestamped):
    __tablename__ = "knowledge_chunks"
    key = Column(String, unique=True, nullable=False)
    product_id = Column(ForeignKey("products.id"), index=True)
    text = Column(Text, nullable=False)
    source_url = Column(String, nullable=False)
    embedding = Column(Vector(384), nullable=False)
    encoder = Column(String, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=now, onupdate=now, nullable=False
    )


class Lead(Timestamped):
    __tablename__ = "leads"
    customer_id = Column(ForeignKey("customers.id"), index=True, nullable=False)
    stage = Column(String, index=True, default="NEW", nullable=False)
    budget = Column(Numeric(12, 2))
    usage = Column(String)
    requirements = Column(JSON, default=dict, nullable=False)
    qualification_reason = Column(Text)
    lost_reason = Column(Text)
    updated_at = Column(
        DateTime(timezone=True), default=now, onupdate=now, nullable=False
    )
    __table_args__ = (
        CheckConstraint("budget >= 0"),
        CheckConstraint(
            "stage in ('NEW','ENGAGED','QUALIFIED','RECOMMENDED','CONVERTED','LOST')"
        ),
    )


class Conversation(Timestamped):
    __tablename__ = "conversations"
    lead_id = Column(ForeignKey("leads.id"), index=True, nullable=False)
    summary = Column(Text, nullable=False, default="")


class Message(Timestamped):
    __tablename__ = "messages"
    conversation_id = Column(ForeignKey("conversations.id"), nullable=False)
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    request_id = Column(String(100), nullable=False)
    input_hash = Column(String)
    response = Column(JSON)
    __table_args__ = (
        UniqueConstraint("conversation_id", "request_id", "role"),
        Index("ix_message_history", "conversation_id", "created_at"),
        CheckConstraint("role in ('customer','assistant')"),
    )


class Order(Timestamped):
    __tablename__ = "orders"
    lead_id = Column(ForeignKey("leads.id"), unique=True, nullable=False)
    product_id = Column(ForeignKey("products.id"), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    status = Column(String, default="simulated", nullable=False)
    idempotency_key = Column(String, unique=True, nullable=False)
    __table_args__ = (
        CheckConstraint("amount >= 0"),
        CheckConstraint("status='simulated'"),
    )


class Appointment(Timestamped):
    __tablename__ = "appointments"
    lead_id = Column(ForeignKey("leads.id"), unique=True, nullable=False)
    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    status = Column(String, default="booked", nullable=False)
    idempotency_key = Column(String, unique=True, nullable=False)
    __table_args__ = (CheckConstraint("status='booked'"),)


class Followup(Timestamped):
    __tablename__ = "followups"
    lead_id = Column(ForeignKey("leads.id"), index=True, nullable=False)
    due_at = Column(DateTime(timezone=True), nullable=False)
    channel = Column(String, nullable=False)
    reason = Column(Text, nullable=False)
    context = Column(Text, nullable=False)
    content = Column(Text)
    status = Column(String, default="pending", nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    lease_until = Column(DateTime(timezone=True))
    sent_at = Column(DateTime(timezone=True))
    idempotency_key = Column(String, unique=True, nullable=False)
    __table_args__ = (
        Index("ix_jobs_due", "status", "due_at"),
        CheckConstraint("channel in ('inbox','email')"),
        CheckConstraint(
            "status in ('pending','processing','sent','failed','cancelled')"
        ),
        CheckConstraint("attempts >= 0"),
    )


class Escalation(Timestamped):
    __tablename__ = "escalations"
    lead_id = Column(ForeignKey("leads.id"), index=True, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String, default="open", nullable=False)
    __table_args__ = (CheckConstraint("status in ('open','resolved')"),)


class InteractionLog(Timestamped):
    __tablename__ = "interaction_logs"
    lead_id = Column(ForeignKey("leads.id"), index=True)
    request_id = Column(String)
    intent = Column(String, nullable=False)
    objections = Column(JSON, default=list, nullable=False)
    products = Column(JSON, default=list, nullable=False)
    actions = Column(JSON, default=list, nullable=False)
    disposition = Column(String, nullable=False)
    model = Column(String, nullable=False)
    tokens_in = Column(Integer, nullable=False)
    tokens_out = Column(Integer, nullable=False)
    latency_ms = Column(Integer, nullable=False)
    estimated_cost = Column(Numeric(14, 9))
    error = Column(String)
    __table_args__ = (Index("ix_log_created", "created_at"),)


class Report(Timestamped):
    __tablename__ = "reports"
    report_date = Column(Date, unique=True, nullable=False)
    metrics = Column(JSON, nullable=False)
    insights = Column(JSON, nullable=False)
    body = Column(Text, nullable=False)
    delivery_status = Column(String, default="pending", nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    retry_at = Column(DateTime(timezone=True), default=now, nullable=False)
    __table_args__ = (
        CheckConstraint("delivery_status in ('pending','sent','failed')"),
    )


class EvaluationRun(Timestamped):
    __tablename__ = "evaluation_runs"
    model = Column(String, nullable=False)
    prompt_version = Column(String, nullable=False)
    metrics = Column(JSON, nullable=False)
