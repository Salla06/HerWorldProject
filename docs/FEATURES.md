# Feature inventory

Statuses: COMPLETE · IN PROGRESS · PARTIALLY IMPLEMENTED · NOT IMPLEMENTED · BLOCKED · REQUIRES APPROVAL.
"Tested" names automated tests (`core/tests.py`, `accounts/tests.py`) unless marked "browser" (manual check).
Updated 30 Dec 2026.

| Feature | Status | Main files | Tested | Limitations / remaining work |
|---|---|---|---|---|
| Three languages (hy default, ru, en) | COMPLETE | `config/settings.py`, `locale/`, `scripts/ui_translations.py`, `*/translation.py` | pages in 3 languages | Armenian and Russian drafted by AI: native review needed |
| Sign-up with email (consent, 18+) | COMPLETE | `accounts/forms.py`, `accounts/views.py`, `templates/accounts/register.html` | consent, duplicates, no phone field; password typed twice (mismatch refused); "I agree" links to the privacy notice in her language (new tab); one or more goals (none or unknown refused), saved in a fixed order, editable on the account page; browser (HY/EN/RU, desktop and phone) | none |
| Log in and Join under the cherry tree (living tree, step 1) | COMPLETE | `templates/accounts/_auth_base.html`, `login.html`, `register.html`, `_flower.html`, `static/js/living-tree.js`, `static/img/tree/` | `accounts/tests.py` (every question kept, tree decorative); browser 360 to 1920px in HY, RU, EN, keyboard, errors, stop button, reduced motion | short new HY and RU labels to review; not tried on a real phone |
| Show/hide password ("eye") | COMPLETE | `templates/includes/field.html`, `static/js/forms.js` | on every password field of the site; button hidden without JavaScript; keyboard and screen-reader label; fields go back to hidden before the form is sent; browser check incl. after an HTMX form error | none |
| Email confirmation with a 6-digit code | COMPLETE (real sending BLOCKED until an SMTP account exists) | `accounts/models.py` (`EmailVerification`), `accounts/views.py`, `templates/accounts/verify.html`, `verification_email.txt` | right/wrong code, 5-try block, 24 h expiry, resend once a minute, login before confirming, page needs password first, email in her language, password reset confirms, team-created accounts, admin action; checked in a browser (EN desktop, HY phone) | emails print in the console until SMTP is set; no clean-up of accounts never confirmed |
| Pilot applications (accept or waitlist) | COMPLETE (emails BLOCKED until SMTP exists) | `accounts/models.py` (`application_status`, `PilotApplication`), `accounts/admin.py`, `accounts/notifications.py`, `templates/accounts/application_*` | pending after sign-up, list shows only confirmed learners, accept and waitlist record who and when, email in her language, failed email keeps decision, status not editable by hand, progress saved only when accepted, mentor and Minecraft for the pilot group; browser (HY sign-up and learner page, admin list) | emails print in the console until SMTP is set |
| Invite codes (cohort only) | COMPLETE | `accounts/models.py` | uses decrement, cohort set; sign-up form explains what the code is for (21 Dec) | two sign-ups on the last use at once may error |
| Approval by the team | REMOVED 18 Dec 2026 (replaced by email confirmation) | none | none | none |
| Login with email | COMPLETE | `accounts/backends.py` | capitals in email | phone login removed |
| Login lockout | COMPLETE | `accounts/security.py`, settings | per account, behind proxy, forged headers, email capitals, browser | none |
| Password reset by email | COMPLETE | `accounts/urls.py`, `accounts/views.py` | full reset also confirms the email | needs SMTP in production |
| Designed emails (code, accepted, waiting list, password reset) | COMPLETE (not yet seen in a real inbox) | `accounts/emails.py`, `templates/emails/`, `templates/accounts/*_email.html` and `.txt` | HTML and text versions, three languages, links, names escaped; browser at 390px, pictures blocked | Brevo adds an "Unsubscribe" link, see DEPLOYMENT.md |
| Profile, password change | COMPLETE (not tested) | `accounts/views.py` | none | none |
| Download my data / delete account | COMPLETE | `accounts/views.py` | yes | none |
| Learning pathways: topics grouped by category on the home page, the Learn page and a learner's Home; empty categories hidden | COMPLETE (3 of 5 categories have content) | `learning/pathways.py`, `Track.category`, `templates/core/home.html`, `templates/learning/track_list.html` | `learning/tests.py` LearningPathwayTests, `core/tests.py` HomePageTests | Entrepreneurship and Personal development need a first topic; new HY and RU text needs native review |
| Learner Home (My path): continue card, 3 activities, topics, mentor, certificate | COMPLETE | `learning/views.py` `path`, `templates/learning/path.html` | journey tests, no "5 steps" block (removed 21 Dec 2026) | none |
| Levels and locked topics | COMPLETE | `learning/access.py`, `learning/models.py` (`Level`, `Track.level`, `Track.required_quiz`), `templates/learning/_lock_reason.html` | `learning/test_unlocking.py` (13 tests: every address, visitor / applicant / participant / team, 8 and 9 of 10, retakes), browser HY/RU/EN 360 to 1536px | all topics are Introductory until the team decides; new HY and RU text to review; uploaded audio files can be opened by anyone who has their address |
| Progress: topics, quizzes, best score, attempts, open topics | COMPLETE | `learning/progress.py`, `templates/learning/path.html`, Admin → Learning progress | `learning/test_unlocking.py`, `surveys/test_registration.py` | saved for accepted participants only |
| Compulsory registration questionnaire (with device questions) | COMPLETE | `surveys/registration.py` (middleware), `surveys/views.py`, `templates/surveys/take.html` | `surveys/test_registration.py`, browser HY/RU/EN | HY and RU text to review |
| Questionnaire results on the dashboard | COMPLETE | `surveys/stats.py`, `templates/core/team_dashboard.html` | `surveys/test_registration.py` | shown only to people allowed to read survey answers |
| Instagram icon in the header | COMPLETE | `templates/includes/instagram_link.html` | link and new tab; browser | none |
| Organisation logos on Help | COMPLETE | `core/models.py` `Resource.logo`, `templates/guides/list.html` | shown only when present | 12 organisations have no logo in the team's guide |
| Lessons (text, audio, video link) | COMPLETE | `learning/` | browser | none |
| Quizzes (lead's rules: must be right to move on, explanations, no skipping) | COMPLETE | `learning/views.py` `_quiz_flow`, `templates/learning/quiz.html`, `static/js/quiz.js` | `learning/tests.py` (11 tests), browser in Armenian on desktop and phone | RU quiz text drafted by AI, to review |
| Practice mode for visitors and applicants (introductory lessons, quizzes and scenes, nothing saved) | COMPLETE | `learning/views.py` `activity_detail` | visitor, pending and accepted cases | none |
| My path: "Completed activities: n of 3" with Not started / In progress / Completed | COMPLETE | `learning/progress.py` `programme_activities`, `templates/learning/path.html` | states and count tested | none |
| Certificate (lead's text, completion date kept on reprints, PDF in HY/RU/EN) | COMPLETE | `certificates/views.py`, `templates/certificates/` | `mentoring/tests.py` CertificateTests, PDF checked in HY and RU | name typed at claim time (prefilled with her chosen name) |
| Mentor request (3 specialists, form on the site, team replies by email) | COMPLETE | `mentoring/views.py`, `mentoring/forms.py`, `mentoring/admin.py`, `templates/mentoring/request.html` | `mentoring/tests.py` (7 tests), browser in EN and HY | no email to the team on a new request (check the admin); HY and RU text AI-drafted, to review |
| Contact us (message form + 3 copyable Instagram messages; replaced Feedback and Connect, 21 Dec 2026) | COMPLETE | `core/views.py` `contact`, `templates/core/contact.html`, `templates/includes/copy_message.html`, `static/js/copy-message.js` | `core/tests.py` SimplerSiteTests, `mentoring/tests.py` | honeypot only, no rate limit |
| Simulation "A day in HERworld" (lead's 4 scenes, only A goes on at the ticket machine) | COMPLETE | `learning/views.py` `_scene_flow`, `templates/learning/scenes.html` | `learning/tests.py` (9 tests), browser in Armenian and Russian, desktop and phone | scene pictures not yet provided by the designer (description shown instead); RU text to review |
| Members-only access (guides, help, jobs, Minecraft, advanced topics; introductory lessons open since 30 Dec) | COMPLETE | `accounts/decorators.py` | redirects, return after sign-up, off-site next refused | none |
| Visitor menu (Welcome, Learn, Help, About) and learner menu (Home, Help, About + account menu), simplified 21 Dec 2026 | COMPLETE | `templates/base.html`, `core/templatetags/herworld.py` | menus per role, current item, crawl finds no link to a missing page | none |
| Help page (paperwork, help near you, jobs on one page with jump buttons) | COMPLETE | `guides/views.py` `guide_list`, `templates/guides/list.html` | three sections, members only | content still to add (guides, vacancies) |
| Minecraft sessions (booking, attendance) | PARTIALLY IMPLEMENTED | `learning/` | certificate exclusion | link between website and Minecraft world undecided (out of scope for now); placeholder session only |
| Paperwork guides | PARTIALLY IMPLEMENTED | `guides/` | drafts hidden | no published guide yet: content to write and fact-check |
| Community resources: 41 organisations in 9 sections, emergency numbers first | COMPLETE | `core/content/help_organisations.py`, `core/models.py`, `templates/guides/list.html` | `core/tests.py` TeamContentTests, browser HY/RU/EN | RU text to review; contacts to re-check regularly |
| Courses from the team: CV and job search (6 weeks), women's rights, useful apps | COMPLETE | `core/content/courses.json`, `seed_content` | TeamContentTests, browser HY/RU/EN | RU text to review; no quiz supplied for useful apps |
| HERworld Academy certificate (second certificate) | COMPLETE | `certificates/`, `learning/progress.py` `academy_progress`, `templates/certificates/pdf_academy.html` | `mentoring/tests.py` AcademyCertificateTests, PDF checked | signed by hand; pass mark to confirm |
| Vacancies | COMPLETE (empty) | `core/` | none | no content |
| Team section of About | COMPLETE (empty) | `core/views.py` `about`, `templates/core/about.html` | member shown | no team profiles yet |
| Mentor requests (admin) | COMPLETE | `mentoring/admin.py` | `mentoring/tests.py` (admin reply link) | no notification to the team |
| Referrals and outcomes | COMPLETE | `mentoring/` | via dashboard | no follow-up reminders |
| Surveys | COMPLETE | `surveys/` | baseline answer; team reads answers, anonymous answer export, editors blocked | follow-up surveys (3 and 6 months) not scheduled automatically |
| Certificate (claim, PDF with QR) | COMPLETE | `certificates/` | completion, PDF | none |
| Certificate public check (first name only) | COMPLETE | `certificates/` | valid, invalid, first name only | none |
| Team dashboard | COMPLETE | `core/views.py` | averages | open to every staff member |
| Anonymous CSV export | COMPLETE | `core/views.py` | no email in export, scale-only means | none |
| Admin (Unfold, three-language content) | COMPLETE | `*/admin.py` | English team area | team area English-only by decision |
| Admin permission groups and guard rails | COMPLETE | `accounts/admin.py`, `seed_content` | facilitator boundaries | none |
| SEO basics (titles, hreflang, sitemap, robots, social image) | COMPLETE | `base.html`, `core/sitemaps.py` | hreflang present | none |
| Visual identity "Studio" (v3) | IN PROGRESS (steps 1 and 2 of 7 done: foundations, header, footer, colour-boundary rule, home page; white page base and new logo since 25 Dec 2026) | `static/css/style.css`, `static/fonts/`, `docs/DESIGN.md` | page render tests, overflow scan of 15 pages × 3 languages × 7 widths (360–1920px) | pages are redesigned one by one (home, learning, guides, others); changed translations need native review |
| Home page (visitors) | COMPLETE | `templates/core/home.html`, `core/views.py` `home` | HomePageTests (content, HY/RU text, learner redirect), overflow scan HY/RU/EN 360–1536px | new HY/RU strings need native review |
| "Continue where you left off" and topic outline on lessons | COMPLETE | `learning/views.py` (`path`, `_render_activity`), `templates/learning/` | `core/tests.py` RedesignedPagesTests | none |
| Error pages under HTMX | COMPLETE | `base.html` | config present, browser | none |
| Inactive account purge | COMPLETE (manual) | `purge_inactive` | none | must be run monthly by hand |
| Deployment (Render) | BLOCKED | `Dockerfile`, `render.yaml` | `check --deploy` | needs owner's accounts (see DEPLOYMENT.md) |
| Error alerting, backups, CI | NOT IMPLEMENTED | none | none | see PROJECT_STATUS.md |
| Analytics (cookieless) | PARTIALLY IMPLEMENTED | `base.html` | none | Plausible works; Umami needs a website ID attribute fix |
