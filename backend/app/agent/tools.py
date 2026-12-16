from sqlalchemy import select
from ..services import sales
from ..database import now
from ..models import Product, Order, Appointment, Escalation
from . import retrieval
from ..schemas import ProductCard


def search_products(db, lead, sku=None):
    req = lead.requirements
    products = retrieval.catalog(
        db,
        lead.budget,
        lead.usage,
        req.get("ram_gb"),
        req.get("max_screen_inches"),
        sku,
    )
    return products[:2]


def get_product_details(db, lead, sku):
    return search_products(db, lead, sku)


def compare_products(db, lead, question, products):
    chunks = retrieval.knowledge(db, question, products)
    return [
        c
        for c in chunks
        if c["key"] == "macbook"
        and any(word in question.lower() for word in ("mac", "apple", "m2"))
    ]


def retrieve(db, lead, analysis, question):
    products = (
        get_product_details(db, lead, analysis.sku)
        if analysis.sku
        else search_products(db, lead)
    )
    sources = []
    if analysis.intent == "compare":
        sources = compare_products(db, lead, question, products)
    else:
        chunks = retrieval.knowledge(db, question, products)
        ranking = [chunk["key"] for chunk in chunks]
        products.sort(
            key=lambda p: ranking.index(p.sku) if p.sku in ranking else len(ranking)
        )
    cards = [ProductCard.model_validate(p).model_dump(mode="json") for p in products]
    return {
        "retrieved_products": cards,
        "sources": sources,
        "actions": [
            "compare_products" if analysis.intent == "compare" else "search_products"
        ],
    }


def opt_out(db, profile):
    sales.preferences(db, profile, False, profile.preferred_channel)
    return "Contact stopped. Pending follow-ups have been cancelled."


def escalate_to_human(db, lead, reason):
    existing = db.scalar(
        select(Escalation).where(
            Escalation.lead_id == lead.id, Escalation.status == "open"
        )
    )
    if not existing:
        db.add(Escalation(lead_id=lead.id, reason=reason))
    sales.cancel(db, lead.customer_id, lead.id)
    return "Your request is in the manager review queue."


def convert(db, lead):
    lead.stage = "CONVERTED"
    sales.cancel(db, lead.customer_id, lead.id)


def create_order(db, lead, body):
    product = db.scalar(
        select(Product).where(Product.id == body.product_id).with_for_update()
    )
    if (
        not product
        or product.stock_status != "available"
        or product.price_inr != body.price_inr
    ):
        return (
            False,
            "Please refresh the product and confirm its current demo price and availability.",
        )
    key = f"order-{lead.id}-{body.request_id}"
    db.add(
        Order(
            lead_id=lead.id,
            product_id=product.id,
            amount=product.price_inr,
            idempotency_key=key,
        )
    )
    convert(db, lead)
    return (
        True,
        f"Simulated order confirmed for {product.name} at ₹{product.price_inr:,.2f}. No payment was taken.",
    )


def book_consultation(db, lead, body):
    if not body.scheduled_at or body.scheduled_at <= now():
        return False, "Please choose a future appointment time."
    key = f"appointment-{lead.id}-{body.request_id}"
    db.add(
        Appointment(
            lead_id=lead.id, scheduled_at=body.scheduled_at, idempotency_key=key
        )
    )
    convert(db, lead)
    return True, f"Simulated consultation booked for {body.scheduled_at.isoformat()}."


def schedule_followup(db, profile, lead, body, suggestion):
    from ..services.followups import schedule

    return schedule(db, profile, lead, suggestion, body.request_id)


def execute(db, profile, lead, body, state):
    a = state["analysis"]
    actions = list(state["actions"])
    result = {}
    if a.intent == "opt_out" or a.proposed_action == "opt_out":
        result["final"] = opt_out(db, profile)
        actions.append("opt_out")
    elif lead.stage in sales.CLOSED:
        result["final"] = (
            "This enquiry is closed. Start a new one to explore another laptop."
        )
    elif a.intent == "human" or a.proposed_action == "escalate_to_human":
        result["final"] = escalate_to_human(db, lead, body.message)
        actions.append("escalate_to_human")
    elif body.confirmation:
        allowed = {"order": create_order, "consultation": book_consultation}
        tool = allowed[body.confirmation]
        success, result["final"] = tool(db, lead, body)
        if success:
            actions.append(tool.__name__)
    elif a.intent == "lost" and a.proposed_stage == "LOST" and not a.contradictory:
        lead.stage = "LOST"
        lead.lost_reason = ", ".join(a.objections) or body.message
        sales.cancel(db, profile.id, lead.id)
        actions.append("close_lead")
        result["final"] = (
            "This enquiry is closed. You can start another whenever you like."
        )
    elif (
        not a.contradictory
        and a.followup
        and (
            a.intent in ("followup", "undecided")
            or a.proposed_action == "schedule_followup"
        )
    ):
        scheduled, result["note"] = schedule_followup(
            db, profile, lead, body, a.followup
        )
        if scheduled:
            actions.append("schedule_followup")
    elif a.intent in ("followup", "undecided") and not profile.consent:
        result["note"] = (
            "Would you like a reminder? Enable follow-ups in Preferences and ask me to remind you."
        )
    return {"actions": actions, "tool_result": result}
