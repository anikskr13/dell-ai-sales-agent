# Atlas · Dell AI Sales Agent

Independent, AI-assisted engineering prototype of an end-to-end AI sales advisor for Dell's laptop line in India. The application combines a **FastAPI** modular monolith, **LangGraph** orchestration, **Groq** inference (`openai/gpt-oss-120b`), **PostgreSQL + pgvector** semantic retrieval, **Celery + Redis** background jobs, and a **React** customer/manager portal.

> **Disclosure:** All customers, INR prices, inventory states, orders, consultation bookings, and email deliveries are synthetic simulations. Nothing in this repository represents an official Dell offer or live commercial service. AI coding tools assisted the implementation, and the evaluation metrics reflect small synthetic test runs rather than real customer satisfaction.

---

## Project overview

Atlas provides two authenticated web workspaces backed by a single PostgreSQL source of truth:

- **Customer Portal (`/`)** — Guided conversational shopping with persistent transcript history, verified product cards, competitor comparison, explicit simulated checkout, consultation booking, consent/channel preferences, and an in-app follow-up inbox.
- **Manager Dashboard (`/`)** — Real-time funnel KPIs, demand/objection charts, lead timelines, follow-up and escalation queues, daily management reports with AI-generated recommendations, and persisted AI evaluation run results.

---

## Business problem

Laptop shoppers must navigate overlapping hardware tiers, memory/display trade-offs, budget ceilings, and competitor comparisons. Unstructured chat assistants often hallucinate prices, fabricate competitor specifications, or repeatedly message undecided leads without consent. Meanwhile, sales teams spend significant manual effort qualifying leads and tracking follow-up outcomes.

Atlas addresses this with:

- **Strict grounding** — Prices, stock status, and specifications come from PostgreSQL records, never model memory.
- **Controlled conversions** — Simulated orders require explicit confirmation of product ID and current catalog price under row locks.
- **Consent-first outreach** — Scheduled follow-ups respect customer opt-in status, preferred channel, quiet hours, minimum contact gaps, and immediate opt-out cancellation.
- **Actionable BI** — Funnel metrics, latency, token usage, and estimated cost are computed deterministically in SQL/Python, with LLM insights restricted to verified metric keys.

---

## Key features

- **Hybrid catalog retrieval:** Hard SQL filtering (stock status, budget ceiling, usage category, RAM, screen size) followed by `pgvector` cosine similarity ranking using `BAAI/bge-small-en-v1.5` embeddings (`Xenova/bge-small-en-v1.5` quantized ONNX in the compact deployment profile).
- **Stateful LangGraph agent:** Loads conversation history and summary, classifies intent/requirements via strict Pydantic-validated structured output, executes allowlisted backend tools, and persists turn telemetry (`InteractionLog`).
- **Safety and idempotency:** Request-ID deduplication with payload-hash verification, row-level customer/lead locking to prevent concurrent double-booking or conflicting outcomes, unauthorized discount refusal, and deterministic fallback on provider failure.
- **Autonomous follow-ups & daily reporting:** Celery Beat and workers claim due follow-up jobs using `FOR UPDATE SKIP LOCKED` with 3-minute leases, enforce contact windows (`09:00–20:00 Asia/Kolkata`), deliver via in-app inbox or sandbox SMTP, and generate daily cohort reports at `08:00 Asia/Kolkata`.
- **Evaluation & benchmarking suite:** Versioned synthetic test cases, multi-model benchmark runner (`120B` vs `20B`), retrieval comparison script, and an end-to-end HTTP smoke test suite.

---

## Technology stack

| Layer | Technology |
|---|---|
| **Frontend** | React 19, Vite 7, Tailwind CSS, Axios, Recharts |
| **Backend API** | Python 3.12, FastAPI, Pydantic / Pydantic Settings, Uvicorn |
| **Database & Search** | PostgreSQL 16, `pgvector`, SQLAlchemy 2, Alembic |
| **AI & Embeddings** | Groq API (`openai/gpt-oss-120b`), LangGraph, `sentence-transformers` (`BAAI/bge-small-en-v1.5`), ONNX Runtime (Render profile) |
| **Background Jobs & Mail** | Celery 5.5, Celery Beat, Redis 7, Mailpit (local sandbox SMTP) / Mailtrap Sandbox (Render profile) |
| **Auth & Security** | Argon2 (`argon2-cffi`), JWT (`pyjwt`, HS256) |
| **Testing** | Pytest, FastAPI TestClient, Vitest, React Testing Library (`jsdom`) |

---

