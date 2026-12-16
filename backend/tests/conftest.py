import os

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

from app.config import settings

url = make_url(settings.database_url)
if url.database != "sales":
    raise RuntimeError("Tests require the local sales database configuration")
if url.host not in {"localhost", "db", "127.0.0.1"}:
    raise RuntimeError("Refusing to run on a remote database")
settings.database_url = url.set(database="sales_test").render_as_string(
    hide_password=False
)
from app.agent import retrieval
from app.database import Base, Session, engine
from app.main import app
from app.seed import seed


@pytest.fixture(scope="session", autouse=True)
def migrate():
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture()
def db(monkeypatch):
    if not os.getenv("REAL_EMBEDDINGS"):
        monkeypatch.setattr(retrieval, "embed", lambda text: [0.1] * 384)
    with Session() as session:
        assert engine.url.database == "sales_test"
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        seed(session)
        session.commit()
        yield session


@pytest.fixture
def client(db):
    with TestClient(app) as api:
        yield api


def signup(client, name="maya"):
    response = client.post(
        "/api/auth/register",
        json={
            "email": name + "@example.test",
            "password": "demo-only-pass",
            "name": name,
        },
    )
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


@pytest.fixture
def headers(client):
    return signup(client)


@pytest.fixture
def manager(client):
    response = client.post(
        "/api/auth/login",
        json={"email": settings.admin_email, "password": settings.admin_password},
    )
    return {"Authorization": "Bearer " + response.json()["access_token"]}
