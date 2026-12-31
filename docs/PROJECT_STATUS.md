# Project status

Updated 31 Dec 2026 (first courses of the new curriculum; the learner's Home as a street of five houses). Keep this file current after every significant task.

## Current state
Week-1 foundation built; **online since 30 Dec 2026** at https://herworld-3r8y.onrender.com (own web address to connect). The full learner journey works. 244
automated tests pass. Critical security issues found in the initial assessment are fixed (PR #1,
merged).

## Completed
- 31 Dec 2026: the walk through the town at the top of the welcome page, and four picture boxes on the Learn page. The
  Armenian and Russian of the new sentences are drafts to be read by the team.
- 31 Dec 2026: the consultation request opens after half of one course in each of the four areas. To agree with the owner,
  later: drop the unused column `Activity.counts_for_certificate`.
- 31 Dec 2026: fixed a page shown without its new styles in a tab opened before an update. Such a tab now loads its next
  page whole (`core/assets.py`, `AssetVersionMiddleware`).
- 31 Dec 2026: one certificate for the four areas (one finished course in each). The Academy certificate is no longer given;
  earlier ones stay valid.
- 31 Dec 2026: four learning areas, import of private course files and team preview of drafts. The six beginner courses
  are a file outside the repository. To do by the team: import it, check the Armenian and Russian, have the
  documents and business courses read by a specialist, publish, then unpublish Digital confidence. The other 17
  courses come after the pilot.
- 31 Dec 2026: "The people behind HERworld" redesigned on About, approved by the owner. The profiles go in the admin.
- 30 Dec 2026: Log in and Join under a cherry tree (same questions and rules as before); survey figures removed from the
  welcome page (kept on About).
- 31 Dec 2026: cherry tree kept on Log in and Join only (owner's correction). The learner's Home, welcome page,
  questionnaire, quiz results, certificate page and account are back to their design of 30 Dec. Help asks "What do you
  need?" first; lessons show Armenian sentences large and numbered steps along a line.
- 31 Dec 2026: the owner chose "The walk". The learner's Home is a street of five houses with four picture boxes, and each
  area has its own page; built after an approved demo, awaits review. The welcome page walk came after the owner had
  settled these pages. The blog waits (owner, 31 Dec).
- Foundation: seven apps, three languages, accounts (email sign-up confirmed by a code since 18 Dec; invite codes set the cohort), learning path,
  quizzes and scenarios, Minecraft session pages, guides (drafts), mentoring and referrals, surveys,
  certificates with QR check, team dashboard and anonymous export, admin with permission groups.
- 25 Dec 2026: white visual identity validated by the owner: pure white page base, baby pink kept
  only as small accents (hover, selected, tags), wine and raspberry bands unchanged; the team's new
  logo (shaded 3D globe) in the header, footer, certificate, sharing image and icons.
- 25 Dec 2026: clearer home page message with two buttons, and topics grouped into learning pathways
  on the home page, the Learn page and a learner's Home (`Track.category`, `learning/pathways.py`). Still to do: a first
  topic for Entrepreneurship and for Personal development (hidden until then), and native review of
  the new Armenian and Russian text.
- 25 Dec 2026: the Minecraft world is described as it is (administrative office, interview preparation,
  career advising) in the three languages; the website scenes with a printer and a shop are no longer
  presented as part of it. A database seeded earlier needs `python manage.py seed_content` once more.
- 18 Dec 2026 (PR #1): facilitators can no longer escalate their access; login lockout per account
  and real address behind Render's proxy; lockout/error pages shown under HTMX; export averages fixed;
  admin and dashboard English-only; certificate check shows first name only; privacy notice updated;
  documentation set created (`docs/`).
- 18 Dec 2026 (PR #2): facilitators read every survey answer (including free text) under
  Admin → Survey answers, and export selected responses as an anonymous CSV (one column per question code).
- 18 Dec 2026 (PR #3): visual redesign on the official logo (see `docs/DESIGN.md`); mobile hero margin fixed.
- 18 Dec 2026: header fix: in Armenian the one-row desktop menu ran off the screen on laptops (1280–1536px);
  desktop header now has two rows. Stylesheet link carries a version (`?v=`) so browsers load the new CSS.
- 18 Dec 2026 (v3 redesign, step 1): new visual identity "Studio" (see `docs/DESIGN.md` and DECISIONS.md):
  colours, fonts, buttons, forms, header and footer across all pages; em dashes removed from templates,
  interface translations and documentation.
- 18 Dec 2026 (still step 1, PR #5): members-only access to lessons, quizzes, guides, help near you
  and jobs (sign up, then back to the page); visitor menu (Learn, Guides & help, About) and learner menu
  (Home, Learn, Quiz, Guides & help, About + account menu); new Quiz page; tabs inside Guides & help;
  small pixel animations in the practice world; sitemap limited to public pages; em dashes removed
  from seeded lesson content; translation script no longer lets "fuzzy" guesses go live (it had put
  two wrong admin labels live: "Survey answers", "questions answered").

- 20 Dec 2026: visitors' menu gets a "Welcome" item back to the home page (learners keep "Home", their
  own page); the current language in the phone menu was invisible (dark on dark) and is fixed.
- 20 Dec 2026: step 1 of the project lead's features: sign-up is now an application to the pilot.
  The team accepts or waitlists it in the admin (Pilot applications) and the site emails the result.
  Only accepted participants have progress saved. Plan: Claude Doc "Leader's learner features:
  implementation plan". 65 automated tests pass.
- 21 Dec 2026: join form improvements asked by the owner: "Confirm your password" field, a show/hide
  "eye" in every password field of the site, "What would you like help with?" now accepts several
  goals (model field `goal` replaced by `goals`, existing answers copied), an explanation of the
  invite code, and the pilot-phase notice with a centred title and italic text. 99 automated tests pass (with step 3 merged).
- 25 Dec 2026: names and brands of the mentorship programme and its organisers removed from every page
  in the three languages (home label, footer line, About text); see DECISIONS.md.
- 18 Dec 2026: sign-up is email-only and confirmed by a 6-digit emailed code; approval by the team
  removed (PR #7). 53 automated tests pass after merging main.

- 18 Dec 2026 (v3 step 2): new home page from the approved example (`templates/core/home.html`,
  "Home page" block in `style.css`); learners who open `/` go to My path; unused hero, tile and
  trust styles removed; Armenian headings no longer hyphenated by the browser.
- 20 Dec 2026: design skills `ui-ux-pro-max` and `design-system` added to `.claude/skills/` for
  Claude Code (not part of the site; `docs/DESIGN.md` takes precedence). 56 automated tests pass.
- 20 Dec 2026: survey figures on the About page were white on the light background and unreadable;
  `.stats` now uses wine numbers and ink labels on light backgrounds (AA, 8:1 or more) and keeps
  white only inside wine bands. 65 automated tests pass.

- 20 Dec 2026: team guide "How to?" for the admin and pilot dashboard, as a PDF with screenshots
  (`team-guides/ADMIN_HOW_TO.pdf`, source `ADMIN_HOW_TO.md`, rebuilt with `team-guides/build_pdf.py`).
  Update it whenever the admin changes.

- 20 Dec 2026: step 2 of the project lead's features: her two quizzes (citizenship test, job
  interview) with explanations, source link and notice; her quiz rules (one question at a time, right
  answer needed to move on, unlimited tries, no skipping); quizzes and scenes open to visitors in
  practice mode; "Completed activities: n of 3" on My path. 80 automated tests pass.
- 20 Dec 2026: step 3 of the project lead's features: her four simulation scenes with her rules
  (reply under the chosen button, only A goes on at the ticket machine, no skipping), practice mode,
  Minecraft session explanation on the start page, picture upload per scene in the admin. Admin guide
  updated. 89 automated tests pass.
- 21 Dec 2026: step 4 of the project lead's features: certificate with her text and the completion
  date, mentor request to an HR specialist, social worker or teacher by Instagram message (record kept
  for the team), public Connect page with three copyable messages; garbled Armenian in the certificate
  PDF fixed. Same day, at the owner's request: certificate restyled ("Engraved" Tinos) and the mentor
  request moved to a form on the site (team replies by email; Instagram message removed from that
  page). 111 automated tests pass.
- 21 Dec 2026: fewer pages for learners (19 to 13): menu Home, Help, About; Learn page for visitors
  only; Quiz page removed; shorter Home; Help = guides, help near you and jobs on one page; Contact us
  = message form + Instagram messages; team inside About. No redirects (owner's decision): old
  addresses show "Page not found", and a test checks no page links to them. 121 automated tests pass.

- 30 Dec 2026 (finalisation): levels and topics locked behind a quiz, progress with attempts, compulsory
  registration questionnaire with device questions, dashboard results and corrected figures, Instagram
  icon in the header, logos on Help, "consultation" wording. Upgrade tested on a PostgreSQL copy of the
  previous version with answers and results in it. After the update run `python manage.py seed_content` once
  (adds the two device questions).

- 30 Dec 2026 (team content): CV and job search course in six weeks, women's rights course, useful apps, 41
  organisations with logos on Help, HERworld Academy certificate. On an existing database run
  `python manage.py seed_content` once after the update. 178 automated tests pass.

- 30 Dec 2026: the four emails have the HERworld look, with a plain-text version kept. To check in a real
  Gmail inbox after the update.

- 30 Dec 2026: contact form asks for an optional email address and sends one automatic reply in the page's language
  (owner's text). The team's inbox gets a notice without the message; messages are deleted after 12 months.

- 31 Dec 2026: the HERworld Academy certificate has the team's new design (PDF, and its colours on My certificate).
  The other certificate is unchanged.
- 31 Dec 2026: Instagram's logo replaces the word in the footer link; the "You are logged out" message is a small
  note at the bottom that leaves after 5 seconds.

## In progress
- v3 redesign, one reviewed step at a time: 1 foundations and header (this step), 2 home page,
  3 Learn page and topic page (Learn, Check, Practise), 4 lesson and quiz screens with a results screen,
  5 Help hub (done 21 Dec 2026 as one page), 6 remaining pages, 7 learning content (goals, checks, scenarios per topic).

## Remaining work (by priority)
**HIGH**
- Logos missing for 12 organisations; names of the certificate's signatories; a quiz for the useful apps topic, if wanted.
- Confirm the pass mark of the Academy's final quiz (now 90%).
- Which topics are Advanced, and which quiz opens each (admin, no code).
- Content: native review of Armenian and Russian (interface and content); write and fact-check
  paperwork guides; team profiles; vacancies; real Minecraft session dates.

**MEDIUM**
- CI (GitHub Actions) running checks and tests on each push.
- Error alerting and a backup procedure.
- "Shared device" short session at login.
- Accessibility review (WCAG 2.2 AA) and tests on a low-cost Android phone with real users.
- Restrict the dashboard to facilitators and admins.

- Delete accounts that never confirmed their email after a few days (privacy and email squatting).

**LOW**
- Content-Security-Policy; HSTS preload; Umami attribute; race conditions on last place / last
  invite use; translate admin labels if wanted;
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
- 30 Dec 2026: should applicants save progress before they are accepted? Today they do not, so they cannot unlock topics.
- 30 Dec 2026: confirm the 60% pass mark of the Introductory level.
- Avatars, community page, Telegram and more Instagram features: postponed by the owner.
- Navigation (21 Dec 2026): visitors Welcome, Learn, Help, About; learners Home, Help, About plus an account menu.
- Photos: whether consented photos of the team or workshops exist for the home page.
- Learning goals per topic, from the team, to rebuild the checks against them.
- Whether facilitators should see individual survey answers or only totals.
- Retention period for post-pilot survey data.
- Optional: translate the admin into Armenian/Russian instead of English-only.

## External actions for the owner
- Native speakers to check the interface strings added for the v2 redesign and the punctuation
  changed in step 1 of v3 (em dashes removed) in `scripts/ui_translations.py`.
- Native speakers to review `scripts/ui_translations.py` and the HY/RU content tabs.
- Partner organisation to review the privacy notice.
- When ready to deploy: Render account, domain, Brevo account (see DEPLOYMENT.md).

## Next recommended steps
0. Project lead's features, step 5: vacancies and feedback. Scene pictures from the designer (upload in the admin: Activities, Everyday conversations, each scene).
1. Owner review of v3 step 1, then step 2 (home page).
2. CI and broader tests.
3. Deployment preparation.
