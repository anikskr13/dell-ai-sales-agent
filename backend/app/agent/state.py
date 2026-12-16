from typing import Literal, TypedDict

from pydantic import BaseModel, Field


class Suggestion(BaseModel):
    hours: int = Field(ge=1, le=720)
    channel: Literal["email", "inbox"]
    reason: str = Field(min_length=1, max_length=300)
    context: str = Field(min_length=1, max_length=500)


class Requirements(BaseModel):
    ram_gb: int | None = Field(None, gt=0, le=1024)
    max_screen_inches: float | None = Field(None, gt=0, le=100)
    notes: str = Field("", max_length=400)


class Analysis(BaseModel):
    intent: Literal[
        "greeting",
        "shop",
        "compare",
        "discount",
        "undecided",
        "clarify",
        "followup",
        "opt_out",
        "human",
        "order",
        "consultation",
        "lost",
        "other",
    ]
    budget: int | None = Field(None, gt=0, le=99999999)
    usage: Literal["student", "coding", "business", "everyday", "gaming"] | None = None
    requirements: Requirements = Field(default_factory=Requirements)
    missing_information: list[str] = []
    objections: list[str] = []
    qualification_reason: str = ""
    proposed_stage: Literal["ENGAGED", "QUALIFIED", "RECOMMENDED", "LOST"] = "ENGAGED"
    proposed_action: Literal[
        "none",
        "search_products",
        "compare_products",
        "get_product_details",
        "schedule_followup",
        "opt_out",
        "escalate_to_human",
        "create_order",
        "book_consultation",
    ] = "none"
    sku: Literal["I3530", "I5440", "G5530"] | None = None
    followup: Suggestion | None = None
    guidance: str = Field(max_length=450)
    summary: str = Field(max_length=600)
    contradictory: bool = False


class SalesState(TypedDict, total=False):
    customer_id: int
    lead_id: int
    messages: list
    requirements: dict
    intent: str
    retrieved_products: list
    sources: list
    proposed_action: str
    tool_result: dict
    reply: str
    error: str
    analysis: Analysis
    actions: list
    response: dict
