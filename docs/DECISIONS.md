# Technical decision log

Newest first. Each entry: date, decision, context, alternatives, reason, consequences, approval.

---

## 2026-12-18 · Email-only sign-up confirmed by a 6-digit code; no approval by the team

- **Context:** the owner does not want every participant to wait for an admin to approve her account,
  and wants sign-up by email only (no phone), with HERworld emailing a code to confirm the account.
- **Decision:** sign-up asks for an email (phone removed from sign-up and login). A 6-digit code is
  emailed; the account cannot log in until it is entered. Confirming the email replaces approval
  everywhere (mentor requests, certificates, dashboard counts). Invite codes only set the cohort.
- **Alternatives:** a confirmation link instead of / in addition to the code (owner chose code only;
  a code also works when the email is opened on another device); letting people learn before
  confirming (owner chose to lock the members area until the code is entered).
- **Reason:** removes manual work for the team; one simple rule for participants; keeps fake
  sign-ups out.
- **Consequences:** `is_approved`/`approved_at` removed (migration `accounts.0002`, which marks all
  existing accounts as confirmed first). The `phone` column is kept so no data is lost; it can be
  dropped once confirmed empty. Real emails need an SMTP account (Brevo recommended) before launch.
  No new dependency.
- **Approval:** requested and given by the owner (Mame), 18 Dec 2026.

---

## 2026-12-18 · Visual identity: the website's own look, built on the official logo

- **Context:** the first site looked generic and did not use the official logo. A first proposal copied
  the Instagram slides (pink and wine blocks, Futura-like type). The owner approved the direction with
  changes: less pink, and an identity of its own that shares some colours with Instagram without
  looking made by the same person; better home layout; a learner page inspired by the prototype's
  lesson screen.
- **Alternatives:** keep the Instagram style · fully new palette unrelated to the logo · shared
  wine/rose plus a neutral base and a new accent.
- **Decision:** paper background and white surfaces, wine (#750A38) for actions, rose only for small
  accents, apricot as the site's own accent, ink for text and dark bands; Lora + Manrope (Noto Serif /
  Sans Armenian for Armenian); original pixel-art icons and learner character instead of emoji.
  Details in `docs/DESIGN.md`.
- **Consequences:** three new self-hosted font families (~70 KB per language, loaded per script). No new
  dependencies. ~20 new interface strings need native review.
- **Approval:** direction approved with changes by the owner (Mame), 18 Dec 2026; final look pending
  the owner's review of the PR.

## 2026-12-18 · The public certificate check page shows the first name only

- **Context:** anyone with a certificate code can open `/certificate/check/<code>/`. It showed the
  holder's full name. Participants are refugee and migrant women; publishing full names online should
  be deliberate.
- **Alternatives:** full name · first name and initial · no name at all ("valid" only).
- **Decision:** first name only (`Certificate.public_name`). The downloadable PDF keeps the full name.
  The privacy notice now says the full name is collected for the certificate and what the public page shows.
- **Approval:** requested and given by the project owner (Mame), 18 Dec 2026.

## 2026-12-18 · Login lockout per account and address, real visitor address behind the proxy

- **Context:** django-axes locked by IP address only, using `REMOTE_ADDR`. Behind Render's proxy every
  visitor shares the proxy's address, so six wrong passwords from anyone would lock everyone out for an
  hour; at a partner centre one person could lock out the whole group.
- **Alternatives:** lock by account only (lets one person lock someone else out from anywhere);
  lock by IP only (above); account + IP combination.
- **Decision:** `AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]`, with
  `accounts.security.client_ip` reading the address appended by the trusted proxy
  (`TRUSTED_PROXY_COUNT`, 1 on Render) and `accounts.security.login_identifier` normalising phone
  numbers and emails so all spellings count against one account.
- **Consequences:** a guesser rotating addresses gets 6 tries per address; strong passwords and the
  password validators remain the main protection. If Cloudflare proxying is enabled,
  `TRUSTED_PROXY_COUNT` must become 2.
- **Approval:** security fix within the approved scope (18 Dec 2026).

## 2026-12-18 · Only superusers change access rights

- **Context:** the Facilitators group has "change user" permission. Django's stock user admin then
  lets the holder edit `is_superuser`, groups and permissions, including on their own account, and
  reset any account's password. Reproduced: a facilitator could make themselves superuser.
- **Decision:** in `accounts/admin.py`, non-superusers see access fields read-only, may only give
  the roles learner or mentor, and cannot edit, delete or reset the password of superusers, staff
  or facilitator/admin accounts (other than viewing them, and editing their own basic details).
- **Approval:** security fix within the approved scope (18 Dec 2026).

## 2026-12-18 · The team area (admin and dashboard) is always in English

- **Context:** the admin followed the language chosen on the public site. Django and Unfold are fully
  translated into Armenian and Russian, HERworld's own admin labels only partly, so pages mixed two
  languages. Reported by the project owner.
- **Alternatives:** translate the ~236 team-area strings into Armenian and Russian (needs native
  review, and must be kept up to date with every new field); English only.
- **Decision:** English only for `/admin/` and `/team/` (`core/middleware.py`); Unfold's language
  menu is hidden. Content is still edited in HY / RU / EN tabs.
- **Consequences:** reversible: delete the middleware and re-enable `UNFOLD["SHOW_LANGUAGES"]` once
  the team area is fully translated.
- **Approval:** fix of a reported problem; the translation alternative remains open to the owner.

## 2026-12-18 · Error pages are shown when pages load through HTMX

- **Context:** `hx-boost` loads links and forms with HTMX, which ignores 4xx/5xx answers by default.
  The lockout page (429) never appeared; the person kept seeing "wrong password".
- **Decision:** an `htmx-config` meta tag in `templates/base.html` swaps every response except 204.
  All views return full pages, so this is safe.

## 2026-12-18 · Pilot export averages use 1–5 scale questions only

- **Context:** the CSV export averaged yes/no answers (0/1) together with 1–5 confidence scales,
  so baseline and endline means were wrong (all 4s + one "no" gave 3.33). The dashboard was correct.
- **Decision:** `export_csv` filters on scale questions, like the dashboard.

## 2026-12-15 · Initial stack

Django, server-rendered templates with HTMX, Armenian default with Russian and English
(django-modeltranslation for content), Django admin with Unfold, PostgreSQL in production,
Render hosting, django-axes, WeasyPrint certificates. Recorded in the project's technical plan.
