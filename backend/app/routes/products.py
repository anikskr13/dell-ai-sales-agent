from fastapi import APIRouter, Depends, Query

from ..agent.retrieval import catalog
from ..database import get_db
from ..schemas import ProductCard

router = APIRouter()


@router.get("/products")
def products(
    budget: int | None = Query(None, ge=0),
    usage: str | None = None,
    ram: int | None = None,
    screen: float | None = None,
    sku: str | None = None,
    db=Depends(get_db),
) -> list[ProductCard]:
    return catalog(db, budget, usage, ram, screen, sku)


@router.get("/policy")
def policy() -> dict:
    from sqlalchemy import select

    from ..database import Session
    from ..models import KnowledgeChunk

    with Session() as db:
        return {
            "policies": list(
                db.scalars(
                    select(KnowledgeChunk.text).where(
                        KnowledgeChunk.key.in_(["sales", "contact"])
                    )
                )
            )
        }
