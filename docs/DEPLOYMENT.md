# Render deployment runbook

Status on 16 December 2026 — locally tested containers and schema, no public deployment. The spending ceiling is ₹0. No paid plan, disk, dedicated background worker, cron service or subscription is part of this Blueprint.

## Before connecting accounts

- Review [Render Free limits](https://render.com/docs/free) and [Blueprint fields](https://render.com/docs/blueprint-spec). The free web service can sleep after 15 minutes of inactivity. Free Postgres expires after 30 days. Free Key Value loses queued data on restart. Free web services cannot use SMTP ports 25, 465 or 587. A workspace has limited free instance hours, build minutes and bandwidth. Verify remaining quotas, billing controls and eligibility first. Stop if any resource, overage or build would incur charges. Use a workspace without a payment method when available.
- The three resources in [render.yaml](../render.yaml) explicitly use the free plan. One Singapore web service runs the SPA, FastAPI, a solo Celery worker and Beat. One Postgres 16 service holds authoritative state. One Key Value service uses noeviction. Both stores deny external clients. [Render supports pgvector](https://render.com/docs/postgresql-extensions). The initial migration enables vector.
- Use an eligible free Groq account with 120B access. Use a free [Mailtrap Email Sandbox](https://docs.mailtrap.io/email-sandbox/setup) if available. Open the sandbox's SMTP settings and copy its SMTP username and password. Choose the sandbox, not a transactional sending domain. Use port 2525 and STARTTLS. If any provider requires a purchase, keep the local Mailpit setup.
- Compare the four secrets in [.env.render.example](../.env.render.example) with your provider settings. Choose a new random manager password of at least 12 characters. Keep it separate from your local password. Never enter real customer information. Anyone with the application URL can register and use inference. Restrict exposure to the evaluation window, monitor usage, and add invitations and quotas before wider distribution.

## 1. Connect GitHub

1. Sign in to GitHub and choose **New repository**. Create a private repository without a README, license or initial commit. Record its HTTPS URL.
2. In PowerShell, open the project root. Run the following after replacing OWNER and REPO. If origin already exists, inspect it and skip the add command when it points to the intended repository. Do not force-push.

```powershell
git status --short
git log --oneline
git check-ignore .env
git ls-files .env
git remote -v
git remote add origin https://github.com/OWNER/REPO.git
git push -u origin main
```

The ignore check should print .env and the tracked-file check should print nothing. If Windows reports dubious ownership for this project, first verify the path and owner. For this local checkout only, Git can be invoked with the option `-c safe.directory=C:/Users/Anik/Desktop/CredResolveAssignment` immediately after `git`. Never trust all directories. Sign in using Git Credential Manager when prompted. Confirm the GitHub tree includes both Dockerfiles, migrations, the frontend lockfile and render.yaml. Keep the private assignment PDF and .env off GitHub.

## 2. Create the Blueprint

1. In Render select **New → Blueprint**. Connect GitHub, grant access only to that repository, select branch main and root path render.yaml. See [Render Blueprints](https://render.com/docs/infrastructure-as-code).
2. Review the proposed resources. All three must be free. If a name is taken, change it in YAML and update matching service references. Commit the change and refresh the preview. If a required free database or Key Value slot is occupied, do not replace existing data or accept an upgrade.
3. Enter GROQ_API_KEY, ADMIN_PASSWORD, SMTP_USERNAME and SMTP_PASSWORD in the secret prompts. JWT_SECRET is generated automatically. DATABASE_URL and REDIS_URL come from private service references. Do not paste the local .env. CORS_ORIGINS is same-origin. The browser uses relative /api requests. No separate frontend domain is required.
4. Apply only after the console confirms eligibility and zero charges. Watch the web service build. The Dockerfile builds React, installs CPU ONNX Runtime, verifies model hashes, and bundles the frontend. At startup the script runs migrations and seed before starting all three processes. A seed initializes the manager once. Editing ADMIN_PASSWORD later does not rotate the stored hash.
5. Check logs for migration success and the healthy /api/health endpoint. Copy the actual HTTPS URL displayed by Render. Automatic deployment is disabled. After subsequent pushes use **Manual Deploy → Deploy latest commit** when quota permits. Blueprint configuration changes may also require a Blueprint sync.

## 3. Verify the actual URL

Replace the placeholder with the URL shown on Render. Never publish an untested URL.

```powershell
$base = 'https://REPLACE-WITH-ACTUAL-HOST'
Invoke-RestMethod "$base/api/health"
Invoke-RestMethod "$base/api/products?budget=70000"
```

1. Verify the page, registration, login and a fresh 120B chat. Confirm the source links, two coding matches and unauthorized discount refusal.
2. Use two fictional accounts. Confirm an order on one. Enable sandbox email and schedule a reminder on the other. Verify the dashboard, inbox isolation and actual sandbox receipt. To test a due job on a controlled preview, temporarily enable DEMO_MODE, redeploy, use the manager's demo trigger during contact hours, then disable it. Recheck quota before redeploying.
3. Keep the service awake through the 08:00 tick for a real scheduling check or verify the previous-day catch-up after it wakes. Inspect the report and mailbox. Restart from the Render dashboard and confirm the same history, queue and conversions. Record timestamps and the observed URL in the checklist only after these checks.
4. Free hosting cannot guarantee delivery while asleep. On wake, due jobs are reclaimed and the prior day can catch up. More than a day asleep can leave report gaps. A permanently running worker plus scheduler and persistent database would require separate infrastructure or existing capacity outside this zero-spend preview. Do not rely on this preview as a production deployment.
5. If a check fails, inspect service logs, the actual provider rate limits, internal connection references, sandbox credentials, database expiry and memory. Keep sensitive values out of screenshots. Back up authorized data before expiry. Remove unneeded preview resources through the owner account when finished, after preserving required data.

## Local deployment evidence

The Blueprint parsed with PyYAML and validated against [Render's JSON schema](https://render.com/schema/render.yaml.json). The Render image was built using a local wheel cache, started with a separate PostgreSQL database and Redis logical database, and tested under a 512 MiB Docker memory cap. A real 120B coding query returned I5440 and I3530. One post-chat sample showed 364.6 MiB. This is a point measurement on local CPU. Render CPU speed, remote SMTP, account eligibility, external URLs, cold starts and uptime remain unverified.
