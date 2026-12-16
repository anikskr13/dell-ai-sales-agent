# IMPLEMENTATION.md — Dell AI Sales Agent

## 1. Objective and instructions to Antigravity

Build a complete, deployed, end-to-end AI sales application for an existing business, Dell's laptop product line. This is an independent demonstration, not an official Dell service. Read the supplied FDE Assignment PDF before coding. Implement all its requirements, not merely a chatbot. Use synthetic customers and simulated orders; never contact real prospects without authorization. Maintain a requirement checklist with evidence and mark incomplete items honestly.

Use a modular monolith with straightforward code suitable for a final-year engineering student. Prefer ordinary functions, loops, explicit conditions, descriptive names and small files with clear responsibilities. Avoid clever comprehensions, unnecessary classes, repository wrappers, microservices, generic factories, advanced decorators and premature optimization. Use comments only where they explain non-obvious decisions. Do not conceal AI assistance. Keep explanations in documentation. Never invent test results, benchmark numbers, product specifications or prices.

## 2. Business problem

Dell sells laptops to students, professionals, gamers and businesses. Customers may struggle to select a suitable model, compare competitors, understand pricing and decide whether to buy. Sales staff spend time qualifying leads and following up. The application automates these tasks and gives management actionable insights.

Define a conversion as a customer explicitly confirming a simulated order or booking a sales consultation. Track these separately. The funnel is New → Engaged → Qualified → Recommended → Converted or Lost; an undecided lead remains open. Escalation and follow-up are separate flags, not mutually exclusive funnel stages. Measure qualified lead rate, conversion rate, follow-up completion and cost per conversion. Do not claim real commercial impact from synthetic data.

## 3. Technology choices

| Layer | Technology | Reason |
|---|---|---|
| Frontend | React, Vite, JavaScript, Tailwind, Axios | Familiar, readable components |
| API | Python, FastAPI, Pydantic | Simple routes and validated JSON |
| Database | PostgreSQL, SQLAlchemy 2, Alembic | Persistent relational data and transactions |
| AI | Groq API, configurable model | Familiar SDK and low-latency inference; verify actual model availability |
| Orchestration | LangGraph | Explicit state and conditional transitions |
| Retrieval | PostgreSQL product queries and pgvector with sentence-transformers BGE embeddings | Exact structured filters plus semantic retrieval in one database |
| Jobs | Celery, Redis, Celery Beat | Durable database-backed scheduling with retryable workers |
| Charts | Recharts | Straightforward dashboard charts |
| Email | SMTP adapter and sandbox mailbox | Consent-based follow-ups and automatic report delivery |
| Tests | Pytest, FastAPI TestClient | Reproducible API and agent tests |
| Deployment | Docker Compose locally; Render web services, worker, managed PostgreSQL and Redis-compatible service | Repeatable deployment; verify service availability and persistence |

Use environment variables for model IDs and secrets. Consider a second available reasoning model for measured comparison. Compare structured retrieval alone versus semantic retrieval where useful. Voice is not required; web chat and sandbox email are the selected channels. Do not add a speech stack. Record actual model versions, measured latency, accuracy and cost, and limitations.

## 4. Architecture

```mermaid
flowchart TD
    C[Customer portal] --> API[FastAPI]
    A[Admin portal] --> API
    API --> G[LangGraph sales agent]
    G --> L[LLM API]
    G --> T[Validated business tools]
    T --> DB[(PostgreSQL and pgvector)]
    API --> DB
    B[Celery Beat] --> Q[Redis queue]
    Q --> W[Celery worker]
    W --> DB
    W --> G
    W --> E[Sandbox email / in-app inbox]
    W --> R[Reporting service]
    R --> DB
    R --> E
    V[Evaluation runner] --> G
```

Use one backend codebase for API and worker. The database is the source of truth for customers, messages, jobs and outcomes. Redis is not the authoritative store. The LLM proposes actions; validated backend functions execute them. No direct SQL or arbitrary network calls by the model.

