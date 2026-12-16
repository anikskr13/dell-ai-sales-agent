from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator
from email_validator import validate_email, EmailNotValidError


class Credentials(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        try:
            return validate_email(
                value, check_deliverability=False, test_environment=True
            ).normalized.lower()
        except EmailNotValidError:
            raise ValueError("Please enter a valid email.")


class Registration(Credentials):
    name: str = Field(min_length=1, max_length=80, pattern=r".*\S.*")


class Token(BaseModel):
    access_token: str
    role: Literal["customer", "admin"]


class ProductCard(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sku: str
    name: str
    category: str
    price_inr: Decimal
    specs: dict
    stock_status: str
    source_url: str
    verified_at: date
    price_type: str = "Illustrative demo price"


from datetime import datetime
from pydantic import AwareDatetime


class LeadView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    stage: str
    budget: Decimal | None
    usage: str | None
    requirements: dict
    qualification_reason: str | None
    lost_reason: str | None
    created_at: datetime
    updated_at: datetime
    conversation_id: int
    name: str


class Preferences(BaseModel):
    consent: bool
    preferred_channel: Literal["inbox", "email"]


class Profile(Preferences):
    name: str
    email: str
    leads: list[LeadView]


class ChatInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    conversation_id: int
    message: str = Field(min_length=1, max_length=2000, pattern=r".*\S.*")
    request_id: str = Field(min_length=1, max_length=100)
    confirmation: Literal["order", "consultation"] | None = None
    product_id: int | None = None
    price_inr: Decimal | None = Field(None, ge=0, max_digits=12, decimal_places=2)
    scheduled_at: AwareDatetime | None = None


class ChatReply(BaseModel):
    reply: str
    products: list[ProductCard] = []
    sources: list[dict] = []
    actions: list[str] = []
    lead_stage: str
    conversation_id: int
    retryable: bool = False
    intent: str


class HistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    role: str
    content: str
    request_id: str
    created_at: datetime
    response: ChatReply | None


class InboxItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    content: str
    sent_at: datetime
