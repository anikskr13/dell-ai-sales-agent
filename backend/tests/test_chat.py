from unittest.mock import Mock
import pytest
from sqlalchemy import select
from app.agent import llm
from app.agent.state import Analysis
from app.models import InteractionLog, Message
from conftest import signup


def analysis(intent="shop", **values):
    return Analysis(
        intent=intent,
        guidance="A larger screen can help with coding.",
        summary="Coding student",
        **values,
    )


@pytest.fixture
def send(client, headers, monkeypatch):
    conversation = client.post("/api/leads", headers=headers).json()["conversation_id"]

    def turn(message, answer=None, key=None, **kwargs):
        if answer:
            monkeypatch.setattr(llm, "complete", Mock(return_value=answer))
        payload = dict(
            message=message,
            conversation_id=conversation,
            request_id=key or message,
            **kwargs,
        )
        result = client.post("/api/chat", headers=headers, json=payload)
        assert result.status_code == 200, result.text
        return result.json()

    turn.id = conversation
    return turn


def test_returning(send, client, headers):
    first = send("coding", analysis(usage="coding"))
    assert "budget" in first["reply"]
    result = send("70000", analysis(budget=70000))
    assert result["lead_stage"] == "RECOMMENDED" and len(result["products"]) == 2
    assert (
        client.get("/api/customers/me", headers=headers).json()["leads"][0]["usage"]
        == "coding"
    )
    path = f"/api/conversations/{send.id}/messages"
    assert len(client.get(path, headers=headers).json()) == 4
    stranger = signup(client, "other")
    assert client.get(path, headers=stranger).status_code == 404
    assert (
        client.post(
            "/api/chat",
            headers=stranger,
            json={"conversation_id": send.id, "message": "hello", "request_id": "1"},
        ).status_code
        == 404
    )
    assert client.get(path).status_code == 401


def test_failure_retry_and_duplicate(send, db, monkeypatch):
    monkeypatch.setattr(
        llm, "complete", Mock(side_effect=llm.ProviderFailure("timeout"))
    )
    assert send("hello")["retryable"]
    assert db.scalar(select(InteractionLog)).error == "timeout"
    result = send("hello", analysis("greeting"))
    assert not result["retryable"] and send("hello") == result
    assert len(list(db.scalars(select(Message)))) == 2


def test_malformed_retries_once(monkeypatch):
    fake = Mock()
    fake.usage.prompt_tokens = 9
    fake.usage.completion_tokens = 4
    fake.model = "openai/gpt-oss-120b"
    fake.choices = [Mock()]
    fake.choices[0].message.content = "bad json"
    client = Mock()
    client.chat.completions.create.return_value = fake
    from contextlib import nullcontext

    monkeypatch.setattr(llm, "Groq", lambda **kw: nullcontext(client))
    monkeypatch.setattr(llm.settings, "groq_api_key", "test")
    usage = llm.meter()
    with pytest.raises(llm.ProviderFailure, match="invalid_output"):
        llm.complete("", {}, Analysis, usage)
    assert usage["tokens_in"] == 18 and client.chat.completions.create.call_count == 2
