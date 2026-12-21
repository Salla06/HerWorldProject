# Security and privacy

Status as of 18 Dec 2026. Only protections that exist in the code are described as in place.

## Authentication
- Sign-up with an email address and a password (minimum 8 characters, not common,
  not only digits). Consent to the privacy notice and an 18+ confirmation are required; the consent
  time is stored.
- **Email confirmation (since 18 Dec 2026):** after sign-up HERworld emails a 6-digit code. The
  account cannot log in until the code is entered. Codes are random (`secrets`), stored only as a
  keyed hash (HMAC with `SECRET_KEY`), work for 24 hours, are blocked after 5 wrong tries, and a new
  one can be requested once a minute. The code page is only reachable after giving the right email
  and password (sign-up or login), so nobody can confirm an address for an account they do not
  control. Completing a password reset also confirms the email (it proves the same thing), which
  lets the real owner take back an address someone else signed up with. Team-created accounts,
  superusers and accounts created before this change are treated as confirmed.
- Login through `accounts.backends.EmailOrPhoneBackend` (email, or the internal username of a team
  account). Unknown accounts take the same time to answer as wrong passwords.
- **Lockout (django-axes):** 6 wrong passwords lock *that account from that address* for 1 hour.
  The visitor's address is read from the proxy's `X-Forwarded-For` entry (`TRUSTED_PROXY_COUNT`,
  1 on Render), so forged headers are ignored and people sharing a network are not affected.
  Emails typed in capitals count as the same account.
- Password reset by email. If email fails, a facilitator can set a temporary password in the admin.
- Sessions last 30 days.

## Roles and access
| Who | How they get it | Can |
|---|---|---|
| Visitor | none | home, About (with team), topic overview, topic pages, quizzes and scenes in practice mode, privacy, Contact us, check a certificate. Lessons and the Help page (guides, help near you, jobs) redirect to sign-up (owner decisions, 18 and 21 Dec 2026) |
| Account with unconfirmed email | sign-up | nothing beyond the public pages: cannot log in until the code is entered |
| Applicant (pending or waitlisted) | sign-up + email code | learning path and lessons for practice; nothing is saved; no questionnaires, Minecraft booking, mentor request or certificate |
| Learner (accepted into the pilot) | team accepts in Pilot applications | learning path, saved progress, surveys, Minecraft booking, own data; certificate and mentor request once the 3 activities are done |
| Mentor | role set in admin | appears in mentor matching (no admin access by itself) |
| Facilitator (staff + "Facilitators" group) | superuser | dashboard; view/add/change participants, invite codes, mentoring, referrals, Minecraft sessions, feedback; view progress, survey responses, certificates |
| Content editor (staff + "Content editors" group) | superuser | dashboard; add/change/delete tracks, activities, questions, guides, resources, vacancies, team members, surveys |
| Superuser | `createsuperuser` | everything |

Guard rails in `accounts/admin.py`: only superusers can change staff status, superuser status,
groups, permissions, or give the facilitator/admin role; non-superusers cannot edit, delete or reset
the password of team accounts. Covered by tests in `accounts/tests.py`.

Note: `/team/dashboard/` and the CSV export are open to every staff member, including content
editors, and the dashboard lists the names and emails of accounts whose email is not confirmed yet.

## Other protections in place
CSRF on every form · escaped output (lesson text uses a safe mini-markup) · safe redirects after
login · secret key required when `DEBUG` is off · in production: HTTPS redirect, HSTS (30 days),
secure session and CSRF cookies, nosniff, strict referrer policy · fonts and scripts self-hosted
(no third-party requests) · no advertising trackers.

## Personal data collected
| Data | Why | Who sees it | Kept |
|---|---|---|---|
| Preferred name, email, password hash | account and login | team (admin) | while the account exists |
| Phone (old accounts only) | no longer collected since 18 Dec 2026; column kept so no data is lost | team | same |
| Email confirmation code (hash only), time sent, wrong tries | confirm the email | nobody in the interface | deleted when the email is confirmed |
| Language, goals (one or more), cohort | personalise the path, pilot reporting | team | same |
| Consent and email confirmation dates | proof of consent, account status | team | same |
| Progress and quiz scores | save progress, certificate | learner, team | same |
| Survey answers (optional) | measure the pilot | facilitators and superusers, linked to the account (Admin → Survey answers); content editors cannot see them; answer exports are anonymous | same |
| Mentor request (site form since 21 Dec 2026): chosen specialist, optional message (max 1,000 characters; the form asks her not to write document numbers, address or legal status), date, status; the team replies by email to her account address | arrange mentoring, count requests for the pilot | team in the admin (facilitators and superusers), assigned mentor | while the account is open; deleted with the account. A shorter period for closed requests is not decided yet |
| Referrals and outcomes (entered by the team) | pilot reporting | team | same |
| Full name on the certificate | printed on the PDF | learner; team; **first name only** on the public check page | same |
| Feedback form (name optional) | improve the site | team | not limited yet |

Never collected: legal status, ID or passport numbers, nationality, home address.

Learners can download everything as JSON (`/account/my-data/`) and delete their account, which
deletes all linked data. `purge_inactive` deletes learner accounts unused for 2 years (must be run
monthly; not automated yet). The anonymous CSV export uses `public_id` and contains no name,
email or phone.

## Known limitations
- No Content-Security-Policy header.
- Uploaded media is served by Django itself in production (acceptable for the pilot).
- No error alerting; logs go to the console only.
- No "shared device" short-session option at login.
- With ~30 participants, cohort + goals + language + join date in the export may identify someone:
  share the export only inside the team.
- `purge_inactive` is manual.

## Open privacy questions (owner)
- Review of the privacy notice by the partner organisation; confirm compliance with the Republic of
  Armenia Law on Protection of Personal Data (2015) and, if relevant, GDPR.
- Retention period for feedback messages and for survey answers after the pilot.
- Whether facilitators should see individual survey answers, or only totals.