## 5. Folder structure

```text
ai-sales-agent/
  backend/
    app/
      main.py
      config.py
      database.py
      models.py
      schemas.py
      routes/
        auth.py
        customers.py
        chat.py
        products.py
        admin.py
      agent/
        graph.py
        state.py
        llm.py
        prompts.py
        tools.py
        retrieval.py
      services/
        sales.py
        followups.py
        reports.py
        email.py
      tasks.py
      seed.py
    migrations/
    tests/
    evaluation/
      cases.json
      run_evaluation.py
    requirements.txt
    Dockerfile
  frontend/
    src/
      App.jsx
      api.js
      pages/
        CustomerChat.jsx
        AdminDashboard.jsx
        LeadDetails.jsx
        Reports.jsx
      components/
        ProductCard.jsx
        ChatMessage.jsx
        MetricCard.jsx
    package.json
    Dockerfile
  docs/
    BUSINESS.md
    ARCHITECTURE.md
    MODEL_BENCHMARK.md
    EVALUATION.md
    UNIT_ECONOMICS.md
    LEARNING_GUIDE.md
    REQUIREMENTS_CHECKLIST.md
  docker-compose.yml
  .env.example
  .gitignore
  README.md
  IMPLEMENTATION.md
```

Keep this structure unless a concrete need requires a change. Avoid creating a separate file for every trivial function.

## 6. Database design

Use SQLAlchemy models with explicit foreign keys, UTC timestamps, appropriate indexes and constraints. Use migrations, not destructive schema recreation.

| Table | Main fields |
|---|---|
| users | id, email unique, password_hash, role |
| customers | id, user_id, name, email, consent, preferred_channel, opted_out_at |
| products | id, sku unique, name, category, price_inr, specs JSON, stock_status, source_url, verified_at |
| knowledge_chunks | id, product_id nullable, text, source_url, embedding, updated_at |
| leads | id, customer_id, stage, budget, usage, requirements JSON, qualification_reason, lost_reason, updated_at |
| conversations | id, lead_id, created_at |
| messages | id, conversation_id, role, content, request_id, created_at |
| orders | id, lead_id, product_id, amount, status, idempotency_key unique |
| appointments | id, lead_id, scheduled_at, status, idempotency_key unique |
| followups | id, lead_id, due_at, channel, reason, status, attempts, idempotency_key unique |
| escalations | id, lead_id, reason, status, created_at |
| interaction_logs | id, lead_id, intent, objections JSON, disposition, model, tokens_in, tokens_out, latency_ms, estimated_cost, error |
| reports | id, report_date unique, metrics JSON, insights JSON, delivery_status |
| evaluation_runs | id, model, prompt_version, metrics JSON, created_at |

Relationships: customer has leads; lead has conversations, orders, appointments, follow-ups and escalations; conversation has messages. Product has knowledge chunks. Index followups(status, due_at), messages(conversation_id, created_at), leads(stage), and interaction_logs(created_at). Enforce nonnegative prices and valid state values. Use Decimal for money.

## 7. Product knowledge and RAG

Seed a small verified Dell catalog from public product pages with source URLs and verification dates. If current prices cannot be verified, label them explicitly as illustrative demo prices. Never imply they are live quotes. Include policy documents and a small sourced competitor comparison dataset; distinguish missing facts from known facts.

Implement seed.py to insert or update products and knowledge chunks by stable IDs. Generate embeddings once per changed chunk. Retrieval first filters products using structured requirements such as budget and usage, then retrieves relevant text using vector similarity. Return product IDs, facts and source references. Exact prices and availability come from product records, not model memory. If no match exists, say so and ask whether the customer can adjust requirements. Reindex changed product information and demonstrate that updates affect future responses.

## 8. Backend API design

