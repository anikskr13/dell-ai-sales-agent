# Render deployment runbook

Status on 16 December 2026 — **Public Render deployment completed** at [https://atlas-laptop-advisor.onrender.com](https://atlas-laptop-advisor.onrender.com). All three free-tier services in the Singapore region are provisioned and operational (`atlas-laptop-advisor` Docker web service, `atlas-sales` PostgreSQL 16, and `atlas-queue` Valkey 8 / Redis-compatible service), with Groq API and Mailtrap sandbox SMTP configured via Render environment variables. The spending ceiling is ₹0. No paid plan, disk, dedicated background worker, cron service or subscription is part of this Blueprint.

## Before connecting accounts

- Review [Render Free limits](https://render.com/docs/free) and [Blueprint fields](https://render.com/docs/blueprint-spec). The free web service can sleep after 15 minutes of inactivity. Free Postgres expires after 30 days. Free Key Value loses queued data on restart. Free web services cannot use SMTP ports 25, 465 or 587. A workspace has limited free instance hours, build minutes and bandwidth. Verify remaining quotas, billing controls and eligibility first. Stop if any resource, overage or build would incur charges. Use a workspace without a payment method when available.
- The three resources in [render.yaml](../render.yaml) explicitly use the free plan. One Singapore web service runs the SPA, FastAPI, a solo Celery worker and Beat. One Postgres 16 service holds authoritative state. One Key Value service uses noeviction. Both stores deny external clients. [Render supports pgvector](https://render.com/docs/postgresql-extensions). The initial migration enables vector.
- Use an eligible free Groq account with 120B access. Use a free [Mailtrap Email Sandbox](https://docs.mailtrap.io/email-sandbox/setup) if available. Open the sandbox's SMTP settings and copy its SMTP username and password. Choose the sandbox, not a transactional sending domain. Use port 2525 and STARTTLS. If any provider requires a purchase, keep the local Mailpit setup.
- Compare the four secrets in [.env.render.example](../.env.render.example) with your provider settings. Choose a new random manager password of at least 12 characters. Keep it separate from your local password. Never enter real customer information. Anyone with the application URL can register and use inference. Restrict exposure to the evaluation window, monitor usage, and add invitations and quotas before wider distribution.

## 1. GitHub repository

The source code is hosted on GitHub (`https://github.com/anikskr13/dell-ai-sales-agent`, branch `main`). If deploying from a fork or separate repository, verify ignored files and tracking status before pushing:

```powershell
git status --short
git log --oneline
git check-ignore .env
git ls-files .env
git remote -v
```

The ignore check should print `.env` and the tracked-file check should print nothing. Confirm the GitHub tree includes both Dockerfiles, migrations, `frontend/package-lock.json`, and `render.yaml`, and keep any private `.env` or assignment PDF off GitHub.

## 2. Create the Blueprint

1. In Render select **New → Blueprint**. Connect GitHub, grant access only to that repository, select branch main and root path render.yaml. See [Render Blueprints](https://render.com/docs/infrastructure-as-code).
2. Review the proposed resources. All three must be free. If a name is taken, change it in YAML and update matching service references. Commit the change and refresh the preview. If a required free database or Key Value slot is occupied, do not replace existing data or accept an upgrade.
3. Enter GROQ_API_KEY, ADMIN_PASSWORD, SMTP_USERNAME and SMTP_PASSWORD in the secret prompts. JWT_SECRET is generated automatically. DATABASE_URL and REDIS_URL come from private service references. Do not paste the local .env. CORS_ORIGINS is same-origin. The browser uses relative /api requests. No separate frontend domain is required.
4. Apply only after the console confirms eligibility and zero charges. Watch the web service build. The Dockerfile builds React, installs CPU ONNX Runtime, verifies model hashes, and bundles the frontend. At startup the script runs migrations and seed before starting all three processes. A seed initializes the manager once. Editing ADMIN_PASSWORD later does not rotate the stored hash.
5. Check logs for migration success and the healthy /api/health endpoint. Copy the actual HTTPS URL displayed by Render. Automatic deployment is disabled. After subsequent pushes use **Manual Deploy → Deploy latest commit** when quota permits. Blueprint configuration changes may also require a Blueprint sync.

## 3. Public deployment verification & boundaries

Deployed public URL: **[https://atlas-laptop-advisor.onrender.com](https://atlas-laptop-advisor.onrender.com)**

### Verified on the public deployment

- Public HTTPS access to the web application and API endpoints.
- Customer registration and authentication.
- Live Groq `openai/gpt-oss-120b` conversation and product recommendations with rendered product cards.
- Admin authentication and cloud PostgreSQL integration (`atlas-sales` reflects newly created cloud leads in the analytics dashboard).

### Not yet verified on the public deployment

- External Mailtrap sandbox SMTP email delivery from the hosted Render instance.
- Automatic `08:00 Asia/Kolkata` daily scheduled report execution on Render.
- Public Render container restart / database persistence checks and full re-execution of every production edge-case scenario.

### Operational checks for future updates

Replace `<url>` with `https://atlas-laptop-advisor.onrender.com` if running smoke checks after a manual deploy:

```powershell
$base = 'https://atlas-laptop-advisor.onrender.com'
Invoke-RestMethod "$base/api/health"
Invoke-RestMethod "$base/api/products?budget=70000"
```

1. Free hosting cannot guarantee background job execution while asleep (sleeps after 15 minutes of inactivity). On wake, due jobs are reclaimed and the prior day's report can catch up; more than a day asleep can leave report gaps. A permanently running worker plus scheduler and persistent database would require separate infrastructure or a paid plan outside this zero-spend deployment.
2. If troubleshooting a deployment, inspect Render service logs, provider rate limits, internal connection references, sandbox credentials, database expiry (30-day free Postgres limit), and memory usage. Keep sensitive values out of screenshots and public logs.

## Local pre-deployment container evidence

Prior to Render provisioning, the Blueprint parsed with PyYAML and validated against [Render's JSON schema](https://render.com/schema/render.yaml.json). The Render image (`backend/Dockerfile.render`) was tested locally against a separate PostgreSQL database and Redis logical database under a 512 MiB Docker memory cap, where a real 120B coding query returned `I5440` and `I3530` with a post-chat memory sample of 364.6 MiB. Note that external Mailtrap delivery, automated 08:00 scheduled reporting, public restart persistence, and long-term free-tier uptime remain unverified on the live Render instance.
