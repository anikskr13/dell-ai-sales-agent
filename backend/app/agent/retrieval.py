from functools import lru_cache
from sqlalchemy import select, or_
from ..config import settings
from ..models import KnowledgeChunk, Product


@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embedding_model, device="cpu")


def embed(text):
    return (
        encoder()
        .encode(text, normalize_embeddings=True, show_progress_bar=False)
        .tolist()
    )


def catalog(db, budget=None, usage=None, ram=None, screen=None, sku=None):
    query = select(Product).where(Product.stock_status == "available")
    if budget is not None:
        query = query.where(Product.price_inr <= budget)
    if usage == "gaming":
        query = query.where(Product.category == "gaming")
    elif usage and not sku:
        query = query.where(Product.category != "gaming")
    if ram:
        query = query.where(Product.specs["ram_gb"].as_integer() >= ram)
    if screen:
        query = query.where(Product.specs["screen_inches"].as_float() <= screen)
    if sku:
        query = query.where(Product.sku == sku)
    return list(db.scalars(query.order_by(Product.price_inr)))


def knowledge(db, question, products):
    vector = embed(
        "Represent this sentence for searching relevant passages: " + question
    )
    ids = [p.id for p in products]
    query = select(KnowledgeChunk).where(
        or_(KnowledgeChunk.product_id.in_(ids), KnowledgeChunk.product_id.is_(None))
    )
    chunks = db.scalars(
        query.order_by(KnowledgeChunk.embedding.cosine_distance(vector)).limit(5)
    )
    return [{"key": c.key, "text": c.text, "url": c.source_url} for c in chunks]
