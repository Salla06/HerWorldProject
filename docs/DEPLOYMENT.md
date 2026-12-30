# Deployment

**Status: not deployed yet.** The configuration below exists in the repository; every external
account (Render, domain, email) still has to be created by the project owner.

## Architecture
Render (Frankfurt region): one Docker web service (`Dockerfile`), a managed PostgreSQL database and a
1 GB persistent disk mounted at `/var/data` for uploads. `render.yaml` describes all three
(Blueprint). Static files are served by WhiteNoise; media by Django from the disk.

The container: installs Pango (for WeasyPrint), installs requirements, runs `collectstatic`, then at
start runs `migrate` and gunicorn (2 workers).

## Environment variables
| Variable | Value | Set by |
|---|---|---|
| `DJANGO_DEBUG` | `false` | render.yaml |
| `DJANGO_SECRET_KEY` | random | render.yaml (generated) |
| `DATABASE_URL` | from the Render database | render.yaml |
| `MEDIA_ROOT` | `/var/data/media` | render.yaml |
| `RENDER_EXTERNAL_HOSTNAME` | the free `….onrender.com` address, always accepted | Render, automatically |
| `DJANGO_ALLOWED_HOSTS` | `your-domain` | owner, only with a bought address |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://your-domain` | owner, only with a bought address |
| `SITE_URL` | `https://your-domain` | owner, only with a bought address |
| `TRUSTED_PROXY_COUNT` | `1` (default); `2` if Cloudflare proxying is on | owner if needed |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | Brevo SMTP. Until `EMAIL_HOST` is set, the join and password-reset pages say "Registration opens soon" and no email is written to the log | owner |
| `ANALYTICS_SCRIPT_URL`, `ANALYTICS_DOMAIN` | optional, Plausible | owner |

## Procedure (first time)
1. Owner: Render account; check prices (plans `0.5c-512mb` for the site, needed for the disk, and `0.1c-256mb` for the database).
2. Render → New → Blueprint → this repository → confirm.
3. Render Shell: `python manage.py seed_content` and `python manage.py createsuperuser`. Log in at `/admin/`.
4. Email: create the SMTP account, then fill the email variables. Registration opens at the next restart.
5. Domain: buy it, add it under Settings → Custom domains; HTTPS is automatic.
6. Google Search Console: add the domain, submit `/sitemap.xml`.

Later deployments: every push to the deployed branch rebuilds the site and runs the migrations. After each
update of 30 Dec 2026 on an existing database, run `python manage.py seed_content` once in the Shell (it adds the new
courses, organisations and logos).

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
