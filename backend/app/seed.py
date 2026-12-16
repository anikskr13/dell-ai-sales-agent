import json
from datetime import date
from pathlib import Path

from sqlalchemy import select

from .agent import retrieval
from .config import settings
from .database import Session
from .models import KnowledgeChunk, Product, User
from .routes.auth import hasher

CATALOG = Path(__file__).with_name("catalog.json")
APPLE = "https://support.apple.com/en-us/111867"
POLICY = "/api/policy"


def index_chunk(db, key, text, source, product_id=None):
    chunk = db.scalar(select(KnowledgeChunk).where(KnowledgeChunk.key == key))
    if chunk is None:
        chunk = KnowledgeChunk(key=key)
        db.add(chunk)
    if chunk.text != text or chunk.encoder != settings.embedding_model:
        chunk.embedding = retrieval.embed(text)
        chunk.text = text
        chunk.encoder = settings.embedding_model
    chunk.product_id = product_id
    chunk.source_url = source


def seed(db, path=CATALOG):
    manager = db.scalar(select(User).where(User.email == settings.admin_email.lower()))
    if not manager:
        db.add(
            User(
                email=settings.admin_email.lower(),
                password_hash=hasher.hash(settings.admin_password),
                role="admin",
            )
        )
    for item in json.loads(path.read_text()):
        product = db.scalar(select(Product).where(Product.sku == item["sku"]))
        if not product:
            product = Product(sku=item["sku"])
            db.add(product)
        product.name = item["name"]
        product.price_inr = item["price_inr"]
        product.specs = item["specs"]
        product.category = item["category"]
        product.stock_status = item["stock_status"]
        product.source_url = item["source_url"]
        product.verified_at = date.fromisoformat(item["verified_at"])
        db.flush()
        facts = f"{product.name}, {product.category}, {product.specs}, demo INR {product.price_inr}, demo status {product.stock_status}"
        index_chunk(db, product.sku, facts, product.source_url, product.id)
    index_chunk(
        db,
        "macbook",
        "Apple MacBook Air M2 (2022): 13.6-inch display, Apple M2 chip, two Thunderbolt / USB 4 ports. Price unknown. Checked 2026-12-16.",
        APPLE,
    )
    index_chunk(
        db,
        "sales",
        "Independent simulation. Prices and inventory are illustrative. No payments, negotiated discounts, real bookings or shipping.",
        POLICY,
    )
    index_chunk(
        db,
        "contact",
        "Follow-ups require permission. Stop at any time. Sandbox messages only.",
        POLICY,
    )
    db.flush()


if __name__ == "__main__":
    with Session.begin() as db:
        seed(db)
