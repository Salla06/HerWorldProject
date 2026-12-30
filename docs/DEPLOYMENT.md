# Deployment

**Status: not deployed yet.** The configuration below exists in the repository; every external
account (Render, domain, email) still has to be created by the project owner.

## Architecture
Render (Frankfurt region): one Docker web service (`Dockerfile`) and a managed PostgreSQL database, described in
`render.yaml` (Blueprint). Static files are served by WhiteNoise; uploaded files by Django.

The container installs Pango (for WeasyPrint) and the requirements and runs `collectstatic`. Each start runs
`prepare_site` (database update; on an empty database the starter content and the first team account; logos put
back), then gunicorn (2 workers).

**Free plan first** (owner's decision, 30 Dec 2026), to show the site to the team. Its limits
(https://render.com/docs/free, read on 30 Dec 2026): the database expires 30 days after creation, then Render waits
14 days and deletes it; no backups; the site sleeps after 15 minutes without visitors; no Shell; no disk, so photos and
audio uploaded in the admin disappear at each restart (the organisations' logos are put back); outgoing ports 25,
465 and 587 are blocked. **No real participants on this plan.**

## From the free plan to the paid plan
Do this before participants join, and at the latest 30 days after the database was created.
1. In `render.yaml`: web service `plan: 0.5c-512mb`; add
   `disk: {name: herworld-media, mountPath: /var/data, sizeGB: 1}` and the variable `MEDIA_ROOT` = `/var/data/media`;
   database `plan: 0.1c-256mb`, `diskSizeGB: 1`. Check current prices first (about $14 a month on 30 Dec 2026).
2. Owner: add the card in Render, then merge. Render applies the change to the same service and the same database.
   **Do not delete or recreate the database**: its accounts and content stay in it.
3. Check in Render that the database shows the paid plan. If it still says Free, change it there (database page,
   *Compute plan*): a Render user reported that a change from the file was not applied.
4. Upload photos and audio again, if any were added while on the free plan.
5. Set `EMAIL_PORT` back to 587 (or remove it). Decide on backups. Delete the test accounts.

## Environment variables
| Variable | Value | Set by |
|---|---|---|
| `DJANGO_DEBUG` | `false` | render.yaml |
| `DJANGO_SECRET_KEY` | random | render.yaml (generated) |
| `DATABASE_URL` | from the Render database | render.yaml |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | `admin`, random. Read only when no superuser exists | render.yaml (generated) |
| `MEDIA_ROOT` | `/var/data/media` | render.yaml, paid plan only |
| `RENDER_EXTERNAL_HOSTNAME` | the free `….onrender.com` address, always accepted | Render, automatically |
| `DJANGO_ALLOWED_HOSTS` | `your-domain` | owner, only with a bought address |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://your-domain` | owner, only with a bought address |
| `SITE_URL` | `https://your-domain` | owner, only with a bought address |
| `TRUSTED_PROXY_COUNT` | `1` (default); `2` if Cloudflare proxying is on | owner if needed |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | Brevo SMTP. On the free plan `EMAIL_PORT` must be `2525` (offered by Brevo; not tested yet). Until `EMAIL_HOST` is set, the join and password-reset pages say "Registration opens soon" and no email is written to the log | owner |
| `ANALYTICS_SCRIPT_URL`, `ANALYTICS_DOMAIN` | optional, Plausible | owner |

## Procedure (first time)
1. Owner: Render account.
2. https://dashboard.render.com/blueprints → New Blueprint Instance → this repository, branch `main` → Deploy.
3. When the service is Live: herworld → Environment → copy `ADMIN_PASSWORD`, log in at `/admin/` as `admin`, change the password.
4. Email: create the SMTP account, then fill the email variables. Registration opens at the next restart.
5. Domain: buy it, add it under Settings → Custom domains; HTTPS is automatic.
6. Google Search Console: add the domain, submit `/sitemap.xml`.

Later deployments: every push to the deployed branch rebuilds the site and runs `prepare_site`. After each
update of 30 Dec 2026 on an existing database, run `python manage.py seed_content` once in the Shell (paid plan) to add the new
courses, organisations and logos. A new database gets everything at its first start.

## Production security settings (automatic when `DJANGO_DEBUG=false`)
HTTPS redirect (trusting `X-Forwarded-Proto`), HSTS 30 days, secure cookies, nosniff, referrer
policy. `manage.py check --deploy` passes except the optional HSTS-preload warning.

## Backups and recovery
Not set up yet. Decide and document: Render's database backup retention for the chosen plan, a
periodic `pg_dump` kept outside Render, and a copy of the media disk.

## Post-deployment checks
- Home page in `/hy/`, `/ru/`, `/en/`; sign-up (the code email arrives, also check the spam folder); the questionnaire; login; lesson; quiz; logout.
- Without an account: an introductory lesson opens, an Advanced topic shows the lock.
- Six wrong passwords lock only that account (another account still logs in from the same network).
- Password-reset email arrives.
- Admin login; dashboard; CSV export downloads.
- Certificate PDF downloads (WeasyPrint works in the container).
- `/robots.txt`, `/sitemap.xml` reachable.

## Still requires the owner
Render account and plan, domain name, Brevo (or other SMTP) account, backup decision.
