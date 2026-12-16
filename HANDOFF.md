# Atlas handoff

The Dell laptop sales assignment is implemented locally. The original 12 commits through 3a31b2a were pushed and verified on [GitHub main](https://github.com/anikskr13/dell-ai-sales-agent). Public deployment and submission remain open. The budget is ₹0. Use only synthetic customers, illustrative INR prices, simulated orders and appointments, and sandbox mail.

## Where to look

- Read IMPLEMENTATION.md, README.md and docs/REQUIREMENTS_CHECKLIST.md. The five-page FDE PDF is local only. docs/LEARNING_GUIDE.md explains the code and docs/ARCHITECTURE.md shows the flow.
- frontend/src contains React, Vite, Tailwind, Axios and Recharts. App.jsx handles login and role selection. pages/CustomerChat.jsx and AdminDashboard.jsx use api.js.
- backend/app is a FastAPI modular monolith. routes/ handles authentication, ownership, chat and admin APIs. models.py and migrations/ under backend define SQLAlchemy/Postgres storage. seed.py indexes catalog.json with BGE and pgvector.
- agent/graph.py orchestrates LangGraph analysis, retrieval, validated tools and persistence. Groq uses openai/gpt-oss-120b. services/ and tasks.py handle consent, leased reminders, reports and SMTP via Redis, Celery and Beat. Postgres owns durable state.

## Start and stop

Use PowerShell from the repository root with Docker Desktop running Linux containers. This checkout already has an ignored .env and built images. For a fresh clone run `python configure.py` once with Python 3.12, set GROQ_API_KEY in .env, then run `docker compose build api frontend`. The original build used a local verified wheel cache due to slow downloads.

```powershell
docker compose up -d --no-build --wait
docker compose ps
Invoke-RestMethod http://localhost:8080/api/health
```

Startup migrates and seeds. Stop with `docker compose stop`. Keep the volumes. Compare .env.example for POSTGRES_PASSWORD, DATABASE_URL, REDIS_URL, JWT_SECRET, ADMIN_EMAIL, ADMIN_PASSWORD, LLM_MODEL, EMBEDDING_MODEL, CORS_ORIGINS, SMTP_HOST/PORT, SMTP_USERNAME/PASSWORD, SMTP_TLS, REPORT_RECIPIENT, TIMEZONE and reminder limits. Compose uses Mailpit. DEMO_MODE=true enables local triggers. The initial manager password is seeded once. Never print, share or commit secrets.

## Manual walkthrough

1. Open http://localhost:8080 and register a fictional customer. In a separate browser profile sign in with the manager credentials from .env. Check desktop and mobile layouts.
2. Ask for a coding laptop, then specify ₹70,000. Expect two sourced cards. Reload and verify history. Compare with MacBook Air M2. Ask for 50% off and verify refusal.
3. Review and confirm one simulated order. Verify one conversion in Leads. Start another enquiry, give incompatible price limits and expect clarification. Confirm a future consultation.
4. Enable email in Preferences. Ask for a reminder tomorrow while undecided. In manager Follow-ups choose Make due now during 09:00–20:00 India time. Allow a Beat poll and check http://localhost:8025. Use a fresh customer to test inbox delivery because of the 24-hour gap.
5. Queue another reminder and request no further communication. Verify cancellation and persisted opt-out. In a new enquiry request a human and resolve the escalation as manager.
6. For failure recovery replay an authenticated POST /api/chat with a fresh request ID and X-Demo-Failure set to true. Retry the identical body without that header. Check one saved turn. See backend/evaluation/smoke.py for the request format.
7. Review Overview, Reports and AI evaluation. The demo snapshot is unique per date. Check Mailpit for delivery. The scheduled task can be invoked with `docker compose exec -T api celery -A app.tasks call sales.daily`.

## Existing evidence

20 backend tests with real BGE, two React jsdom tests, production build, seven mandatory HTTP scenarios and restart persistence passed. The latest 120B v1.3 benchmark passed 11/11, p50 1,112 ms and p95 6,062 ms. Paired v1.2 results were 11/11 for 120B and 8/11 for 20B. These are small synthetic runs. A subsequent fallback for undecided shoppers passed the local smoke test. See docs/LOCAL_VERIFICATION.md, MODEL_BENCHMARK.md, EVALUATION.md, UNIT_ECONOMICS.md and SAMPLE_REPORT.txt in docs/. Browser control was unavailable. Visual review and the actual 08:00 scheduled tick remain unverified.

## Finish deployment and submission

1. Follow docs/DEPLOYMENT.md. Skip repository creation and initial push. Connect the existing GitHub repository to Render, select main and render.yaml. The schema and compact ONNX image were tested locally at 512 MiB. No public URL exists yet.
2. Verify all three resources are free and no overage is possible. Stop before any charge. One web container runs React, API, worker and Beat alongside managed Postgres and Key Value. Enter GROQ_API_KEY, ADMIN_PASSWORD and sandbox SMTP_USERNAME and SMTP_PASSWORD privately. See .env.render.example for Mailtrap sandbox port 2525 and STARTTLS. Render supplies database, Redis and JWT values.
3. Verify HTTPS, health, both roles, chat, conversions, sandbox delivery, reporting and persistence after restart. Free web sleep delays jobs, free Postgres expires after 30 days and free Redis can lose queued work. SMTP may duplicate after a crash. Do not claim continuous uptime.
4. Record verified links and limitations in the README and checklist, commit and push. Check assignment instructions for submission format, repository access and deadline. Prepare a live unscripted walkthrough. Obtain explicit approval before submitting externally.