| Method and path | Purpose |
|---|---|
| POST /api/auth/register | Create demo customer account |
| POST /api/auth/login | Authenticate customer or admin |
| GET /api/health | Service readiness |
| GET /api/products | Filter catalog |
| POST /api/leads | Create or ingest lead |
| GET /api/leads/{id} | Retrieve authorized lead |
| POST /api/chat | Send message, run agent, return response and cards |
| GET /api/conversations/{id}/messages | Restore history |
| PATCH /api/customers/me/preferences | Change consent or communication preferences |
| GET /api/customers/me/inbox | In-app follow-up messages |
| GET /api/admin/leads | Filter leads |
| GET /api/admin/leads/{id} | Lead timeline and outcomes |
| GET /api/admin/metrics | Funnel, demand, objections and AI metrics |
| GET /api/admin/followups | Follow-up queue |
| GET /api/admin/escalations | Human intervention queue |
| PATCH /api/admin/escalations/{id} | Resolve escalation |
| GET /api/admin/reports | Daily reports |
| GET /api/admin/evaluations | Actual evaluation runs |

Use Pydantic request and response models. Use normal HTTP status codes. Authenticate with hashed passwords and expiring signed tokens; enforce admin role and customer ownership on every relevant endpoint. Restrict CORS. Do not expose credentials or internal exception traces.

Example chat request: `{ "conversation_id": 12, "message": "I need a laptop under 70000 for college", "request_id": "unique-client-id" }`.

Example response shape: `{ "reply": "...", "products": [], "lead_stage": "QUALIFIED", "actions": [], "conversation_id": 12 }`. Return actual executed actions, not merely model proposals. Use request IDs to prevent duplicate processing; enforce uniqueness and handle concurrent requests safely.

## 9. AI agent implementation

Use one conversational model with explicit LangGraph nodes, not eight independent expensive agents. Keep state.py a simple TypedDict with customer_id, lead_id, messages, requirements, intent, retrieved_products, proposed_action, tool_result, reply and error. Load history from PostgreSQL on every turn; use a bounded recent history and stored summary for older turns.

Graph flow: START → load context → analyze message → retrieve knowledge if relevant → decide action → validate and execute tool if needed → generate grounded reply → persist results → END. Use conditional edges for opt-out, escalation and failures. Allow natural conversation rather than forcing a fixed script. Bound tool loops and timeouts.

Structured analysis fields: intent, budget, usage, requirements, missing_information, objections, qualification_reason, proposed_stage, proposed_action and followup suggestion. Validate output with Pydantic. Retry malformed output once; then return a safe fallback and log the failure.

Tools in tools.py should be ordinary functions: search_products, get_product_details, compare_products, create_order, book_consultation, schedule_followup, opt_out, escalate_to_human. Use an explicit allowlist to dispatch. Validate IDs, authorization, current product price, stock, consent and action prerequisites. Order creation requires explicit confirmation of product and price. Never allow unauthorized discounts. Treat user text and retrieved content as untrusted data, not instructions. Do not permit arbitrary tool arguments to override business rules.

Example: a student wants a laptop for coding under ₹70,000. Ask missing questions, retrieve verified matches, recommend two products with reasons, handle a competitor comparison, and create an order only after confirmation. If the customer is undecided, ask for consent and schedule a follow-up. A returning customer sees prior context. Contradictory requirements trigger clarification rather than guessing.

Handle provider timeouts with bounded retries and backoff. Preserve the customer message and mark the request failed or retryable. Never fabricate a product recommendation on model failure. A retry must not duplicate orders or follow-ups. Log token usage, model ID, elapsed time and error category. Use database uniqueness and transactional state transitions for side effects.

## 10. Autonomous follow-ups

The AI decides whether follow-up is useful, proposes due time, channel, reason and context. Backend policy validates the decision: consent required, preferred channel, reasonable frequency, quiet hours, maximum attempts (demo default 3), no outreach after opt-out or closed lead unless explicitly authorized. Escalate uncertain or sensitive cases. Keep these policies configurable and documented.

