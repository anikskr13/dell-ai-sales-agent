import json

from sqlalchemy import select

from app.agent import retrieval
from app.models import KnowledgeChunk
from app.seed import CATALOG, seed


def test_auth(client, headers, manager):
    credentials = {"email": "maya@example.test", "password": "demo-only-pass"}
    assert client.post("/api/auth/login", json=credentials).json()["role"] == "customer"
    assert (
        client.post(
            "/api/auth/register", json={**credentials, "name": "Maya"}
        ).status_code
        == 409
    )
    credentials["password"] = "wrong-pass"
    assert client.post("/api/auth/login", json=credentials).status_code == 401
    assert client.get("/api/health").status_code == 200


def test_search_and_reindex(client, db, tmp_path, monkeypatch):
    assert len(client.get("/api/products?budget=70000&usage=coding").json()) == 2
    assert not client.get("/api/products?budget=70000&usage=gaming").json()
    matches = retrieval.catalog(db, 70000, "coding")
    facts = retrieval.knowledge(db, "college laptop", matches)
    assert not any(c["key"] == "G5530" for c in facts)
    calls = []
    monkeypatch.setattr(
        retrieval, "embed", lambda text: calls.append(text) or [0.2] * 384
    )
    seed(db)
    assert not calls
    items = json.loads(CATALOG.read_text())
    items[0]["price_inr"] = 75000
    path = tmp_path / "new.json"
    path.write_text(json.dumps(items))
    seed(db, path)
    db.commit()
    assert len(calls) == 1 and "75000" in calls[0]
    assert len(client.get("/api/products?budget=70000").json()) == 1
    assert len(list(db.scalars(select(KnowledgeChunk)))) == 6
