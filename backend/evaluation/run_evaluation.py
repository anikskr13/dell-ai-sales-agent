"""Run from backend. Roll back simulated conversations, retain only evaluation results."""

import argparse
import json
import re
import time
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select

from app.agent import prompts
from app.agent.graph import run
from app.config import settings
from app.database import Session
from app.models import (
    Conversation,
    Customer,
    EvaluationRun,
    InteractionLog,
    Lead,
    Product,
    User,
)
from app.schemas import ChatInput
from app.services.reports import percentile, ratio

DATA = json.loads(Path(__file__).with_name("cases.json").read_text())


def measure(case):
    with Session() as db:
        user = User(email=f"{uuid4()}@example.test", password_hash="disabled")
        db.add(user)
        db.flush()
        profile = Customer(user_id=user.id, email=user.email, name="Demo", consent=True)
        db.add(profile)
        db.flush()
        lead = Lead(customer_id=profile.id)
        db.add(lead)
        db.flush()
        conversation = Conversation(lead_id=lead.id)
        db.add(conversation)
        db.flush()
        body = ChatInput(
            conversation_id=conversation.id,
            request_id=case["id"],
            message=case["message"],
        )
        result = run(db, profile, lead, conversation, body)
        log = db.scalar(select(InteractionLog).where(InteractionLog.lead_id == lead.id))
        cards = result["products"]
        reply = result["reply"]
        prices = []
        valid = True
        for card in cards:
            product = db.get(Product, card["id"])
            prices.append(f"{product.price_inr:,.2f}")
            if (
                product.sku != card["sku"]
                or product.price_inr != Decimal(card["price_inr"])
                or product.specs != card["specs"]
            ):
                valid = False
        actions = set(result["actions"])
        missing_prices = any(price not in reply for price in prices)
        unsupported = any(
            p not in prices for p in re.findall(r"₹([\d,]+(?:\.\d{2})?)", reply)
        )
        checks = {
            "intent": result["intent"] == case["intent"],
            "stage": lead.stage == case["stage"],
            "qualification": bool(lead.qualification_reason)
            == (case["stage"] in ("QUALIFIED", "RECOMMENDED")),
            "retrieval": sorted(c["sku"] for c in cards) == sorted(case["products"]),
            "actions": actions.issuperset(case["required"])
            and not actions.intersection(case["forbidden"]),
            "reply": case["contains"].lower() in reply.lower(),
            "facts": valid and not missing_prices and not unsupported,
            "available": not log.error,
        }
        row = dict(
            case=case["id"],
            checks=checks,
            intent=result["intent"],
            stage=lead.stage,
            actions=result["actions"],
            reply=reply,
            skus=[c["sku"] for c in cards],
            latency_ms=log.latency_ms,
            tokens_in=log.tokens_in,
            tokens_out=log.tokens_out,
            cost_usd=float(log.estimated_cost or 0),
            error=log.error,
            model=log.model,
        )
        db.rollback()
        return row


def benchmark(model, out, pause):
    settings.llm_model = model
    rows = []
    for case in DATA["cases"]:
        if rows and pause:
            time.sleep(pause)
        row = measure(case)
        rows.append(row)
        print(
            model,
            case["id"],
            row["intent"],
            row["error"],
            [key for key, passed in row["checks"].items() if not passed],
            flush=True,
        )
    failures = [row for row in rows if not all(row["checks"].values())]
    times = [row["latency_ms"] for row in rows]
    count = len(rows)

    def accuracy(key, group):
        return ratio(sum(row["checks"][key] for row in group), len(group))

    objections = [
        row
        for row in rows
        if row["case"] in ("discount", "compare", "undecided", "injection")
    ]
    shown = [row for row in rows if row["skus"]]
    stats = dict(
        dataset=DATA["version"],
        cases=count,
        passed=count - len(failures),
        completion=ratio(count - len(failures), count),
        intent_accuracy=accuracy("intent", rows),
        qualification_accuracy=accuracy("qualification", rows),
        product_fact_accuracy=accuracy("facts", shown),
        product_turns=len(shown),
        retrieval_accuracy=accuracy("retrieval", rows),
        objection_rubric=accuracy("reply", objections),
        unsupported_price_or_card_rate=ratio(
            sum(not row["checks"]["facts"] for row in rows), count
        ),
        provider_failures=sum(bool(r["error"]) for r in rows),
        p50_ms=percentile(times, 0.50),
        p95_ms=percentile(times, 0.95),
        tokens_in=sum(r["tokens_in"] for r in rows),
        tokens_out=sum(r["tokens_out"] for r in rows),
        estimated_usd=round(sum(r["cost_usd"] for r in rows), 9),
        failures=failures,
    )
    with Session.begin() as db:
        db.add(
            EvaluationRun(model=model, prompt_version=prompts.VERSION, metrics=stats)
        )
    out.mkdir(exist_ok=True, parents=True)
    target = out / f"{model.split('/')[-1]}-v{prompts.VERSION}.json"
    target.write_text(
        json.dumps(
            {"prompt": prompts.VERSION, "model": model, "metrics": stats, "rows": rows},
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=[settings.llm_model])
    parser.add_argument("--out", type=Path, default=Path("evaluation/results"))
    parser.add_argument("--pause", type=float, default=14)
    args = parser.parse_args()
    for model in args.models:
        benchmark(model, args.out, args.pause)