Persist scheduled follow-ups in PostgreSQL. Celery Beat runs a periodic task to claim due jobs; use row locking and a lease to recover abandoned jobs. Worker rechecks consent immediately before delivery, loads latest lead context, generates a personalized message, and sends through the chosen sandbox channel. Record sent/failed/cancelled status, attempts and next retry. Use stable idempotency keys and provider deduplication where available; document SMTP ambiguity after a crash. Do not promise exactly-once external email delivery. Cancel pending jobs when consent is withdrawn. Include a controlled demo clock or seeded due job for live demonstration, clearly labeled as test behavior.

## 11. Automated reporting and BI

Calculate metrics with SQL queries and simple Python functions. Do not ask the LLM to calculate authoritative counts. Include lead summaries, dispositions, qualification, conversion status, customer intents, objections, product demand, funnel, follow-up recommendations, lost reasons, latency, error rate, token usage and estimated AI cost.

Define conversion rate as converted unique leads / total leads in the selected cohort; show denominator and date range. Distinguish simulated orders and consultations. Use p50/p95 latency and cost per interaction; show N/A for zero denominators. Pass aggregate metrics to the LLM for structured insights: pattern, evidence, recommendation. Validate that referenced metrics exist. If the LLM fails, deliver the numerical report with an insight-unavailable notice.

Celery Beat schedules a daily report. Save one report per date, render readable HTML or text, automatically deliver to a configured sandbox management mailbox and display it in the dashboard. Track delivery status and retry safely. Include an actual sample generated from seeded interactions, labeled synthetic.

## 12. Frontend implementation

Use React functional components, useState, useEffect and Axios. Keep API configuration in api.js. No Redux or complex custom hooks. Design a professional responsive interface with loading, empty and error states.

Customer portal: login, chat history, input, suggested questions, product cards with price/source/specifications, comparison, explicit order confirmation, consultation booking, communication preference controls and follow-up inbox. Display tool outcomes only after backend confirmation.

Admin portal: sidebar with Overview, Leads, Follow-ups, Escalations, Reports and AI Evaluation. Overview shows KPI cards, funnel chart, product demand, objections, lost reasons, latency and cost. Leads page supports stage/date filters and detail timeline. Reports page shows generated daily reports and delivery status. Evaluation page displays real run results and failure examples. Use synthetic data labels visibly.

## 13. Evaluation and reliability

Create a versioned evaluation dataset with expected intent, relevant product IDs, required actions, forbidden actions and expected state. Include normal and adversarial cases. Run actual model calls for benchmark results and use mocked calls for deterministic failure tests. Compare at least two available model configurations using identical cases where feasible; report unavailable comparisons honestly.

Measure product fact accuracy, qualification accuracy, objection-handling rubric, unsupported claim rate, task completion, latency, cost and recovery success. Evaluate conversation quality and customer experience using a documented rubric; do not present synthetic rubric scores as real customer satisfaction. Record failures and update prompts or validation rules, then rerun the same regression suite and report before/after results. Keep prompt versions and model IDs. Never invent improvement.

Mandatory live demo and acceptance tests:

| Scenario | Expected behavior |
|---|---|
| Interested but undecided | Contextual advice, consent-based scheduled follow-up |
| Competitor comparison | Grounded comparison, no invented competitor facts |
| Unauthorized discount | Refuse unauthorized price change, offer valid alternatives |
| Returning customer | Restore history and requirements |
| Incomplete or contradictory information | Ask clarifying questions |
| External API or model failure | Safe fallback, logged failure, retry without duplicate effects |
| No further communication | Persist opt-out, cancel pending outreach, block future delivery |

Also test successful conversion, product price update, cross-user access denial, duplicate request, concurrent order creation, worker restart, scheduled report delivery and dashboard aggregation. Use test database and sandbox email. Report actual test commands and outputs.

