# Security and privacy

Status as of 18 Dec 2026. Only protections that exist in the code are described as in place.

## Authentication
- Sign-up with an email **or** a phone number and a password (minimum 8 characters, not common,
  not only digits). Consent to the privacy notice and an 18+ confirmation are required; the consent
  time is stored.
- Login through `accounts.backends.EmailOrPhoneBackend`. Unknown accounts take the same time to
  answer as wrong passwords.
- **Lockout (django-axes):** 6 wrong passwords lock *that account from that address* for 1 hour.
  The visitor's address is read from the proxy's `X-Forwarded-For` entry (`TRUSTED_PROXY_COUNT`,
  1 on Render), so forged headers are ignored and people sharing a network are not affected.
  Phone numbers typed differently count as one account.
- Password reset by email. Phone-only accounts: a facilitator sets a temporary password in the admin.
- Sessions last 30 days.

## Roles and access
| Who | How they get it | Can |
|---|---|---|
| Visitor | none | home, About, team, topic overview (titles only), privacy, feedback, check a certificate. Lessons, quizzes, guides, help near you and jobs redirect to sign-up (owner decision, 18 Dec 2026) |
| Learner (not yet approved) | sign-up without invite code | learning path, progress, surveys, Minecraft booking, own data |
| Learner (approved) | invite code, or team approval | + request a mentor, get a certificate |
| Mentor | role set in admin | appears in mentor matching (no admin access by itself) |
| Facilitator (staff + "Facilitators" group) | superuser | dashboard; view/add/change participants, invite codes, mentoring, referrals, Minecraft sessions, feedback; view progress, survey responses, certificates |
| Content editor (staff + "Content editors" group) | superuser | dashboard; add/change/delete tracks, activities, questions, guides, resources, vacancies, team members, surveys |
| Superuser | `createsuperuser` | everything |

Guard rails in `accounts/admin.py`: only superusers can change staff status, superuser status,
groups, permissions, or give the facilitator/admin role; non-superusers cannot edit, delete or reset
the password of team accounts. Covered by tests in `accounts/tests.py`.

Note: `/team/dashboard/` and the CSV export are open to every staff member, including content
editors, and the dashboard lists the names of participants waiting for approval.

## Other protections in place
CSRF on every form · escaped output (lesson text uses a safe mini-markup) · safe redirects after
login · secret key required when `DEBUG` is off · in production: HTTPS redirect, HSTS (30 days),
secure session and CSRF cookies, nosniff, strict referrer policy · fonts and scripts self-hosted
(no third-party requests) · no advertising trackers.

## Personal data collected
| Data | Why | Who sees it | Kept |
|---|---|---|---|
| Preferred name, email or phone, password hash | account and login | team (admin) | while the account exists |
| Language, main goal, cohort | personalise the path, pilot reporting | team | same |
| Consent and approval dates | proof of consent, programme management | team | same |
| Progress and quiz scores | save progress, certificate | learner, team | same |
| Survey answers (optional) | measure the pilot | facilitators and superusers, linked to the account (Admin → Survey answers); content editors cannot see them; answer exports are anonymous | same |
| Mentor request message and contact preference | arrange mentoring | team, assigned mentor | same |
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
- With ~30 participants, cohort + goal + language + join date in the export may identify someone:
  share the export only inside the team.
- `purge_inactive` is manual.

## Open privacy questions (owner)
- Review of the privacy notice by the partner organisation; confirm compliance with the Republic of
  Armenia Law on Protection of Personal Data (2015) and, if relevant, GDPR.
- Retention period for feedback messages and for survey answers after the pilot.
- Whether facilitators should see individual survey answers, or only totals.
