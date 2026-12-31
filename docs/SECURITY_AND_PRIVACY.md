# Security and privacy

Status as of 30 Dec 2026. Only protections that exist in the code are described as in place.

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
| Visitor | none | home, About (with team), topic overview, topics of a level open to visitors (lessons, quizzes and scenes in practice mode), privacy, Contact us, check a certificate. The Help page and Minecraft sessions redirect to sign-up; other topics show why they are locked (owner decisions, 21 and 30 Dec 2026) |
| Account with unconfirmed email | sign-up | nothing beyond the public pages: cannot log in until the code is entered |
| Account without the questionnaire | sign-up + email code | only the questionnaire, log out, privacy, contact, download or delete her data; not yet shown to the team as an application |
| Applicant (pending or waitlisted) | sign-up + email code + questionnaire | learning path and lessons for practice; nothing is saved; no other questionnaires, Minecraft booking, mentor request or certificate |
| Learner (accepted into the pilot) | team accepts in Pilot applications | learning path, saved progress, surveys, Minecraft booking, own data; certificate after one course in each of the four areas, mentor request after half of one course in each area |
| Mentor | role set in admin | appears in mentor matching (no admin access by itself) |
| Facilitator (staff + "Facilitators" group) | superuser | dashboard; view/add/change participants, invite codes, mentoring, referrals, Minecraft sessions, feedback; view progress, survey responses, certificates |
| Content editor (staff + "Content editors" group) | superuser | dashboard; add/change/delete tracks, activities, questions, import courses, guides, resources, vacancies, team members, surveys |
| Superuser | `createsuperuser`, or `prepare_site` at the first start online | everything |

Locked topics are decided in `learning/access.py` on the server for every address and form of a topic
(lesson, quiz, scene, mark as done, session booking), never only hidden on the page. The questionnaire is
enforced by a middleware, so a new page is covered without extra code.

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

**Drafts and course files:** an unpublished topic or activity answers 404 to everyone except team accounts
(`learning/access.py`, `visible_tracks` and `visible_activities`), and previews save nothing. Importing courses needs the
rights to add and delete tracks; the file is limited to 5 MB, checked in full before saving, never stored, and cannot
publish a course, lock a topic or change what a certificate needs.

**Contact form:** the automatic reply goes to whatever address was typed, so it never repeats the name or the message,
and it stops after 3 replies to one address or 100 in all within 24 hours. The message is stored all the same. The team's
inbox gets a notice with a link to the admin only: no message, name or address (at most 50 in 24 hours). Answers the team
writes from Gmail stay in Gmail: the site cannot delete them. Errors
are logged without the address.

## Personal data collected
| Data | Why | Who sees it | Kept |
|---|---|---|---|
| Preferred name, email, password hash | account and login | team (admin) | while the account exists |
| Phone (old accounts only) | no longer collected since 18 Dec 2026; column kept so no data is lost | team | same |
| Email confirmation code (hash only), time sent, wrong tries | confirm the email | nobody in the interface | deleted when the email is confirmed |
| Language, goals (one or more), cohort | personalise the path, pilot reporting | team | same |
| Consent and email confirmation dates | proof of consent, account status | team | same |
| Progress and quiz scores | save progress, certificate | learner, team | same |
| Registration questionnaire (compulsory since 30 Dec 2026): confidence, paid work, device mainly used, access to a computer | know who the site serves, prepare the Minecraft sessions, measure the pilot | as survey answers | not decided yet |
| Other survey answers (optional) | measure the pilot | facilitators and superusers, linked to the account (Admin → Survey answers); content editors cannot see them; answer exports are anonymous | same |
| Mentor request (site form since 21 Dec 2026): chosen specialist, optional message (max 1,000 characters; the form asks her not to write document numbers, address or legal status), date, status; the team replies by email to her account address | arrange mentoring, count requests for the pilot | team in the admin (facilitators and superusers), assigned mentor | while the account is open; deleted with the account. A shorter period for closed requests is not decided yet |
| Referrals and outcomes (entered by the team) | pilot reporting | team | same |
| Full name on the certificate (Latin and, optionally, Armenian letters) | printed on the PDF | learner; team; **first name only** on the public check page | same |
| Contact form: message, optional name, rating and (since 30 Dec 2026) email address | answer her, improve the site | facilitators and superusers | 12 months, then deleted automatically (at each new message and each start of the site); not linked to an account, so not deleted with it |

Never collected: legal status, ID or passport numbers, nationality, home address.

Learners can download everything as JSON (`/account/my-data/`) and delete their account, which
deletes all linked data. `purge_inactive` deletes learner accounts unused for 2 years (must be run
monthly; not automated yet). The anonymous CSV export uses `public_id` and contains no name,
email or phone.

## Known limitations
- No Content-Security-Policy header.
- Uploaded files (lesson audio included) can be opened by anyone who has their exact address, even for a locked topic.
- Uploaded media is served by Django itself in production (acceptable for the pilot).
- No error alerting; logs go to the console only.
- No "shared device" short-session option at login.
- With ~30 participants, cohort + goals + language + join date in the export may identify someone:
  share the export only inside the team.
- `purge_inactive` is manual.

## Open privacy questions (owner)
- Review of the privacy notice by the partner organisation; confirm compliance with the Republic of
  Armenia Law on Protection of Personal Data (2015) and, if relevant, GDPR.
- Retention period for survey answers after the pilot.
- Legal review of making the questionnaire a condition of joining (30 Dec 2026).
- Whether facilitators should see individual survey answers, or only totals.
