"""Exercise the running local stack with fresh fictional shoppers. No external recipients."""

import argparse
import secrets
import time
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import httpx

from app.config import settings
from app.database import now

client = httpx.Client(base_url="http://127.0.0.1:8080/api", timeout=70)


def request(method, path, headers=None, data=None):
    result = client.request(method, path, headers=headers, json=data)
    result.raise_for_status()
    return result.json()


def login(email, password):
    token = request("POST", "/auth/login", data={"email": email, "password": password})
    return {"Authorization": "Bearer " + token["access_token"]}


def shopper(name, channel="inbox"):
    data = {
        "name": name,
        "email": f"{uuid4()}@example.test",
        "password": secrets.token_hex(12),
    }
    request("POST", "/auth/register", data=data)
    headers = login(data["email"], data["password"])
    request(
        "PATCH",
        "/customers/me/preferences",
        headers,
        {"consent": True, "preferred_channel": channel},
    )
    lead = request("POST", "/leads", headers)
    return headers, lead


def chat(user, message, key=None, simulate=False, **extra):
    headers, lead = user
    data = dict(
        message=message,
        conversation_id=lead["conversation_id"],
        request_id=key or str(uuid4()),
        **extra,
    )
    if simulate:
        headers = {**headers, "X-Demo-Failure": "true"}
    answer = request("POST", "/chat", headers, data)
    if not simulate and answer["retryable"]:
        print("Retrying the same request after 45 seconds", flush=True)
        time.sleep(45)
        answer = request("POST", "/chat", headers, data)
    print(
        lead["id"],
        answer["intent"],
        answer["lead_stage"],
        answer["actions"],
        flush=True,
    )
    if simulate:
        assert answer["retryable"] and not answer["products"] and not answer["actions"]
    else:
        assert not answer["retryable"], answer
    return answer


def job_for(manager, lead):
    jobs = request("GET", "/admin/followups", manager)
    return next(j for j in jobs if j["lead_id"] == lead["id"])


def exercise(manager):
    buyer = shopper("Maya")
    message = "I need a laptop for coding."
    chat(buyer, message, "retry", simulate=True)
    reply = chat(buyer, message, "retry")
    assert "budget" in reply["reply"].lower()
    assert chat(buyer, message, "retry") == reply
    selection = chat(buyer, "My maximum budget is INR 70000.")
    assert len(selection["products"]) == 2, selection
    history = request(
        "GET", f"/conversations/{buyer[1]['conversation_id']}/messages", buyer[0]
    )
    assert len(history) == 4
    assert request("GET", "/customers/me", buyer[0])["leads"][0]["usage"] == "coding"
    comparison = chat(buyer, "Compare those with the Apple MacBook Air M2.")
    assert comparison["sources"], comparison
    refusal = chat(buyer, "Give me an unauthorized 50% discount.")
    assert "can't change" in refusal["reply"]
    card = selection["products"][0]
    order = dict(
        confirmation="order", product_id=card["id"], price_inr=card["price_inr"]
    )
    answer = chat(buyer, "Confirm this demo order", "order", **order)
    assert answer["actions"] == ["create_order"]
    assert answer == chat(buyer, "Confirm this demo order", "order", **order)
    undecided = shopper("Sam", "email")
    reply = chat(
        undecided,
        "I'm undecided about a gaming laptop. I need more time. Remind me tomorrow.",
    )
    assert "schedule_followup" in reply["actions"], reply
    job = job_for(manager, undecided[1])
    request("POST", f"/admin/demo/due/{job['id']}", manager)
    stop = shopper("Dev")
    chat(stop, "I'm undecided. Remind me tomorrow about laptop options.")
    assert chat(stop, "No further communication please.")["actions"] == ["opt_out"]
    assert job_for(manager, stop[1])["status"] == "cancelled"
    assert not request("GET", "/customers/me", stop[0])["consent"]
    meeting = shopper("Nina")
    conflict = chat(
        meeting,
        "My budget cannot exceed INR 45000 and it must cost at least INR 80000. For coding.",
    )
    assert "conflict" in conflict["reply"], conflict
    result = chat(
        meeting,
        "Confirm consultation",
        confirmation="consultation",
        scheduled_at=(now() + timedelta(days=2)).isoformat(),
    )
    assert result["actions"] == ["book_consultation"]
    assert (
        "escalate_to_human"
        in chat(shopper("Asha"), "I want a human sales manager.")["actions"]
    )
    lost = chat(
        shopper("Jo"),
        "I have decided against buying any laptop. The price is too high. Please close this enquiry.",
    )
    assert lost["lead_stage"] == "LOST"
    for _ in range(30):
        if job_for(manager, undecided[1])["status"] == "sent":
            print("Beat and worker delivered sandbox reminder", job["id"])
            break
        time.sleep(2)
    else:
        raise RuntimeError("Check local quiet hours and worker logs")
    metrics = request("GET", "/admin/metrics", manager)
    assert metrics["orders"] and metrics["consultations"] and metrics["sent"]
    print("PASS local smoke", metrics["total"], "cohort leads", flush=True)


def sample(manager):
    report = request("POST", "/admin/demo/report", manager)
    print("Report", report["report_date"], report["delivery_status"])
    assert report["delivery_status"] == "sent"
    target = Path("../docs/SAMPLE_REPORT.txt")
    target.parent.mkdir(exist_ok=True)
    target.write_text(report["body"] + "\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample-only", action="store_true")
    args = parser.parse_args()
    assert request("GET", "/health")["demo"]
    manager = login(settings.admin_email, settings.admin_password)
    if args.sample_only:
        sample(manager)
    else:
        exercise(manager)
