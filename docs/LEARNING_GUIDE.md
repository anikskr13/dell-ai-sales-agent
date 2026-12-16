# Rebuild and debugging guide

Start by tracing a single enquiry in the running app. Register a fictional user and send "I need a laptop for coding". Inspect the POST /api/chat request, its reply and the manager timeline. Add a budget in another message. The second message works because of saved data.

## 1. Build the database before the chat

- In backend/app/config.py, Pydantic Settings converts environment strings into typed settings. This plays a similar role to Spring configuration properties. The local .env is outside the Docker build context. Compose injects the settings. The web bundle must never contain the provider key.
- database.py creates the SQLAlchemy engine (a connection pool) and Session constructor (a unit of work). A route dependency yields one session and closes it afterward. Unlike an implicit Spring transactional method, code must commit changes or enter a Session.begin() block. A flush issues SQL and obtains generated IDs without committing.
- models.py maps ordinary classes to tables, comparable to JPA entities. A user stores credentials. A customer holds consent and owns leads. Each new lead gets a conversation, with many messages and one evolving summary. Followup and Escalation describe independent work. Order and Appointment record separate purchase outcomes. Product has a stable SKU. KnowledgeChunk can point to a product or describe a general policy. InteractionLog records attempts. Report and EvaluationRun preserve aggregate evidence.
- migrations/env.py binds Alembic to the engine. versions/001_initial.py enables vector and creates the original schema. To add a column, change the model, run `alembic revision --autogenerate -m "describe change"` in backend with the intended database configured, inspect the generated upgrade and downgrade, then run `alembic upgrade head` and `alembic check`. Commit the revision. Never erase demo data to apply a change.
- catalog.json contains only illustrative configurations. seed.py looks up stable keys and re-embeds changed facts. Mark retired items unavailable instead of removing the row. Adding a new SKU also requires updating the SKU allowlist and prompt in agent/state.py and prompts.py. A source URL on its own does not prove a current quote.

## 2. Expose a small API

main.py is the application entry point. FastAPI routers are similar to grouped REST controllers. A Depends argument asks FastAPI to call that function and pass its result. schemas.py holds Pydantic request and response DTOs. Open http://localhost:8000/docs to inspect the actual schemas. Paths below are relative to /api.

| File | Routes and responsibilities |
|---|---|
| routes/auth.py | POST /auth/register creates a customer and profile, POST /auth/login verifies the password. current_user, customer and admin check token expiry, profile and role. |
| routes/products.py | GET /products applies budget, usage, RAM, screen and SKU filters. GET /policy shows simulation rules. |
| routes/customers.py | POST /leads opens a conversation. GET /leads/{id} and /customers/me restore the owner's context. GET /conversations/{id}/messages returns the transcript. PATCH /customers/me/preferences persists permission and channel. GET /customers/me/inbox lists sent inbox reminders. |
| routes/chat.py | POST /chat locks the owner and lead, checks for duplicates, calls the graph and stores both sides of a turn. |
| routes/admin.py | GET /admin/leads and /admin/leads/{id} list cohorts and show timelines. GET /admin/metrics supplies KPIs. GET /admin/followups and /admin/escalations show queues. PATCH /admin/escalations/{id} resolves an item. GET /admin/reports and /admin/evaluations show persisted evidence. POST /admin/demo/due/{id} and /admin/demo/report are local demo controls. |
| main.py | GET /health probes database connectivity and identifies the model. It does not test Groq or SMTP. The optional static mount serves the single-origin Render build. |

First implement registration and read-only product queries. Next send messages without tools, enforce ownership, and test duplicate IDs. An account with the wrong role should fail even if someone bypasses the frontend.

## 3. Trace the model and tools

