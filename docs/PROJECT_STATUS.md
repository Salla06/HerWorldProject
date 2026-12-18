# Project status

Updated 18 Dec 2026 (survey answers). Keep this file current after every significant task.

## Current state
Week-1 foundation built; runs locally; **not deployed**. The full learner journey works. 24
automated tests pass. Critical security issues found in the initial assessment are fixed in
PR #1 (awaiting merge).

## Completed
- Foundation: seven apps, three languages, accounts with approval and invite codes, learning path,
  quizzes and scenarios, Minecraft session pages, guides (drafts), mentoring and referrals, surveys,
  certificates with QR check, team dashboard and anonymous export, admin with permission groups.
- 18 Dec 2026 (PR #1): facilitators can no longer escalate their access; login lockout per account
  and real address behind Render's proxy; lockout/error pages shown under HTMX; export averages fixed;
  admin and dashboard English-only; certificate check shows first name only; privacy notice updated;
  documentation set created (`docs/`).
- 18 Dec 2026 (PR #2): facilitators read every survey answer (including free text) under
  Admin → Survey answers, and export selected responses as an anonymous CSV (one column per question code).

## In progress
- Review and merge of PR #2 (survey answers). The visual redesign is handled separately.

## Remaining work (by priority)
**HIGH**
- Content: native review of Armenian and Russian (interface and content); write and fact-check
  paperwork guides; team profiles; vacancies; real Minecraft session dates.
- Visual identity: align the site with the official logo and the designer's visuals
  (`knowledge/Design inspi and Logo/` in the project files).
- Fix the home page hero: no side margin on phones.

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
- Home hero touches the screen edge on phones (CSS: `.hero-grid` padding overrides `.wrap`).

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
- Merge PR #2 after review.
- Native speakers to review `scripts/ui_translations.py` and the HY/RU content tabs.
- Partner organisation to review the privacy notice.
- When ready to deploy: Render account, domain, Brevo account (see DEPLOYMENT.md).

## Next recommended steps
1. Merge PR #2.
2. Hero fix and visual alignment with the official identity (redesign).
3. CI and broader tests.
4. Deployment preparation.
