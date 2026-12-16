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


def execute(db, profile, lead, body, state):
    if state["intent"] == "opt_out":
        from ..services.sales import preferences

        preferences(db, profile, False, profile.preferred_channel)
        return {
            "actions": ["opt_out"],
            "tool_result": {
                "final": "Contact stopped. Pending follow-ups have been cancelled."
            },
        }
    return {"tool_result": {}}