1. agent/state.py defines a TypedDict used by LangGraph. A TypedDict helps readers and type checkers. Analysis, Requirements and Suggestion are Pydantic models that actually validate values at runtime.
2. graph.py builds a small graph per turn. load retrieves ten messages and saved facts. analyze handles direct stop/confirmation paths or calls the model. branch sends failed analysis to reply, urgent actions to execute and relevant questions to retrieve. decide updates the stage. execute runs permitted side effects. reply combines advice, authoritative cards and confirmed outcomes. persist updates the summary and records latency and costs. The route owns the final transaction.
3. prompts.py describes the analysis format. llm.py sets a 15-second request timeout, disables hidden SDK retries, validates output and retries once. GPT-OSS uses strict structured output. Empty or invalid responses lead to a retryable failure. Token counts include successful responses that fail later validation. Rejected requests may supply no usage.
4. retrieval.py performs exact SQL filtering before ranking with BGE. The dot product of unit vectors relates to cosine similarity. A smaller pgvector cosine distance means closer text. onnx_bge.py implements the compact deployment encoder using the first token and normalization. Check encoder dimensions before replacing weights. Never mix embeddings from different encoders in one index.
5. tools.py searches, fetches SKU details and compares sourced facts. create_order locks and rechecks the product. book_consultation checks time. schedule_followup delegates policy to the service. opt_out withdraws permission. escalate_to_human creates or reuses a manager queue entry. A model cannot pass raw SQL or choose an arbitrary function.
6. services/sales.py centralizes ownership, row locks, lead response mapping and cancellation. Run the simultaneous-order test before changing lock order. Every side-effecting path must lock the same customer first.

## 4. Understand delayed work

Read tasks.py like a Spring scheduled component plus a message consumer. Beat publishes ticks, Redis is the broker and the worker executes functions. The database knows when work is due. services/followups.py claims rows, recovers expired leases, applies local quiet hours, rechecks permission and writes the sent result. email.py creates MIME messages with stable IDs and optionally authenticates after STARTTLS.

services/reports.py loads a creation cohort, computes counts and percentiles, prompts only for a recommendation, validates its metric name and renders a text snapshot. The daily task delivers it. An exception during SMTP leaves an attempt count and next retry. One report date cannot have two different snapshots.

## 5. Connect the frontend

- App.jsx renders registration or login and selects the correct workspace. api.js configures Axios and formatted values. Session storage is per tab. Use a separate browser profile or new tab for the manager.
- CustomerChat.jsx owns current messages, pending requests, history and preference forms. A request ID must survive a retry. ChatMessage.jsx renders text and comparison sources. ProductCard.jsx displays source-backed details. Review order only opens the dialog. The next explicit confirmation sends product ID and price.
- AdminDashboard.jsx switches sections, requests filtered results and renders Recharts. MetricCard.jsx renders one value and its denominator. LeadDetails.jsx joins the conversation display with decisions and outcomes. Reports.jsx exposes the snapshot and delivery state. style.css handles layout and small screens. vite.config.js proxies development requests and nginx.conf proxies the production Compose build.
- tests/portal.test.jsx mounts React in jsdom. The API is mocked here. Use evaluation/smoke.py for real requests through the Docker frontend.

## 6. Debug by changing one thing

| Symptom | First check | How to verify the fix |
|---|---|---|
| Price did not change | Confirm which catalog file the built image contains. Rebuild the API image and recreate the service. | Query /api/products and ask a fresh question. Try the old card and expect a price mismatch. |
| PostgreSQL reports missing vector | Inspect migration logs and the exact database URL without printing credentials. | Run alembic check and the search test. |
| Chat says retry | Read interaction_logs.error for timeout, invalid_output, provider status or rate_limit. | Wait for the quota window and retry the same ID. Count one assistant message and separate attempt logs. |
| No reminder arrived | Check consent, preferred channel, local time, status, due_at, last delivery and open escalations. | Check the Beat and worker logs, then Mailpit or the inbox. An abandoned lease needs three minutes. |
| Conversion rate is empty | Check cohort dates and total. | Create a new lead in range and confirm an order. The rate is undefined for zero leads. |
| Render will not stay awake | Check free-service inactivity, memory and pipeline limits. | Use the deployment checklist. Do not promise an overnight SLA. |

Finally read evaluation/cases.json and run_evaluation.py. Add a failing case before changing a prompt. Retain prior measured results. Read deploy/start.sh and the two deployment Dockerfiles last. The local services are separate processes. The free preview shares one process container. Review all AI-assisted code, explain why each safeguard exists and reproduce the workflow independently.
