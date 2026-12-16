# Atlas · Dell laptop sales advisor

Independent, AI-assisted engineering assignment for synthetic shoppers. The application uses Groq **openai/gpt-oss-120b**, LangGraph, pgvector, FastAPI, Celery and React. Orders, consultation bookings, INR prices and inventory are simulations. Use invented names, fictional email addresses and a password used only for this demo. Chat text is sent to Groq. Nothing here represents an official Dell offer.

**Local app** [localhost:8080](http://localhost:8080) · [API docs](http://localhost:8000/docs) · [Mailpit](http://localhost:8025)

**Public status** No public URL has been deployed or verified. The [GitHub and Render guide](docs/DEPLOYMENT.md) covers the free preview, SMTP and acceptance checks. No paid services are authorized.

## Run on Windows with Docker Desktop

Use Linux containers, Docker Compose v2 and Python 3.12. Run the commands from the repository root in PowerShell. Keep Docker Desktop running. The current workspace already has a private .env and initialized data.

For a fresh clone only, run `python configure.py`. It creates .env with random demo secrets, a matching local database URL and DEMO_MODE=true. Set GROQ_API_KEY there. Leave the exact LLM_MODEL value in place. The script refuses to overwrite existing settings. The manager is seeded on first boot with ADMIN_EMAIL and ADMIN_PASSWORD. Changing the file does not rotate an existing user's hash.

```powershell
docker compose config --quiet
docker compose up -d --wait db redis mailpit
docker compose build api frontend
docker compose up -d --no-build --wait
docker compose ps
Invoke-RestMethod http://localhost:8080/api/health
```

If the images are already built, the last three commands suffice. If you start with a fresh clone, the first build downloads CPU PyTorch, BGE and other packages and can take time. The tested machine used checksum-verified PyPI wheels as an optional Docker build context because the registry was slow. Its exact backend build command was `docker build --build-context wheelhouse=tmp/wheels -t dell-sales-api:demo backend`. The cache is ignored. A clean build uses PyPI. The initial uncached build was interrupted and replaced with the cached build. Node 26 was used on the host, Node 22 in Docker.

The API entry point runs migrations and seed automatically. For explicit verification or reseeding with files already in the image use the following.

```powershell
docker compose exec -T api alembic upgrade head
docker compose exec -T api python -m app.seed
docker compose exec -T api alembic check
docker compose exec -T api celery -A app.tasks inspect ping
docker compose logs --tail 40 worker beat
```

After editing backend/app/catalog.json, rebuild the API image and recreate api, worker and beat. Leave the SKU stable. To retire a product set stock_status to unavailable. Changed text is reindexed at startup. Recheck /api/products and start a new question. Old cards retain their original price and a price mismatch blocks checkout. Use `docker compose stop` to stop without deleting data. Avoid deleting volumes.

## Live walkthrough

1. Open the local app. Register a fictional shopper. In another browser profile sign in with the manager email and password from .env. Both roles use **Sign in**.
2. Send "I need a laptop for coding." Then "My budget is ₹70,000." Expect a question about budget followed by two sourced cards. Reload, confirm the same transcript and ask "How do these compare with a MacBook Air M2?" Only the sourced 2022 Apple comparison is available.
3. Ask for an unauthorized discount. Check that prices do not change. Select **Review order** and explicitly confirm. Verify the manager timeline and counts. Use a separate enquiry to book a future consultation.
4. In **Preferences** allow reminders, choose inbox or sandbox email, then start a fresh enquiry. Say "I'm interested but undecided, remind me tomorrow." In the manager's **Follow-ups** view select **Demo · Make due now**. Wait for the 15-second poll, then refresh. Check the customer's inbox or Mailpit. Quiet hours and the minimum contact gap still apply. Use a fresh fictional user for each delivery demo.
5. Queue another reminder, say "No further communication" and verify cancellation, including after a reload. Use another new enquiry to ask for a human. Inspect and resolve the escalation. Try mutually exclusive price limits and look for clarification.
6. Use the smoke command below for a controlled outage and retry. The local-only X-Demo-Failure header injects a model failure on a normal chat request. The input survives. Replaying without the header retries it. A duplicate successful ID returns the first result. A real rate-limit retry was also exercised.
7. In **Reports**, generate the local demo snapshot or inspect the existing one. One report is stored per date. Beat runs the previous-day job at 08:00 India time. To invoke that same scheduled task now, use `docker compose exec -T api celery -A app.tasks call sales.daily`. Check Mailpit for sent receipts. **AI evaluation** shows persisted runs and failed cases on the database where the runner executed.

## Tests and evaluation

Create sales_test once on a new database. Skip the createdb command if it already exists. Tests clear only sales_test on the local host or Compose db. Do not point tests at shared infrastructure.

```powershell
docker compose exec -T db createdb -U sales sales_test
docker compose exec -T -e REAL_EMBEDDINGS=1 api python -m pytest -q --tb=short
Set-Location frontend
npm.cmd ci --no-audit --no-fund
npm.cmd test
npm.cmd run build
Set-Location ..
```

The next two commands use the installed API image and mount source to retain JSON results. The first calls Groq and consumes quota. The second compares SQL ordering and semantic ranking. Evaluation transactions roll back individual conversations. The aggregate is committed to evaluation_runs. Reusing a model and version replaces its JSON file, so use --out evaluation/my-run to retain an additional copy.

```powershell
docker compose run --rm --no-deps -v "${PWD}/backend:/app" api python -m evaluation.run_evaluation --models openai/gpt-oss-120b openai/gpt-oss-20b --pause 14 --out evaluation/my-run
docker compose run --rm --no-deps -v "${PWD}/backend:/app" api python -m evaluation.retrieval
```

For the live synthetic workflow, use a host Python environment with the lightweight HTTP client and settings dependencies. The current checkout already has .venv-api. Run the install commands only on a fresh machine.

```powershell
python -m venv .venv-api
.\.venv-api\Scripts\python -m pip install httpx==0.28.1 pydantic-settings==2.10.1 sqlalchemy==2.0.43 "psycopg[binary]==3.2.10"
Set-Location backend
..\.venv-api\Scripts\python -m evaluation.smoke
..\.venv-api\Scripts\python -m evaluation.smoke --sample-only
Set-Location ..
```

Run during the contact window, 09:00 to 20:00 Asia/Kolkata. This intentionally creates fresh synthetic leads, calls Groq, queues reminders and checks the actual deployed-local endpoints through port 8080. The second command saves the daily snapshot to docs/SAMPLE_REPORT.txt. Avoid simultaneous benchmark and smoke runs on low quotas.

## Evidence and limitations

- [Assignment checklist](docs/REQUIREMENTS_CHECKLIST.md) · [Business](docs/BUSINESS.md) · [Architecture](docs/ARCHITECTURE.md) · [Learning guide](docs/LEARNING_GUIDE.md)
- [Evaluation](docs/EVALUATION.md) · [Benchmarks](docs/MODEL_BENCHMARK.md) · [Sample management report](docs/SAMPLE_REPORT.txt) · [Unit economics](docs/UNIT_ECONOMICS.md)
- [Deployment](docs/DEPLOYMENT.md) · [Blueprint](render.yaml) · [Local settings](.env.example) · [Render settings](.env.render.example)

The catalog contains three sourced examples with illustrative prices. General advice and summary text can be wrong. Always check cards and sources. Email is sandbox-only. There is no payment, calendar integration or live Dell inventory. SMTP cannot guarantee exactly-once external delivery. Free hosting can sleep and cannot provide an always-on scheduling guarantee. Browser automation was unavailable during verification. Component tests use jsdom, and HTTP smoke tests run through the real frontend proxy. Manual visual review, wider conversation testing, model-independent claim checking, access controls for a public demo, live inventory and a continuously available job runner remain improvement opportunities. AI tools assisted the implementation. Review, debug and rehearse it independently before presenting.
