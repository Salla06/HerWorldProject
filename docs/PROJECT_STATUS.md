# Project status

Updated 18 Dec 2026 (survey answers, after the redesign). Keep this file current after every significant task.

## Current state
Week-1 foundation built; runs locally; **not deployed**. The full learner journey works. 31
automated tests pass. Critical security issues found in the initial assessment are fixed (PR #1,
merged).

## Completed
- Foundation: seven apps, three languages, accounts (email sign-up confirmed by a code since 18 Dec; invite codes set the cohort), learning path,
  quizzes and scenarios, Minecraft session pages, guides (drafts), mentoring and referrals, surveys,
  certificates with QR check, team dashboard and anonymous export, admin with permission groups.
- 18 Dec 2026 (PR #1): facilitators can no longer escalate their access; login lockout per account
  and real address behind Render's proxy; lockout/error pages shown under HTMX; export averages fixed;
  admin and dashboard English-only; certificate check shows first name only; privacy notice updated;
  documentation set created (`docs/`).
- 18 Dec 2026 (PR #2): facilitators read every survey answer (including free text) under
  Admin → Survey answers, and export selected responses as an anonymous CSV (one column per question code).
- 18 Dec 2026 (PR #3): visual redesign on the official logo (see `docs/DESIGN.md`); mobile hero margin fixed.
- 18 Dec 2026: header fix — in Armenian the one-row desktop menu ran off the screen on laptops (1280–1536px);
  desktop header now has two rows. Stylesheet link carries a version (`?v=`) so browsers load the new CSS.

- 18 Dec 2026: sign-up is email-only and confirmed by a 6-digit emailed code; approval by the team
  removed. 45 automated tests pass.

## In progress
- Review and merge of PR #2 (survey answers).

## Remaining work (by priority)
**HIGH**
- Content: native review of Armenian and Russian (interface and content); write and fact-check
  paperwork guides; team profiles; vacancies; real Minecraft session dates.

**MEDIUM**
- CI (GitHub Actions) running checks and tests on each push.
- Tests for mentoring, Minecraft booking, surveys, password reset.
- Error alerting and a backup procedure.
- "Shared device" short session at login.
- Accessibility review (WCAG 2.2 AA) and tests on a low-cost Android phone with real users.
- Restrict the dashboard to facilitators and admins.

- Delete accounts that never confirmed their email after a few days (privacy and email squatting).

**LOW**
- Content-Security-Policy; HSTS preload; Umami attribute; race conditions on last place / last
  invite use; `mark_done` should check the lesson is published; translate admin labels if wanted;
  object storage for media if the site grows.

## Known bugs
- None known.

## Technical debt
- Dashboard and export run one query per learner (fine for the pilot).
- Media served by Django in production.
- Test coverage concentrated on the main journey.

## Blockers
- Deployment needs the owner's Render account, domain and SMTP account. Without SMTP nobody can
  confirm her email, so nobody can join: the SMTP account is required before launch.

## Decisions awaiting the owner
- Whether facilitators should see individual survey answers or only totals.
- Retention period for feedback and post-pilot survey data.
- Optional: translate the admin into Armenian/Russian instead of English-only.

## External actions for the owner
- Merge PR #2 after review; native speakers to check the ~20 interface strings added for the
  redesign in `scripts/ui_translations.py`.
- Native speakers to review `scripts/ui_translations.py` and the HY/RU content tabs.
- Partner organisation to review the privacy notice.
- When ready to deploy: Render account, domain, Brevo account (see DEPLOYMENT.md).

## Next recommended steps
1. Merge PR #2.
2. Owner feedback on the redesign (merged in PR #3).
3. CI and broader tests.
4. Deployment preparation.