## System architecture

PostgreSQL owns all durable business state (users, profiles, catalog, embeddings, leads, messages, orders, appointments, follow-ups, escalations, interaction logs, reports, and evaluation runs). Redis serves strictly as the Celery message broker. The LLM proposes structured intents and actions, while validated Python functions enforce business rules and execute database writes.

```mermaid
flowchart LR
  Shop[Customer Portal] --> API[FastAPI Monolith]
  Admin[Manager Dashboard] --> API
  API --> G[LangGraph Agent]
  G --> L[Groq API]
  G --> T[Validated Sales Tools]
  T --> DB[(PostgreSQL + pgvector)]
  API --> DB
  B[Celery Beat] --> Q[Redis Broker]
  Q --> W[Celery Worker]
  W --> DB
  W --> R[Reporting Service]
  R --> DB
  R --> L
  W --> M[Mailpit / Sandbox SMTP]
  R --> M
  Eval[Evaluation CLI] --> G
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the ER diagram, concurrency locking strategy, and job lease mechanics.

---

## Repository structure

```text
dell-ai-sales-agent/
├── backend/
│   ├── app/
│   │   ├── agent/              # LangGraph flow, LLM client, prompts, ONNX/BGE retrieval, tools
│   │   ├── routes/             # FastAPI routers (auth, products, customers, chat, admin)
│   │   ├── services/           # Sales transactions, leased follow-ups, reporting, SMTP adapter
│   │   ├── catalog.json        # Sourced Dell demo catalog (3 models, illustrative INR prices)
│   │   ├── config.py           # Pydantic settings
│   │   ├── database.py         # SQLAlchemy engine & session dependency
│   │   ├── main.py             # FastAPI app, CORS, health probe, static mount
│   │   ├── models.py           # Relational & pgvector ORM models
│   │   ├── schemas.py          # Request/response schemas
│   │   ├── seed.py             # Idempotent catalog, knowledge chunk & admin seeder
│   │   └── tasks.py            # Celery tasks & Beat schedule
│   ├── deploy/                 # Model download scripts & single-container Render startup
│   ├── evaluation/             # Synthetic cases, benchmark runner, retrieval test, HTTP smoke suite
│   │   └── results/            # Persisted JSON benchmark & retrieval measurements
│   ├── migrations/             # Alembic environment & initial pgvector schema migration
│   ├── tests/                  # Backend unit/integration tests (Pytest)
│   ├── Dockerfile              # Local Compose API/worker image
│   ├── Dockerfile.render       # Single-container Render preview image
│   ├── requirements.txt        # Full local/Compose Python dependencies
│   └── requirements-render.txt # Compact ONNX deployment dependencies
├── frontend/
│   ├── src/
│   │   ├── components/         # ChatMessage, MetricCard, ProductCard
│   │   ├── pages/              # CustomerChat, AdminDashboard, LeadDetails, Reports
│   │   ├── api.js              # Axios client & formatters
│   │   └── App.jsx             # Role-aware auth & workspace router
│   ├── tests/                  # Frontend component tests (Vitest + jsdom)
│   ├── Dockerfile              # Nginx + Vite production build
│   └── nginx.conf              # SPA routing & /api reverse proxy
├── docs/                       # Supporting technical, evaluation, and deployment documentation
├── .env.example                # Local environment template
├── .env.render.example         # Render Blueprint environment template
├── configure.py                # One-time local .env generator with random demo secrets
├── docker-compose.yml          # 7-service local stack (db, redis, mailpit, api, worker, beat, frontend)
└── render.yaml                 # Render free-tier Blueprint
```

---

## Local installation and execution

### Prerequisites

- **Docker** with Linux containers and **Docker Compose v2**
- **Python 3.12+** (to generate `.env` and optionally run the host-side HTTP smoke suite)
- **Groq API key** with access to `openai/gpt-oss-120b`

### Setup and startup

1. **Clone the repository and generate a local `.env`:**

   ```bash
   git clone https://github.com/anikskr13/dell-ai-sales-agent.git
   cd dell-ai-sales-agent
   python configure.py
   ```

   `configure.py` creates `.env` from `.env.example` with randomized demo passwords/secrets, `DEMO_MODE=true`, and local Compose connection strings (refusing to overwrite an existing `.env`).

2. **Add your Groq API key to `.env`:**

   Open `.env` and set `GROQ_API_KEY=<your-key>`. Keep `LLM_MODEL=openai/gpt-oss-120b`. Note the generated `ADMIN_PASSWORD` in `.env` for manager sign-in.

3. **Build and start the stack:**

   ```bash
   docker compose config --quiet
   docker compose up -d --wait db redis mailpit
   docker compose build api frontend
   docker compose up -d --no-build --wait
   docker compose ps
   ```

   > The first `api` build downloads CPU PyTorch and the `BAAI/bge-small-en-v1.5` model weights, which can take several minutes depending on network speed.

4. **Verify health and local endpoints:**

   - **Application UI:** [http://localhost:8080](http://localhost:8080)
   - **API Swagger Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
   - **Mailpit Sandbox Inbox:** [http://localhost:8025](http://localhost:8025)
   - **Health Check:** `GET http://localhost:8080/api/health`