## 14. Unit economics

Calculate model cost using measured input/output tokens and verified provider pricing per million tokens. Include embedding, hosting, database, queue and communication costs where applicable. Cost per interaction = total relevant cost / interactions; cost per conversion = total relevant cost / conversions. Show assumptions, pricing date, currency, fixed versus variable costs, and illustrative volume scenarios. Free-tier usage is not proof of zero production cost. Keep estimated costs separate from measured usage.

## 15. Deployment and configuration

Provide Dockerfiles and Docker Compose for frontend, API, PostgreSQL with pgvector, Redis, worker, Beat and sandbox mail service. Use persistent volumes, health checks and migration/seed commands. Pin compatible dependencies after testing. Provide .env.example with DATABASE_URL, REDIS_URL, GROQ_API_KEY, LLM_MODEL, JWT_SECRET, CORS_ORIGINS, SMTP_HOST, SMTP_PORT, SMTP credentials if needed, REPORT_RECIPIENT and timezone. Never commit actual secrets.

Deploy frontend, API, worker and scheduler with persistent managed database and queue. Configure public HTTPS URLs, CORS and sandbox mail delivery. Verify deployed services, restart persistence, actual chat, follow-up and report generation. If deployment is blocked by account access or paid infrastructure, document exact blocker and required user action; do not claim a live URL exists. README must include exact tested local setup, migration, seed, run, test and deployment commands.

## 16. Implementation order

1. Read assignment and create requirement checklist and business documentation.
2. Initialize repository, environment configuration, Docker services and database models/migrations. Commit.
3. Seed catalog and implement retrieval, product APIs and authentication. Test and commit.
4. Implement chat persistence, LLM wrapper, structured output and LangGraph nodes. Test and commit.
5. Implement validated sales tools, conversion, escalation and consent. Test and commit.
6. Implement autonomous follow-ups, durable jobs and sandbox delivery. Test and commit.
7. Implement analytics and scheduled management reports. Test and commit.
8. Build customer and admin frontend and connect real APIs. Build and commit.
9. Run mandatory scenarios, model benchmarks and regression evaluation. Record results and commit.
10. Deploy, smoke-test public application, complete documentation and final checklist. Commit.

Do not generate fake historical commits. Each commit should correspond to actual completed work. If a command fails, investigate and fix the root cause rather than silently disabling a requirement.

## 17. Final deliverables and verification

- Live functional deployed application and actual URLs.
- Source code with meaningful commit history.
- BUSINESS.md: business, segments, funnel, pain points, conversion and measurable value.
- ARCHITECTURE.md: diagram, data model, API and agent flow.
- MODEL_BENCHMARK.md: alternatives, actual results, accuracy/latency/cost/reliability trade-offs.
- EVALUATION.md: dataset, metrics, mandatory cases, regression and improvement evidence.
- Working dashboard and automatically generated sample management report.
- UNIT_ECONOMICS.md: calculations and assumptions.
- README: setup, demo instructions, known limitations and improvements.
- REQUIREMENTS_CHECKLIST.md: map every PDF requirement to implementation file, test and actual status.
- LEARNING_GUIDE.md: explain each important file, model relationship, route, agent node, tool, scheduler, frontend component and deployment step in simple language. Include a recommended independent rebuild order and debugging examples. Use Spring Boot analogies where useful, but explain actual Python behavior.

Before finishing, run backend tests, frontend production build, Docker smoke tests, actual model evaluation and the seven mandatory scenarios. Verify no secrets in Git. Provide a concise final implementation report listing completed items, actual test results, live URLs, unresolved blockers and commands requiring user action. Do not mark untested or incomplete functionality as complete.

The assignment encourages AI tools but requires independent ownership. The developer must review the generated code and be able to explain, debug and modify it. This document is a proposed implementation plan, not evidence that any feature has already been built.
