# Project status

Updated 18 Dec 2026 (redesign). Keep this file current after every significant task.

## Current state
Week-1 foundation built; runs locally; **not deployed**. The full learner journey works. 28
automated tests pass. Critical security issues found in the initial assessment are fixed (PR #1,
merged).

## Completed
- Foundation: seven apps, three languages, accounts with approval and invite codes, learning path,
  quizzes and scenarios, Minecraft session pages, guides (drafts), mentoring and referrals, surveys,
  certificates with QR check, team dashboard and anonymous export, admin with permission groups.
- 18 Dec 2026 (PR #1): facilitators can no longer escalate their access; login lockout per account
  and real address behind Render's proxy; lockout/error pages shown under HTMX; export averages fixed;
  admin and dashboard English-only; certificate check shows first name only; privacy notice updated;
  documentation set created (`docs/`).

## In progress
- Visual redesign (branch `claude/project-thread-g0i5kt`): own identity built on the official logo
  (see `docs/DESIGN.md`), new home page, My path and lesson pages, all pages restyled, emoji replaced
  by pixel icons, mobile hero padding fixed. Awaiting the owner's review before the PR is merged.

## Remaining work (by priority)
**HIGH**
- Let the team read free-text and yes/no survey answers (admin or export).
- Content: native review of Armenian and Russian (interface and content); write and fact-check
  paperwork guides; team profiles; vacancies; real Minecraft session dates.

**MEDIUM**
- CI (GitHub Actions) running checks and tests on each push.
- Tests for mentoring, Minecraft booking, surveys, password reset.
- Error alerting and a backup procedure.
- "Shared device" short session at login.
- Accessibility review (WCAG 2.2 AA) and tests on a low-cost Android phone with real users.
- Restrict the dashboard to facilitators and admins.

**LOW**
- Content-Security-Policy; HSTS preload; Umami attribute; race conditions on last place / last
  invite use; `mark_done` should check the lesson is published; translate admin labels if wanted;
  object storage for media if the site grows.

## Known bugs
- Survey free-text and yes/no answers are not visible to the team.

## Technical debt
- Dashboard and export run one query per learner (fine for the pilot).
- Media served by Django in production.
- Test coverage concentrated on the main journey.

## Blockers
- Deployment needs the owner's Render account, domain and SMTP account.

## Decisions awaiting the owner
- Whether facilitators should see individual survey answers or only totals.
- Retention period for feedback and post-pilot survey data.
- Optional: translate the admin into Armenian/Russian instead of English-only.

## External actions for the owner
- Review the redesign screenshots/PR; native speakers to check the ~20 new interface strings added
  for the redesign in `scripts/ui_translations.py`.
- Native speakers to review `scripts/ui_translations.py` and the HY/RU content tabs.
- Partner organisation to review the privacy notice.
- When ready to deploy: Render account, domain, Brevo account (see DEPLOYMENT.md).

## Next recommended steps
1. Merge PR #1.
2. Survey answers visible to the team; merge the redesign once approved.
3. CI and broader tests.
4. Deployment preparation.
