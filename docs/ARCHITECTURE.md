# Architecture

Atlas is one Python application with a web process and background jobs. React uses authenticated HTTP. Postgres owns state. Redis transports work. The agent has no database credentials or unrestricted tool interface in its prompts.

```mermaid
flowchart LR
  Shop[Customer chat] --> API[FastAPI]
  Admin[Manager dashboard] --> API
  API --> G[LangGraph]
  G --> L[Groq GPT OSS]
  G --> T[Python sales tools]
  T --> DB[(PostgreSQL + pgvector)]
  API --> DB
  B[Beat] --> Q[Redis]
  Q --> W[Celery]
  W --> DB
  W --> R[Report service]
  R --> DB
  R --> L
  W --> M[Mailpit or sandbox SMTP]
  R --> M
  Eval[Evaluation CLI] --> G
```

## Why these components

React and Vite allow separate customer and manager screens. Tailwind supplies utility styles, DM Sans is bundled locally, Axios attaches the signed token and Recharts visualizes the counts. FastAPI exposes the request contract at /docs. Pydantic validates client and model data. SQLAlchemy transactions and Alembic revisions support ownership, concurrency and schema changes. pgvector keeps retrieval in the catalog database. LangGraph makes conditional paths observable. Splitting Beat from workers lets the worker recover due jobs independently. Web chat keeps prices and sources visible, and sandbox SMTP exercises delivery without real outreach. See [model measurements](MODEL_BENCHMARK.md).

## Relationships and boundaries

```mermaid
erDiagram
  USERS ||--o| CUSTOMERS : profile
  CUSTOMERS ||--o{ LEADS : opens
  LEADS ||--o{ CONVERSATIONS : owns
  CONVERSATIONS ||--o{ MESSAGES : contains
  PRODUCTS ||--o{ ORDERS : identifies
  PRODUCTS o|--o{ KNOWLEDGE_CHUNKS : grounds
  LEADS ||--o| ORDERS : converts
  LEADS ||--o| APPOINTMENTS : books
  LEADS ||--o{ FOLLOWUPS : queues
  LEADS ||--o{ ESCALATIONS : flags
  LEADS o|--o{ INTERACTION_LOGS : measures
```

Reports are unique by local report date. Evaluation runs store model, prompt version, metrics and failed examples. Report generation logs have no lead ID and are excluded from chat KPIs. Orders and appointments each have a unique lead ID. The locked lead's closed stage prevents competing outcome types. Storage uses timezone-aware timestamps, UTC in application code and Decimal monetary fields. JSON cards preserve historical prices. New queries use the latest catalog.

## Request path

1. Authentication verifies Argon2 hashes and issues HS256 tokens for eight hours. Protected routes reload roles from the database. The UI uses session storage. Customer queries filter on the authenticated profile, and admin routes depend on the manager role.
2. Chat locks customer then conversation and lead. A payload hash prevents reusing an ID for different inputs. A successful replay returns its stored response. An older failed turn cannot overwrite newer context.
3. Load the latest ten messages and summary. Detect unambiguous stop requests before calling Groq. Typed analysis proposes intent, updated requirements, missing information, objections, stage, next action and reminder details. Model output is untrusted. Retry once for invalid output or transient failure.
4. Apply hard filters first, including stock, ceiling, usage and supported RAM/screen constraints. Rank the small shortlist with cosine distance between BGE query and stored text embeddings. Product cards and numbers are constructed from rows. Only the sourced Apple comparison is supported. Free-form notes are context, not hard filters.
5. Validate and execute at most one side-effecting action. An order requires the client confirmation flag, ID and matching current price under a row lock. An appointment requires a future timestamp. A proposed action alone cannot pay, discount or book. The UI presents a review step.
6. Persist messages, summary, executed actions, latency and token use in the transaction. A handled provider error commits the failure with its input and retry flag. Other unhandled transaction failures roll back. Long model calls hold per-customer locks, so contention is a scaling concern.

## Job design

The model proposes a reason, delay, channel and context. Stored consent and channel win. Follow-ups default to 09:00–20:00 India time, at most one pending per lead, 24 hours between deliveries to one customer, three completed or exhausted jobs per lead and three attempts per job. A declined permission, closed lead or open escalation blocks sending. A withdrawn consent cancels all outstanding reminders for the profile. A worker composes the reminder from the latest discussion and requirements. It sends a single reminder per decision.

Every 15 seconds Beat asks workers to claim due or abandoned jobs with FOR UPDATE SKIP LOCKED and a three-minute lease. Delivery rechecks the row and profile with locks before writing the inbox or sending SMTP. Backoff is two then four minutes, adjusted for contact hours. Database state survives a broker restart. SMTP Message-ID is stable per job or report. A crash after SMTP acceptance but before database commit can cause another send. A delivery already accepted cannot be recalled.

At 08:00 local time the prior day's lead-creation cohort is snapshotted. A minute tick retries delivery and checks for a missed previous-day report after 08:00. The per-date PostgreSQL advisory lock and unique date prevent duplicate rows. Earlier missed dates require an explicit backfill. Reports are snapshots. A demo snapshot created today also occupies today's report date. The model sees aggregates and proposes a pattern and experiment with a metric key. The server validates the key and inserts its actual value. Numeric reporting continues if the insight fails.

## Topologies

Compose runs seven services with persistent Postgres, Redis and Mailpit volumes. Only loopback ports are published. On Render's free tier a single container serves the compiled frontend and runs API, solo worker and Beat with a smaller ONNX BGE encoder. A shell supervisor exits if any child exits. Use a single replica in this topology. [Deployment guide](DEPLOYMENT.md) explains sleep and persistence limits.
