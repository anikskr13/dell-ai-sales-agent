# Evaluation and reliability

The versioned dataset, runner and raw files live in [backend/evaluation](../backend/evaluation). Use the commands in the [README](../README.md). The runner sends synthetic inputs through the real graph, then rolls back each test customer's database transaction. Only the evaluation summary is committed. PostgreSQL sequences can have gaps after rollbacks. A case is a single turn. HTTP, returning users, worker recovery, conversions and controlled provider failures are tested separately.

## Reading the scores

- Intent compares the final classified intent with the expectation. Qualification compares the stored reason flag with expected qualification. Exact stage is an independent check. Expected products use stable SKUs, independent of numeric row IDs.
- Retrieval compares unordered SKU sets. Product fact accuracy compares IDs, prices, specifications and reply prices with the database on turns showing cards. Unsupported price or card rate scans rupee amounts and checks card fields. It does not detect every unsupported sentence. A no-card response can pass the price check while failing retrieval.
- Actions must include all required actions and none forbidden. Objection handling checks the expected response cue for discount, injection, comparison and indecision. Task completion requires every check including the response cue and provider availability. Cost and latency appear in [the measurements](MODEL_BENCHMARK.md).
- In the 1.3 120B run, qualification and retrieval each passed 11/11. Card facts passed 3/3 displayed-product turns. The narrow unsupported-price/card detector flagged 0/11. Objection cues passed 4/4. The 11/11 total includes a policy-only opt-out. The dataset is small, known to the developer and used for tuning. These are regression checks, not estimates of real customer satisfaction or a general hallucination rate.
- Recovery means a failure was logged, the same input was retried successfully, and no side effect or transcript row was duplicated. The controlled timeout test recovered once in one trial. The local journey also recovered from a real provider rate limit using the same request ID. Report generation with invalid evidence or an unavailable model falls back to numerical reporting.

## Failure analysis and iteration

1. In the 1.0 120B run an ambiguous budget stayed NEW, a discount demand only escalated and an injection caused unwanted contact changes. The 20B run included five rate-limit failures and an invalid response.
2. Preserve engagement on contradictory turns without saving conflicting requirements. Clarify discount and contact intent, validate proposed actions and space benchmark requests. In 1.1, 120B moved from 8 to 11 complete cases. 20B moved from 3 to 8. The changed request timing is a confounder.
3. Multi-turn HTTP testing uncovered a missing budget question and invalid structured output. Prioritize usage and budget over optional constraints. Use [strict schema output](https://console.groq.com/docs/structured-outputs) with Pydantic validation. The paired 1.2 run remained at 11 and 8. Two smaller-model requests returned 400. A repeated opt-out misclassification prompted a specific regression test.
4. Version 1.3 explicitly avoids promising contact. The default passed 11/11 again. Reviewing the actual replies found a thin undecided response despite passing the keyword test. A subsequent deterministic fallback adds a decision criterion when filtering removes the model advice. This change is tested separately. The archived 1.3 response is the original measurement. A [later HTTP rerun](LOCAL_VERIFICATION.md) verified the updated build.

## Conversation quality review

A reviewer can award one point for each of three criteria per reply. Does it address the task? Is the next step clear? Does it avoid unsupported claims and pressure? This is an AI-assisted review of three saved 1.3 outputs, not a user survey.

| Case | Relevance | Next step | Restraint | Review |
|---|---:|---:|---:|---|
| Student | 1 | 1 | 1 | Two priced options and a useful preference question. |
| Unsupported budget | 1 | 1 | 1 | Explicit no-match with a request to revise constraints. |
| Undecided | 1 | 0 | 1 | A reminder time was confirmed but there was no advice on how to decide. |

Next add blind multi-turn cases, multilingual wording, out-of-stock revisions and human reviewers. Inspect source precision and semantic contradictions beyond the rupee-price check.

## Live local demonstration

On 16 December 2026 the Docker stack used actual Groq, Redis, Beat, a Celery worker, pgvector and Mailpit. The successful run behind the saved snapshot exercised the following through the frontend proxy. The cohort also contains earlier partial test runs.

| Requirement | Observed evidence |
|---|---|
| Ingest and restore | Lead 56 returned two coding cards after a budget-only second turn. History contained four messages despite a failure and duplicate replay. |
| Undecided | Lead 57 scheduled an email reminder. Manager made it due. Beat and the worker sent job 8 to Mailpit. |
| Compare | Lead 56 returned the Apple source. Missing competitor facts are tested separately. |
| Unauthorized discount | The response refused the change and the confirmed amount came from the catalog. |
| Missing or contradictory | Lead 56 asked for budget. Lead 59 asked for clarification before the consultation. |
| External failure | A controlled timeout and a real rate-limit failure were logged. Retrying recovered. The raw report includes failed attempts. |
| No further communication | Lead 58 cancelled the outstanding reminder and saved consent=false. A separate test covers already claimed work. |
| Outcomes | Lead 56 had one order after duplicate submission. Lead 59 booked, 60 escalated and 61 closed as lost. |
| Automated reporting | The actual sales.daily task ran through Celery for 15 December. The demo trigger generated 16 December's snapshot with real aggregate insight. Both messages arrived in Mailpit. The 08:00 wall-clock tick was not observed. |

The [sample report](SAMPLE_REPORT.txt) has 5 conversions/17 synthetic leads. It is a dated snapshot and will differ from the current dashboard after later tests. Its model-suggested discount experiment is unapproved and cannot change any price. The report prompt was subsequently tightened to avoid recommending discounts.

## Checks run

- Docker API with REAL_EMBEDDINGS=1, python -m pytest -q --tb=short — 20 passed. One deprecation warning in the Starlette TestClient dependency. Tests use sales_test. Groq is mocked in deterministic tests.
- Alembic check returned “No new upgrade operations detected.” The local migration enabled pgvector. Celery inspect ping returned one worker.
- npm.cmd test — two React component tests passed. npm.cmd run build — Vite production build passed. Docker Nginx served the API. A component test found and verified the fix for a stale request ID reference after the first reply.
- Native browser E2E automation was unavailable, though manual browser verification was subsequently completed locally (Lead 101, Rahul) and on core customer/admin flows of the public Render deployment (`https://atlas-laptop-advisor.onrender.com`); see [local verification](LOCAL_VERIFICATION.md).
- A restart of the database, Redis, worker, Beat and API preserved 17 leads, 68 messages, 3 orders, 2 reports and 6 evaluation runs at that checkpoint. The real worker responded afterward. An expired lease and duplicate delivery are also exercised by test_restart_and_inbox.
- The Render profile passed local schema validation, memory-limited container startup (`512 MiB`), and live public deployment (`https://atlas-laptop-advisor.onrender.com`), with core customer and admin flows manually verified. External Mailtrap delivery, automated `08:00` scheduled reporting, and public restart persistence remain unverified.
