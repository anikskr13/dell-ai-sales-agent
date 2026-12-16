# FDE assignment evidence

Checked 16 December 2026. Status refers to local Docker unless explicitly noted. The five-page assignment and implementation plan were read before development. Paths in the table refer to backend/app unless another location is shown.

| PDF section | Evidence | Status |
|---|---|---|
| 1–2 and 3A. Business and measurable outcome | [Business](BUSINESS.md) covers Dell's offering, customer groups, journey, objections, funnel, conversions and measurement. [Architecture](ARCHITECTURE.md) explains the web and sandbox choices. | Documented. No real economic impact claimed. |
| 3B. Model selection, integration and alternatives | agent/llm.py, prompts.py, state.py, retrieval.py, onnx_bge.py and [paired runs](MODEL_BENCHMARK.md) | Two real Groq configurations and two retrieval strategies measured. Speech omitted by design. |
| 3C. Receive customers, understand intent, ask questions and qualify | routes/auth.py, customers.py, chat.py, agent/graph.py, services/sales.py and frontend/src/pages/CustomerChat.jsx | Real multi-turn HTTP and backend tests passed. |
| 3C. Personalize, pitch, compare, handle objections and retrieve pricing | catalog.json, seed.py, agent/retrieval.py and tools.py, frontend/src/components/ProductCard.jsx | Manufacturer-linked facts and simulated amounts. Covered by test_catalog.py and live cases. |
| 3C. Act, book, remember, convert and escalate | agent/tools.py, routes/admin.py and frontend/src/pages/LeadDetails.jsx | Confirmed simulated orders, consultations and manager review. Concurrent confirmation and stale price tests passed. |
| 3D. Choose next contact, channel, timing and context | agent/state.py, prompts.py, services/followups.py, email.py and tasks.py | Real reminder reached Mailpit. Inbox, quiet hours, retries, cancellation, lease and consent tests passed. |
| 3D. Stop contact and involve humans | services/sales.py, agent/tools.py and worker-side checks | Closed lead and opt-out stop reminders. Escalation queue and authorization tested. |
| 3E. Summaries, dispositions, qualification, intent and outcome | models.py, services/reports.py and /api/admin/leads/{id} | Database timeline and summary in [sample](SAMPLE_REPORT.txt). |
| 3E. Product demand, funnel, objections, loss, reminders, latency, usage and cost | services/reports.py, frontend/src/pages/AdminDashboard.jsx and Reports.jsx | Metrics tested. Demand means displayed cards. UI component tests and production build passed. |
| 3E. Actionable patterns and automatic daily delivery | tasks.py and services/reports.py | Celery daily task, retry and actual sandbox receipt checked. Cron configured. No waiting for the next real 08:00 tick. |
| 3F. Product facts, qualification, quality, objections, conversion, unsupported claims, completion, costs and recovery | [Evaluation](EVALUATION.md), [raw results](../backend/evaluation/results), [unit economics](UNIT_ECONOMICS.md) | Regression runs, synthetic rubric and failure examples recorded. No human satisfaction data. |
| 4. Mandatory demonstration | [HTTP runner](../backend/evaluation/smoke.py), [recorded run](LOCAL_VERIFICATION.md), backend/tests/test_chat.py | All seven scenarios passed locally. Use fresh messages for the actual presentation. |
| 5. Deliverables | Git history, README, all docs above, [learning guide](LEARNING_GUIDE.md), Dockerfiles, render.yaml, .env.example and .env.render.example | Source and local evidence complete. Public deployment is outstanding by request. |
| 5. Live service | [Deployment runbook](DEPLOYMENT.md) | Render image tested locally, schema validated. No GitHub push, paid service, remote SMTP test, public URL or public verification. |
| 6. Independent ownership and synthetic data | [Learning guide](LEARNING_GUIDE.md), seeded examples and sandbox-only delivery | AI assistance disclosed. Independent explanation and live presentation remain the developer's responsibility. |
| 7–8. Five-day window, business value, ability to adapt | Commit history, price reindex tests, failure handling, demo instructions and limitations | Evidence provided. Submission and external evaluation not performed. |

Remaining checks are visual browser review, actual account-side Render provisioning, public persistence/HTTPS/email and the real timed report. The free tier cannot guarantee uninterrupted background work.