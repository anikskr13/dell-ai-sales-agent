"""Measure top-one relevance for three disambiguating prompts."""

import json
from pathlib import Path
from time import perf_counter

from app.agent.retrieval import catalog, embed, knowledge
from app.database import Session

CASES = [
    ("I want a small portable 14 inch laptop", 70000, "I5440"),
    ("I prefer a 15.6 inch FHD 120 Hz display", 70000, "I3530"),
    ("Which laptop has an RTX 4050 for gaming?", 100000, "G5530"),
]


def measure():
    embed("warm up")
    rows = []
    with Session() as db:
        for question, budget, expected in CASES:
            start = perf_counter()
            matches = catalog(db, budget)
            elapsed = perf_counter() - start
            chunks = knowledge(db, question, matches)
            allowed = [p.sku for p in matches]
            best = next((c["key"] for c in chunks if c["key"] in allowed), None)
            rows.append(
                dict(
                    question=question,
                    budget=budget,
                    expected=expected,
                    price_first=matches[0].sku,
                    semantic=best,
                    sql_ms=round(elapsed * 1000, 2),
                    hybrid_ms=round((perf_counter() - start) * 1000, 2),
                )
            )
    target = Path("evaluation/results/retrieval.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(rows, indent=2) + "\n")
    print(rows)


if __name__ == "__main__":
    measure()
