# Local verification on 16 December 2026

The following console output came from the final local smoke run through Nginx at port 8080. Its requests created six additional fictional leads after the report snapshot. A repeated order line is the replay of one successful request. The test asserts an identical reply. The lead count includes partial runs. IDs have gaps from rolled-back evaluation cases.

```text
95 failure NEW []
95 shop ENGAGED []
95 shop ENGAGED []
95 shop RECOMMENDED ['search_products']
95 compare RECOMMENDED ['compare_products']
95 discount RECOMMENDED ['search_products']
95 order CONVERTED ['create_order']
95 order CONVERTED ['create_order']
96 undecided ENGAGED ['schedule_followup']
97 undecided ENGAGED ['schedule_followup']
97 opt_out ENGAGED ['opt_out']
Retrying the same request after 45 seconds
98 clarify ENGAGED []
98 consultation CONVERTED ['book_consultation']
99 human ENGAGED ['escalate_to_human']
100 lost LOST ['close_lead']
Beat and worker delivered sandbox reminder 13
PASS local smoke 23 cohort leads
```

The timeout header is only enabled in local demo mode. The subsequent live retry uses the original request ID. The runner checks consent withdrawal, retained history, source presence, confirmed conversions and Mailpit job status before printing PASS. See [the runner](../backend/evaluation/smoke.py) for exact assertions.

## Other outputs

```text
docker compose exec -T -e REAL_EMBEDDINGS=1 api python -m pytest -q --tb=short
20 passed, 1 warning in 13.52s

docker compose exec -T api alembic check
No new upgrade operations detected.

npm.cmd test
Test Files  1 passed (1)
Tests  2 passed (2)

npm.cmd run build
vite v7.1.7 building for production...
2140 modules transformed.
built in 3.63s
```

The pytest warning concerns Starlette's use of the deprecated anyio.abc.BlockingPortal alias. The frontend was tested with React Testing Library and jsdom. A direct interactive browser session could not be established.

## Persistence checkpoint

Before the final evaluation and six-lead smoke rerun, the counts for leads, messages, orders, reports and evaluation_runs were 17, 68, 3, 2 and 6. After `docker compose restart db redis worker beat api` and `docker compose up --no-build --wait -d`, the same SQL returned 17, 68, 3, 2 and 6. The Celery worker answered ping and the API reported ready.

## Boundaries

Local Docker images used an optional /wheels build context populated with verified PyPI artifacts for faster installation. The CPU weights and ONNX weights were downloaded and checked during builds. Render, external SMTP, production reliability and a human sales demonstration are outside these results.