5. **Optional database, worker, and catalog checks:**

   The API container runs `alembic upgrade head` and `python -m app.seed` automatically on startup. To verify or invoke them explicitly:

   ```bash
   docker compose exec -T api alembic check
   docker compose exec -T api celery -A app.tasks inspect ping
   docker compose logs --tail 40 worker beat
   ```

   If you modify `backend/app/catalog.json`, keep existing SKUs stable (mark retired items `stock_status: "unavailable"`), rebuild the `api` image, and recreate `api`, `worker`, and `beat`. Changed product text is re-embedded on startup, while existing chat cards preserve historical prices and checkout blocks stale-price submissions. Stop services without deleting data using `docker compose stop`.

---

## Application walkthrough

1. **Dual-role sign-in:** Open [http://localhost:8080](http://localhost:8080) and register a fictional shopper account. In a separate browser profile or private window, sign in as manager using `ADMIN_EMAIL` (`manager@example.test`) and `ADMIN_PASSWORD` from `.env`.
2. **Qualification and grounded recommendations:** Send `"I need a laptop for coding."`, followed by `"My budget is ₹70,000."` The agent asks for missing budget criteria, then returns two sourced product cards (`Inspiron 14 5440` and `Inspiron 15 3530`). Reload the page to confirm transcript persistence, then ask `"How do these compare with a MacBook Air M2?"` to verify sourced competitor comparison.
3. **Price protection and simulated conversion:** Request an unauthorized discount (e.g., 50% off) and verify refusal with unchanged catalog prices. Click **Review order** and explicitly confirm to place a simulated order, then verify the updated funnel count and timeline in the Manager Dashboard. Start a separate enquiry to test consultation booking.
4. **Consent-aware follow-up delivery:** Under **Preferences**, enable reminders (in-app inbox or email), start a new enquiry, and say `"I'm interested but undecided, remind me tomorrow."` In the manager **Follow-ups** view, click **Demo · Make due now** (active during `09:00–20:00 Asia/Kolkata` when `DEMO_MODE=true`), wait for the 15-second Beat poll, and check the customer inbox or Mailpit (`http://localhost:8025`). Use a fresh shopper account for subsequent delivery tests due to the 24-hour minimum contact gap.
5. **Opt-out, escalation, and clarification:** Queue another reminder, send `"No further communication"`, and verify immediate cancellation of pending follow-ups and persisted opt-out across reloads. In a new enquiry, ask for a human agent and resolve the escalation from the manager portal. Test contradictory constraints (e.g., conflicting price limits) to confirm clarification without overwriting lead state.
6. **Provider failure recovery and idempotency:** Send an authenticated `POST /api/chat` request with header `X-Demo-Failure: true` (available when `DEMO_MODE=true`), then replay the exact same payload and `request_id` without the failure header. Confirm the input is preserved, recovery succeeds, and no duplicate assistant turns or orders are created.
7. **Automated reporting and evaluation view:** In **Reports**, inspect the existing daily snapshot or trigger a demo snapshot (`docker compose exec -T api celery -A app.tasks call sales.daily` invokes the daily task directly), and verify delivery in Mailpit. Open **AI evaluation** to inspect persisted benchmark runs and case details.

---

## Testing and evaluation results

### Running the test suites

Create the isolated `sales_test` database once before running backend tests:

```bash
docker compose exec -T db createdb -U sales sales_test
docker compose exec -T -e REAL_EMBEDDINGS=1 api python -m pytest -q --tb=short
```

Frontend unit tests and production build:

```bash
cd frontend
npm ci --no-audit --no-fund
npm test
npm run build
cd ..
```

Optional benchmark, retrieval, and live HTTP smoke runs (evaluation and smoke commands call Groq and consume API quota):

```bash
# Multi-model benchmark & retrieval comparison
docker compose run --rm --no-deps -v "${PWD}/backend:/app" api python -m evaluation.run_evaluation --models openai/gpt-oss-120b openai/gpt-oss-20b --pause 14 --out evaluation/my-run
docker compose run --rm --no-deps -v "${PWD}/backend:/app" api python -m evaluation.retrieval

# Live HTTP end-to-end smoke suite against port 8080 (run during 09:00-20:00 Asia/Kolkata)
python -m venv .venv-api
./.venv-api/Scripts/python -m pip install httpx==0.28.1 pydantic-settings==2.10.1 sqlalchemy==2.0.43 "psycopg[binary]==3.2.10"
cd backend
../.venv-api/Scripts/python -m evaluation.smoke
../.venv-api/Scripts/python -m evaluation.smoke --sample-only
cd ..
```

### Observed results

| Suite | Scope & Conditions | Observed Result |
|---|---|---|
| **Backend Pytest** | `REAL_EMBEDDINGS=1`, mocked Groq, isolated `sales_test` DB | **20 passed** (1 deprecation warning in Starlette `TestClient`) |
| **Frontend Vitest + Build** | React Testing Library (`jsdom`) + Vite production bundle | **2 passed**, production build succeeded (`2140 modules`) |
| **Live HTTP Smoke Suite** | Real Groq `120B`, Compose stack via Nginx `:8080` | **7/7 mandatory scenarios passed** (`PASS local smoke 23 cohort leads`), restart persistence verified |
| **Model Benchmark (v1.3)** | 11 synthetic cases, `openai/gpt-oss-120b` | **11/11** all checks, p50 `1,112 ms`, p95 `6,062 ms`, \$0.00622 est. |
| **Paired Benchmark (v1.2)** | 11 synthetic cases, `120B` vs `20B` (14s pacing) | `120B`: **11/11** (0 failures) vs `20B`: **8/11** (2 HTTP 400 errors) |
| **Retrieval Comparison** | 3 distinct-intent prompts over budget-filtered pool | Hybrid SQL + `BGE`: **3/3** intended SKU first vs SQL price-first: **1/3** |

---

## Documentation links

- [Business Overview & Funnel Definitions](docs/BUSINESS.md)
- [System Architecture & Concurrency Design](docs/ARCHITECTURE.md)
- [Model Selection & Retrieval Benchmarks](docs/MODEL_BENCHMARK.md)
- [Evaluation Methodology & Failure Analysis](docs/EVALUATION.md)
- [Unit Economics & Cost Projections](docs/UNIT_ECONOMICS.md)
- [Local Verification Log](docs/LOCAL_VERIFICATION.md)
- [Sample Generated Management Report](docs/SAMPLE_REPORT.txt)
- [Requirements Traceability Checklist](docs/REQUIREMENTS_CHECKLIST.md)
- [Render Deployment Runbook](docs/DEPLOYMENT.md)
- Configuration templates: [.env.example](.env.example), [.env.render.example](.env.render.example), [render.yaml](render.yaml)

---

## Deployment status

- **Local Docker Compose:** Fully built, migrated, seeded, and verified end-to-end.
- **Public Cloud Deployment:** **Pending.** No public URL has been provisioned or verified yet. A zero-cost [Render Blueprint](render.yaml) (`backend/Dockerfile.render` with single-container process supervision and quantized ONNX BGE) passed schema validation and local memory-capped (`512 MiB`) testing (`364.6 MiB` post-chat RSS), but live Render provisioning, remote Mailtrap sandbox SMTP delivery, and public HTTPS verification remain to be executed by the repository owner.

---

## Known limitations

- **Synthetic scope:** Catalog includes 3 Dell demo models with illustrative INR prices; there is no payment gateway, calendar sync, or live Dell inventory feed.
- **Catalog & claim boundaries:** Only the seeded Apple MacBook Air M2 comparison is supported; unverified general model text should always be cross-checked against sourced product cards.
- **Email delivery semantics:** Uses sandbox mailboxes (`Mailpit` locally / `Mailtrap` in Render config). SMTP does not provide distributed exactly-once guarantees if a worker crashes after SMTP acceptance and before database commit.
- **Free-tier hosting constraints:** Render's free web service sleeps after 15 minutes of inactivity (delaying scheduled reminders/reports), free PostgreSQL expires after 30 days, and free Key Value can lose queued messages on restart.
- **Verification gaps:** Frontend tests ran in `jsdom` rather than an interactive browser session; visual layout review across viewports, real wall-clock `08:00 Asia/Kolkata` cron firing, and larger blind multi-turn evaluation sets remain future work.
