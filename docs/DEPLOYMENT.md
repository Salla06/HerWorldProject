# Deployment

**Status: not deployed yet.** The configuration below exists in the repository; every external
account (Render, domain, email) still has to be created by the project owner.

## Architecture
Render (Frankfurt region): one Docker web service (`Dockerfile`) and a managed PostgreSQL database, described in
`render.yaml` (Blueprint). Static files are served by WhiteNoise; uploaded files by Django.

The container installs Pango (for WeasyPrint) and the requirements and runs `collectstatic`. Each start runs
`prepare_site` (database update; on an empty database the starter content and the first team account; logos put
back), then gunicorn (2 workers).

**Paid plan** (owner's decision, 30 Dec 2026). Prices read that day on https://render.com/pricing, before any tax:

| What | Plan | Per month |
|---|---|---|
| Site, always awake | `0.5c-512mb` | $7 |
| Database | `0.1c-256mb` | $6 |
| Database storage, 1 GB | | $0.30 |
| Disk for photos and audio, 1 GB, at `/var/data` | | $0.25 |

## If the free plan was deployed first
The first merged version of `render.yaml` used the free plan. To move that deployment to the paid plan:
1. Owner: add a card in Render → Billing, then merge the change. Render applies it to the same site and database.
   **Do not delete or recreate the database**: its accounts and content stay in it.
2. Check in Render that the site and the database both show the paid plan. If one still says Free, change it on its own
   page: a Render user reported that a database change from the file was not applied. A free database expires
   30 days after creation and is deleted 14 days later.
3. Upload photos and audio again, if any were added: the free plan has no disk. The organisations' logos come back alone.

## Environment variables
| Variable | Value | Set by |
|---|---|---|
| `DJANGO_DEBUG` | `false` | render.yaml |
| `DJANGO_SECRET_KEY` | random | render.yaml (generated) |
| `DATABASE_URL` | from the Render database | render.yaml |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | `admin`, random. Read only when no superuser exists | render.yaml (generated) |
| `MEDIA_ROOT` | `/var/data/media` | render.yaml |
| `RENDER_EXTERNAL_HOSTNAME` | the free `….onrender.com` address, always accepted | Render, automatically |
| `DJANGO_ALLOWED_HOSTS` | `your-domain` | owner, only with a bought address |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://your-domain` | owner, only with a bought address |
| `SITE_URL` | `https://your-domain` | owner, only with a bought address |
| `TRUSTED_PROXY_COUNT` | `1` (default); `2` if Cloudflare proxying is on | owner if needed |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | Brevo SMTP. `EMAIL_PORT` is 587 by default. Until `EMAIL_HOST` is set, the join and password-reset pages say "Registration opens soon" and no email is written to the log | owner |
| `ANALYTICS_SCRIPT_URL`, `ANALYTICS_DOMAIN` | optional, Plausible | owner |

## Procedure (first time)
1. Owner: Render account, with a card.
2. https://dashboard.render.com/blueprints → New Blueprint Instance → this repository, branch `main` → Deploy.
3. When the service is Live: herworld → Environment → copy `ADMIN_PASSWORD`, log in at `/admin/` as `admin`, change the password.
4. Email: create the SMTP account, then fill the email variables. Registration opens at the next restart.
5. Domain: buy it, add it under Settings → Custom domains; HTTPS is automatic.
6. Google Search Console: add the domain, submit `/sitemap.xml`.

Later deployments: every push to the deployed branch rebuilds the site and runs `prepare_site`. After each
update of 30 Dec 2026 on an existing database, run `python manage.py seed_content` once in the Shell to add the new
courses, organisations and logos. A new database gets everything at its first start.

## Production security settings (automatic when `DJANGO_DEBUG=false`)
HTTPS redirect (trusting `X-Forwarded-Proto`), HSTS 30 days, secure cookies, nosniff, referrer
policy. `manage.py check --deploy` passes except the optional HSTS-preload warning.

## Backups and recovery
The paid database can be restored to any moment of the last 3 days (Hobby workspace; Render → database → Recovery,
https://render.com/docs/postgresql-backups). Not set up: a periodic `pg_dump` kept outside Render, and a copy of the
media disk.

## Post-deployment checks
- Home page in `/hy/`, `/ru/`, `/en/`; sign-up (the code email arrives, also check the spam folder); the questionnaire; login; lesson; quiz; logout.
- Without an account: an introductory lesson opens, an Advanced topic shows the lock.
- Six wrong passwords lock only that account (another account still logs in from the same network).
- Password-reset email arrives, with its header picture and a working button.
- Admin login; dashboard; CSV export downloads.
- Certificate PDF downloads (WeasyPrint works in the container).
- `/robots.txt`, `/sitemap.xml` reachable.

**"Unsubscribe" in Gmail.** Brevo adds this link to every email, and only its Enterprise customers can ask to replace
it. A woman who uses it can stop receiving codes and password resets. If a code never arrives: admin, *Participants*,
tick her, *Mark email as confirmed*. If she asks to get the emails again: Brevo, her contact page, *Preferences*,
*Transactional emails*, *Subscribed* (Brevo forbids doing this without her request).

## Still requires the owner
Render account and plan, domain name, Brevo (or other SMTP) account, backup decision.
