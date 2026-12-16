<div align="center">

# Atlas — Autonomous AI Sales Agent

**End-to-end conversational sales advisor, automated follow-up engine, and business intelligence portal for Dell laptops.**

[![Live Demo](https://img.shields.io/badge/Live_Demo-atlas--laptop--advisor.onrender.com-0A66C2?style=for-the-badge&logo=render&logoColor=white)](https://atlas-laptop-advisor.onrender.com)
[![Deployment](https://img.shields.io/badge/Render_Status-Live_(Singapore)-2EA44F?style=for-the-badge)](#deployment-details)
[![Model](https://img.shields.io/badge/Groq-openai%2Fgpt--oss--120b-F55036?style=for-the-badge)](#model-selection-and-benchmarking)

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.116-009688?style=flat-square&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-0.6.7-1C3C3C?style=flat-square)
![PostgreSQL 16 + pgvector](https://img.shields.io/badge/PostgreSQL_16-pgvector-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Celery + Redis](https://img.shields.io/badge/Celery_5.5-Redis_%2F_Valkey-37814A?style=flat-square&logo=celery&logoColor=white)
![React 19 + Vite](https://img.shields.io/badge/React_19-Vite_7-61DAFB?style=flat-square&logo=react&logoColor=black)

**Verified Highlights:** `20/20` Backend Tests · `2/2` Frontend Tests · `7/7` Mandatory E2E Scenarios · `11/11` GPT-OSS 120B Eval · Live Render Deployment Verified

</div>

---

> **Independent Prototype & Disclosure:** Atlas is an independent, AI-assisted engineering demonstration built for the CredResolve Forward Deployed Engineer assignment. It is **not** affiliated with or endorsed by Dell. All customer profiles, INR prices, stock statuses, simulated orders, consultation bookings, and sandbox emails are synthetic. AI coding tools assisted implementation, and all evaluation and conversion figures come from small synthetic datasets rather than live commercial traffic.

---

## Project overview

Atlas automates the full pre-sales and follow-up lifecycle behind a single authenticated web application backed by **PostgreSQL + pgvector**:

- **Customer Portal** — Multi-turn conversational advisor with persistent transcript history, verified product cards, sourced competitor comparisons, explicit simulated order checkout, consultation scheduling, communication consent controls, and an in-app follow-up inbox.
- **Manager Dashboard** — Sales funnel analytics, product demand and objection charts, full lead timelines with AI-generated summaries, follow-up and escalation queues, automated daily management reports, and persisted AI evaluation run logs.

---

## Business problem and proposed solution

### The problem
Laptop shoppers often struggle to match hardware specifications, screen sizes, and GPU/RAM trade-offs to their budget. Generic chatbots introduce commercial risk by inventing prices, fabricating competitor specifications, granting unauthorized discounts, or repeatedly messaging leads who opted out. Meanwhile, sales teams lack structured visibility into why leads drop off or convert.

### The Atlas solution
Atlas separates **conversational reasoning** from **authoritative business execution**:

1. **Database-grounded catalog:** Prices, specifications, stock status, and manufacturer source links live in PostgreSQL; the LLM never invents quotes or product specs.
2. **Explicit conversion controls:** Simulated orders require explicit confirmation of product ID and current price under row-level database locks; unauthorized discount requests are deterministically refused.
3. **Consent-first follow-ups:** Reminders enforce customer consent, preferred channel (`email` or `inbox`), `09:00–20:00 Asia/Kolkata` quiet hours, a 24-hour minimum contact gap, and immediate cancellation on opt-out.
4. **Deterministic BI + validated insights:** Funnel counts, latency percentiles, token usage, and costs are computed in SQL/Python; LLM management insights must reference validated metric keys.

---

## Key features

- **Hybrid SQL + semantic retrieval:** Filters by stock, budget ceiling, usage category, RAM, and screen size in PostgreSQL before ranking candidates via `pgvector` cosine distance (`BAAI/bge-small-en-v1.5` locally; quantized ONNX `Xenova/bge-small-en-v1.5` in production).
- **Stateful LangGraph orchestration:** Loads bounded history and conversation summary, parses strict Pydantic-validated structured intent/requirements, routes to retrieval or allowlisted Python tools, and records per-turn `InteractionLog` telemetry.
- **Concurrency & failure resilience:** Request-ID idempotency with payload-hash checks prevents duplicate assistant turns or orders; row locks prevent competing order/consultation outcomes on the same lead; transient Groq failures preserve user input for safe retry.
- **Leased background jobs & daily reporting:** Celery Beat and workers claim due follow-ups with `FOR UPDATE SKIP LOCKED` and 3-minute leases, recheck consent right before delivery, and snapshot daily cohorts at `08:00 Asia/Kolkata` for sandbox SMTP and dashboard delivery.

---

## End-to-end customer journey

Atlas tracks each enquiry through an explicit state machine (`NEW` → `ENGAGED` → `QUALIFIED` → `RECOMMENDED` → `CONVERTED` or `LOST`), while tracking escalations and follow-ups as independent flags:

```text
Shopper Enquiry ─▶ Clarify Usage & Budget ─▶ Hybrid Retrieval ─▶ Sourced Cards & Comparison
                                                                        │
        ┌─────────────────────────┬─────────────────────────────────────┤
        ▼                         ▼                                     ▼
  Undecided Lead          Discount / Objection                 Explicit Confirmation
(Consent Follow-up)    (Refuse Cut / Escalate)            (Price Lock ─▶ Order / Booking)
        │                                                               │
        ▼                                                               ▼
Natural-Language Opt-Out                                      Manager BI & Daily Report
(Cancel Pending Jobs)                                        (Cohort Funnel & Insights)
```

### Verified manual journey (Local browser — Lead ID 101)
During manual local browser testing with a synthetic student profile (**Rahul**, Lead ID `101`; requirements: college student, programming, AI development, occasional gaming, `₹70,000` budget, `≥16 GB` RAM):
- The advisor recommended two sourced Dell models within budget (`Inspiron 14 5440` and `Inspiron 15 3530`) and supported Apple MacBook Air M2 comparison.
- An unauthorized 50% discount request was refused without altering catalog prices.
- A follow-up was scheduled after explicit consent and subsequently cancelled when the customer sent a natural-language opt-out request.
- Confirming the simulated **Inspiron 15 3530** order (`₹54,990`) transitioned the lead from `RECOMMENDED` to `CONVERTED`, and the admin portal accurately displayed the requirements, transcript, summary, cancelled reminder, and order outcome.

---

## System architecture

PostgreSQL is the single source of truth for customers, catalog embeddings, leads, messages, orders, appointments, follow-ups, escalations, interaction logs, reports, and evaluation runs. Redis/Valkey acts purely as the Celery message broker.

```mermaid
flowchart LR
  Shop[Customer Portal] --> API[FastAPI Monolith]
  Admin[Manager Dashboard] --> API
  API --> G[LangGraph Agent]
  G --> L[Groq · openai/gpt-oss-120b]
  G --> T[Allowlisted Sales Tools]
  T --> DB[(PostgreSQL 16 + pgvector)]
  API --> DB
  B[Celery Beat] --> Q[Redis / Valkey Broker]
  Q --> W[Celery Worker]
  W --> DB
  W --> R[Reporting Service]
  R --> DB
  R --> L
  W --> M[Mailpit / Mailtrap Sandbox]
  R --> M
  Eval[Evaluation CLI] --> G
```

- **Local Docker Compose topology:** 7 dedicated containers (`db`, `redis`, `mailpit`, `api`, `worker`, `beat`, `frontend` Nginx proxy).
- **Render deployment topology:** Single Docker web container ([backend/Dockerfile.render](backend/Dockerfile.render)) running migrations, seeding, Uvicorn, solo Celery worker, and Celery Beat via [backend/deploy/start.sh](backend/deploy/start.sh), paired with managed PostgreSQL 16 (`atlas-sales`) and Valkey 8 (`atlas-queue`).

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the entity-relationship diagram, lock ordering, and lease recovery details.

---

## Technology stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, Vite 7, Tailwind CSS 3, Axios, Recharts, bundled DM Sans font |
| **Backend API** | Python 3.12, FastAPI 0.116, Pydantic 2 / Pydantic Settings, Uvicorn |
| **Database & Retrieval** | PostgreSQL 16, `pgvector`, SQLAlchemy 2, Alembic |
| **AI & Embeddings** | Groq API (`openai/gpt-oss-120b`), LangGraph, `sentence-transformers` (`BAAI/bge-small-en-v1.5`), ONNX Runtime (`Xenova/bge-small-en-v1.5` on Render) |
| **Jobs & Messaging** | Celery 5.5, Celery Beat, Redis 7 (local) / Valkey 8 (Render), Mailpit (local) / Mailtrap Sandbox SMTP (Render) |
| **Security & Auth** | Argon2 password hashing (`argon2-cffi`), HS256 JWT (`pyjwt`), role- and ownership-checked routes |
| **Testing** | Pytest, FastAPI `TestClient`, Vitest, React Testing Library (`jsdom`) |

---

## AI agent workflow and business guardrails

Each `POST /api/chat` turn runs a deterministic LangGraph pipeline (`START → load → analyze → [branch] → retrieve / decide / execute → reply → persist → END`):

- **Pre-LLM fast paths:** Unambiguous stop/opt-out phrases (`STOP` regex), explicit `"close this enquiry"` intents, and UI-confirmed `order` / `consultation` payloads bypass unnecessary LLM ambiguity and execute deterministically.
- **Strict structured analysis:** Groq outputs must conform to the Pydantic `Analysis` schema (`intent`, `budget`, `usage`, `requirements`, `objections`, `proposed_action`, `sku`, `followup`, `guidance`, `summary`, `contradictory`). Malformed outputs trigger one bounded retry before returning a safe retryable fallback.
- **Deterministic reply composition:** Product prices, specs, and card payloads are assembled from PostgreSQL rows (`compose()` strips unsafe numerical/promise drift from free-form guidance).
- **Tool allowlist & locking:** Only `search_products`, `get_product_details`, `compare_products`, `create_order`, `book_consultation`, `schedule_followup`, `opt_out`, and `escalate_to_human` exist. All side-effecting operations lock the customer row first (`services/sales.py`) and verify current catalog price, stock status, consent, and lead state.
- **Failure recovery:** `X-Demo-Failure: true` (when `DEMO_MODE=true`) or transient Groq errors preserve the customer message and log the attempt so retrying the same `request_id` succeeds without duplicate side effects.

---

## Model selection and benchmarking

Two Groq reasoning models were evaluated on the identical 11-case synthetic benchmark ([backend/evaluation/cases.json](backend/evaluation/cases.json)) with temperature `0`, low reasoning effort, and 1,500 max completion tokens:

| Prompt & Model | All Checks | Intent | Qualification | Provider / Validation Failures | p50 / p95 Latency | Estimated Cost |
|---|---:|---:|---:|---:|---:|---:|
| **v1.2 · `openai/gpt-oss-20b`** (14s pacing) | 8/11 | 8/11 | 10/11 | 2 (HTTP 400) | 1,186 / 2,300 ms | \$0.00231 |
| **v1.2 · `openai/gpt-oss-120b`** (14s pacing) | **11/11** | **11/11** | **11/11** | **0** | 1,096 / 5,403 ms | \$0.00610 |
| **v1.3 · `openai/gpt-oss-120b`** (current default) | **11/11** | **11/11** | **11/11** | **0** | 1,112 / 6,062 ms | \$0.00622 |

**Retrieval benchmark:** Across 3 distinct-intent prompts on the budget-filtered, in-stock pool, **hybrid SQL + `BGE` semantic ranking** placed the intended SKU first on **3/3** prompts (`51.3 ms`, `29.2 ms`, `28.6 ms` warm) versus **1/3** for SQL price-first ordering. See [docs/MODEL_BENCHMARK.md](docs/MODEL_BENCHMARK.md) and raw JSON outputs in [backend/evaluation/results/](backend/evaluation/results).

---

## Testing and evaluation results

| Verification | Result | Scope & Type |
|---|---|---|
| Backend tests (`pytest` with `REAL_EMBEDDINGS=1`) | **20/20 passed** | Automated unit/integration tests (mocked Groq, isolated `sales_test` DB) |
| Frontend component tests (`vitest` / `jsdom`) | **2/2 passed** | Automated UI state & request-ID retry tests |
| Mandatory automated demonstration scenarios | **7/7 passed** | Automated live HTTP smoke suite (`PASS local smoke 23 cohort leads`) |
| GPT-OSS 120B evaluation (`v1.3`) | **11/11 passed** | Automated model benchmark (11 synthetic cases) |
| GPT-OSS 20B comparison (`v1.2`) | **8/11 passed** | Automated paired comparison benchmark (2 HTTP 400 errors) |
| Production frontend build (`vite build`) | **Passed** | Automated Vite bundle (`2,140` modules) |
| Local database restart persistence | **Passed** | Automated/observed SQL count & worker check across container restarts |
| Local sandbox email delivery | **Verified** | Live local Mailpit receipts for reminder & daily report |
| Public Render deployment | **Successful** | Live HTTPS web app + PostgreSQL 16 + Valkey 8 in Singapore |
| Public customer and admin workflows | **Core functionality verified** | Manual browser verification on Render (see scope notes below) |

> **Note:** Automated tests, synthetic benchmarks, and manual verification are distinct evidence tiers. All conversion rates, funnel counts, and evaluation scores reflect small synthetic datasets and do not represent real commercial sales performance. Full logs and failure analyses are preserved in [docs/EVALUATION.md](docs/EVALUATION.md) and [docs/LOCAL_VERIFICATION.md](docs/LOCAL_VERIFICATION.md).

---

## Assignment requirement coverage

| Requirement Area | Implementation & Verification Summary |
|---|---|
| Business framing & funnel | Documented segments, `NEW → CONVERTED/LOST` lifecycle, and KPI definitions in [docs/BUSINESS.md](docs/BUSINESS.md). |
| Model & retrieval selection | Measured `120B` vs `20B` and SQL vs hybrid `pgvector` BGE ranking in [docs/MODEL_BENCHMARK.md](docs/MODEL_BENCHMARK.md). |
| Conversational qualification & comparisons | Grounded 3-model Dell catalog + sourced Apple M2 comparison; verified in `pytest`, smoke CLI, and manual Lead 101 walkthrough. |
| Guardrails, conversions & opt-out | Price/stock lock validation, discount refusal, consent enforcement, natural-language opt-out, and escalation queue. |
| Autonomous follow-ups & reporting | Leased Celery workers (`FOR UPDATE SKIP LOCKED`), quiet hours, daily `08:00` cohort snapshot, and sandbox SMTP adapter. |
| Evaluation, economics & deployment | Versioned evaluation suite, unit economics model, Docker Compose stack, and live Render deployment. |

Full requirement-by-requirement traceability lives in [docs/REQUIREMENTS_CHECKLIST.md](docs/REQUIREMENTS_CHECKLIST.md).

---

## Instructions for accessing and testing the live application

**Live URL:** [https://atlas-laptop-advisor.onrender.com](https://atlas-laptop-advisor.onrender.com)

> **Operational notes:**
> - **Independent demo disclaimer:** All products, INR prices, inventory, orders, and appointments are simulated. Do not enter personal passwords or real customer data.
> - **Render free-tier cold start:** After 15 minutes of inactivity, the free web service sleeps; the first request after idle may take ~30–60 seconds to wake. Background jobs pause while asleep, and free Render PostgreSQL instances expire after 30 days.
> - **Administrator access:** Manager credentials are intentionally omitted from this public repository; access for the Admin Dashboard can be provided separately to authorized evaluators upon request.

### Quick evaluator walkthrough

1. **Register a fictional shopper:** Open [https://atlas-laptop-advisor.onrender.com](https://atlas-laptop-advisor.onrender.com), choose **Register**, and create a synthetic customer account.
2. **Qualify & explore recommendations:**
   - Send: `"I need a laptop for coding and college work."`
   - Follow up with: `"My budget is ₹70,000 and I need at least 16 GB RAM."`
   - Review the two returned Dell product cards (`Inspiron 14 5440` and `Inspiron 15 3530`), including verified specs, illustrative INR pricing, and Dell source links.
3. **Test competitor comparison & price guardrails:**
   - Send: `"How do these compare with a MacBook Air M2?"` (returns the sourced Apple M2 comparison).
   - Send: `"Can you give me a 50% discount?"` (verifies deterministic refusal with unchanged catalog prices).
4. **Confirm a simulated order:** Click **Review order** on a product card and confirm the exact demo price to place a simulated order (`RECOMMENDED` → `CONVERTED`).
5. **Test follow-up consent & opt-out (new enquiry):**
   - Enable reminders under **Preferences** (`inbox` or `email`), start a new enquiry, and send `"I'm interested but undecided, remind me tomorrow."`
   - Send `"No further communication"` to verify immediate opt-out and pending follow-up cancellation.
6. **Manager BI portal (with evaluator credentials):** Sign in as manager in a separate browser profile to inspect Overview KPIs, funnel/demand/objection charts, Lead timeline summaries, Follow-ups, Escalations, Reports, and AI Evaluation runs.

---

## Local installation and execution instructions

### Prerequisites
- **Docker** (Linux containers) and **Docker Compose v2**
- **Python 3.12+**
- A **Groq API key** with access to `openai/gpt-oss-120b`

### Run locally with Docker Compose

```bash
git clone https://github.com/anikskr13/dell-ai-sales-agent.git
cd dell-ai-sales-agent
python configure.py
```

1. Edit the generated `.env` file and set `GROQ_API_KEY=<your-key>` (keep `LLM_MODEL=openai/gpt-oss-120b`; note the randomized `ADMIN_PASSWORD` generated for local manager login).
2. Start dependencies, build images, and launch the 7-service stack:

```bash
docker compose config --quiet
docker compose up -d --wait db redis mailpit
docker compose build api frontend
docker compose up -d --no-build --wait
docker compose ps
```

3. Local URLs:
   - **Customer & Manager Portal:** [http://localhost:8080](http://localhost:8080)
   - **FastAPI Swagger Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)
   - **Mailpit Sandbox Inbox:** [http://localhost:8025](http://localhost:8025)
   - **Health Probe:** `GET http://localhost:8080/api/health`

### Run automated tests locally

```bash
# Backend Pytest suite (isolated sales_test database)
docker compose exec -T db createdb -U sales sales_test
docker compose exec -T -e REAL_EMBEDDINGS=1 api python -m pytest -q --tb=short

# Frontend Vitest + production build
cd frontend
npm ci --no-audit --no-fund
npm test
npm run build
cd ..

# Optional: live synthetic smoke suite through port 8080 (calls Groq; run during 09:00-20:00 Asia/Kolkata)
python -m venv .venv-api
./.venv-api/Scripts/python -m pip install httpx==0.28.1 pydantic-settings==2.10.1 sqlalchemy==2.0.43 "psycopg[binary]==3.2.10"
cd backend
../.venv-api/Scripts/python -m evaluation.smoke
cd ..
```

---

## Repository structure

```text
dell-ai-sales-agent/
├── backend/
│   ├── app/
│   │   ├── agent/              # LangGraph flow (graph.py), LLM wrapper, prompts, ONNX/BGE retrieval, tools
│   │   ├── routes/             # FastAPI routers (auth, products, customers, chat, admin)
│   │   ├── services/           # Locking/sales rules, leased follow-ups, reporting, SMTP adapter
│   │   ├── catalog.json        # Sourced Dell demo catalog (3 models)
│   │   ├── config.py           # Typed Pydantic settings
│   │   ├── database.py         # SQLAlchemy engine & session management
│   │   ├── main.py             # FastAPI entrypoint, CORS, /api/health, static SPA mount
│   │   ├── models.py           # ORM models + pgvector embeddings
│   │   ├── schemas.py          # Request/response DTOs
│   │   ├── seed.py             # Idempotent catalog, knowledge chunk & admin seeder
│   │   └── tasks.py            # Celery tasks & Beat schedule
│   ├── deploy/                 # Model download helpers & Render single-container entrypoint
│   ├── evaluation/             # Synthetic cases, benchmark runner, retrieval experiment, smoke suite
│   │   └── results/            # Archived JSON benchmark & retrieval outputs
│   ├── migrations/             # Alembic configuration & initial pgvector migration
│   ├── tests/                  # Pytest unit/integration suite
│   ├── Dockerfile              # Compose API/worker image
│   ├── Dockerfile.render       # Single-container Render image
│   ├── requirements.txt        # Local/Compose Python dependencies
│   └── requirements-render.txt # Compact ONNX Render dependencies
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/         # ChatMessage, MetricCard, ProductCard
│   │   ├── pages/              # CustomerChat, AdminDashboard, LeadDetails, Reports
│   │   ├── api.js              # Axios client & formatters
│   │   └── App.jsx             # Role-aware auth & workspace router
│   ├── tests/                  # Vitest + React Testing Library tests
│   ├── Dockerfile              # Nginx + Vite production build
│   └── nginx.conf              # SPA routing & /api reverse proxy
├── docs/                       # Evaluation, architecture, economics & deployment documentation
├── .env.example                # Local environment template
├── .env.render.example         # Render environment template
├── configure.py                # One-time local .env generator
├── docker-compose.yml          # 7-service local Docker stack
└── render.yaml                 # Render free-tier Blueprint
```

---

## Documentation index

| Document | Description |
|---|---|
| [Business Overview](docs/BUSINESS.md) | Customer segments, funnel stages, conversion definitions, and KPIs |
| [System Architecture](docs/ARCHITECTURE.md) | Component flow, ER diagram, request locks, and leased job scheduling |
| [Model Benchmarking](docs/MODEL_BENCHMARK.md) | Paired `120B` vs `20B` trials and SQL vs hybrid BGE retrieval results |
| [AI Evaluation](docs/EVALUATION.md) | Scoring rules, failure analysis across prompt v1.0–v1.3, and quality rubric |
| [Requirements Checklist](docs/REQUIREMENTS_CHECKLIST.md) | Full mapping from FDE assignment requirements to code and evidence |
| [Local Verification](docs/LOCAL_VERIFICATION.md) | Console logs, persistence checkpoints, and manual browser walkthrough |
| [Deployment Runbook](docs/DEPLOYMENT.md) | Render Blueprint configuration, public checks, and free-tier boundaries |
| [Sample Management Report](docs/SAMPLE_REPORT.txt) | Generated cohort snapshot and AI management recommendation |
| [Unit Economics](docs/UNIT_ECONOMICS.md) | Measured token pricing, per-conversion cost, and scaling projections |
| [Environment Templates](.env.example) | Local [`.env.example`](.env.example), Render [`.env.render.example`](.env.render.example), and [Blueprint](render.yaml) |

---

## Unit economics

Using verified Groq pricing checked on 16 December 2026 for `openai/gpt-oss-120b` (**\$0.33 / 1M input tokens**, **\$0.71 / 1M output tokens**; uncached estimate):

- **Measured synthetic cohort** ([16 December snapshot](docs/SAMPLE_REPORT.txt): 40 chat attempts, 17 leads, 5 conversions, 1 management insight):
  - Total chat + insight LLM cost: **\$0.01781** (`35,776` input / `8,040` output chat tokens + `593` / `146` insight tokens)
  - Estimated LLM cost per chat attempt: **\$0.000445**
  - Estimated LLM cost per synthetic conversion: **\$0.00356**
- **Embeddings:** `BAAI/bge-small-en-v1.5` runs locally on CPU with zero external embedding API fee.
- **Projection boundary:** Scaling assumptions (`\$0.00876–\$0.00894` per conversion at 5% conversion rate excluding fixed hosting/email) and full methodology are detailed in [docs/UNIT_ECONOMICS.md](docs/UNIT_ECONOMICS.md).

---

## Deployment details

Atlas is deployed publicly on **Render (Singapore region)** at **[https://atlas-laptop-advisor.onrender.com](https://atlas-laptop-advisor.onrender.com)** using [render.yaml](render.yaml) (`₹0` free tier):

| Render Service | Role | Status |
|---|---|---|
| `atlas-laptop-advisor` | Docker web service (`Dockerfile.render`: Nginx-free FastAPI serving SPA + solo Celery worker + Beat) | **Operational** |
| `atlas-sales` | Managed PostgreSQL 16 + `pgvector` (separate cloud database from local) | **Operational** |
| `atlas-queue` | Managed Valkey 8 / Redis-compatible broker (`noeviction`) | **Operational** |

Groq API and Mailtrap sandbox SMTP credentials are configured via Render environment variables.

- **Verified on the public deployment:** Customer registration and authentication, live AI conversation and product recommendations with cards, admin authentication, cloud PostgreSQL persistence, and sales analytics dashboard updates for new cloud leads.
- **Not yet verified on the public deployment:** Live external Mailtrap sandbox SMTP email delivery, automatic `08:00 Asia/Kolkata` daily scheduled report execution, public restart persistence, and every production edge-case scenario.

---

## Known limitations and future improvements

- **Synthetic catalog & integrations:** Contains 3 sourced Dell laptop examples with illustrative INR pricing; there is no payment gateway, calendar sync, or live Dell inventory API.
- **Comparison boundaries:** Only the seeded Apple MacBook Air M2 comparison is supported; unsupported competitor queries are explicitly declined rather than extrapolated.
- **Email & delivery guarantees:** Uses sandbox mailboxes (`Mailpit` locally / `Mailtrap` configured on Render). Standard SMTP does not provide distributed exactly-once delivery if a worker crashes after SMTP acceptance and before database commit.
- **Render free-tier limits:** Free web services sleep after 15 minutes of inactivity (delaying scheduled background jobs until wake), free PostgreSQL databases expire after 30 days, and free Valkey instances do not preserve queued tasks across restarts.
- **Verification gaps:** External Mailtrap delivery, the automated `08:00 Asia/Kolkata` cron tick on Render, public restart persistence, automated cross-viewport browser E2E tests, and blind multi-turn evaluation datasets remain future work.
