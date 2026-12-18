# Feature inventory

Statuses: COMPLETE · IN PROGRESS · PARTIALLY IMPLEMENTED · NOT IMPLEMENTED · BLOCKED · REQUIRES APPROVAL.
"Tested" names automated tests (`core/tests.py`, `accounts/tests.py`) unless marked "browser" (manual check).
Updated 18 Dec 2026.

| Feature | Status | Main files | Tested | Limitations / remaining work |
|---|---|---|---|---|
| Three languages (hy default, ru, en) | COMPLETE | `config/settings.py`, `locale/`, `scripts/ui_translations.py`, `*/translation.py` | pages in 3 languages | Armenian and Russian drafted by AI: native review needed |
| Sign-up (email or phone, consent, 18+) | COMPLETE | `accounts/forms.py`, `accounts/views.py` | phone formats, consent, duplicates | none |
| Invite codes (instant approval) | COMPLETE | `accounts/models.py` | uses decrement | two sign-ups on the last use at once may error |
| Approval by the team | COMPLETE | `accounts/admin.py` | certificate needs approval | no notification to the team on new sign-ups |
| Login with email or phone | COMPLETE | `accounts/backends.py` | other phone format | none |
| Login lockout | COMPLETE | `accounts/security.py`, settings | per account, behind proxy, forged headers, phone spellings, browser | none |
| Password reset by email | COMPLETE (not tested) | `accounts/urls.py` | none | needs SMTP in production; phone accounts reset by a facilitator |
| Profile, password change | COMPLETE (not tested) | `accounts/views.py` | none | none |
| Download my data / delete account | COMPLETE | `accounts/views.py` | yes | none |
| Learning path (5 steps) | COMPLETE | `learning/views.py`, `templates/learning/path.html` | via journey tests | none |
| Lessons (text, audio, video link) | COMPLETE | `learning/` | browser | none |
| Quizzes and scenarios (first-try score) | COMPLETE | `learning/views.py` | scoring, members only | none |
| Quiz page (all quizzes with best score) | COMPLETE | `learning/views.py` `quiz_list`, `templates/learning/quiz_list.html` | best score shown | no pass mark yet (owner to decide) |
| Members-only access (lessons, quizzes, guides, help, jobs) | COMPLETE | `accounts/decorators.py` | redirects, return after sign-up, off-site next refused | none |
| Visitor and learner menus, account menu | COMPLETE | `templates/base.html`, `core/templatetags/herworld.py` | menus per role, current item | none |
| Minecraft sessions (booking, attendance) | PARTIALLY IMPLEMENTED | `learning/` | certificate exclusion | link between website and Minecraft world undecided (out of scope for now); placeholder session only |
| Paperwork guides | PARTIALLY IMPLEMENTED | `guides/` | drafts hidden | no published guide yet: content to write and fact-check |
| Community resources | COMPLETE | `core/` | none | 4 seed entries; team to complete |
| Vacancies | COMPLETE (empty) | `core/` | none | no content |
| Team page | COMPLETE (empty) | `core/` | none | no team profiles yet |
| Feedback form | COMPLETE | `core/views.py` | none | honeypot only, no rate limit |
| Mentor requests | COMPLETE (not tested) | `mentoring/` | none | no notification to the team |
| Referrals and outcomes | COMPLETE | `mentoring/` | via dashboard | no follow-up reminders |
| Surveys | COMPLETE | `surveys/` | baseline answer; team reads answers, anonymous answer export, editors blocked | follow-up surveys (3 and 6 months) not scheduled automatically |
| Certificate (claim, PDF with QR) | COMPLETE | `certificates/` | approval, PDF | none |
| Certificate public check (first name only) | COMPLETE | `certificates/` | valid, invalid, first name only | none |
| Team dashboard | COMPLETE | `core/views.py` | averages | open to every staff member |
| Anonymous CSV export | COMPLETE | `core/views.py` | no email in export, scale-only means | none |
| Admin (Unfold, three-language content) | COMPLETE | `*/admin.py` | English team area | team area English-only by decision |
| Admin permission groups and guard rails | COMPLETE | `accounts/admin.py`, `seed_content` | facilitator boundaries | none |
| SEO basics (titles, hreflang, sitemap, robots, social image) | COMPLETE | `base.html`, `core/sitemaps.py` | hreflang present | none |
| Visual identity "Studio" (v3) | IN PROGRESS (step 1 of 7 done: colours, fonts, components, header, footer) | `static/css/style.css`, `static/fonts/`, `docs/DESIGN.md` | page render tests, overflow scan of 15 pages × 3 languages × 7 widths (360–1920px) | pages are redesigned one by one (home, learning, guides, others); changed translations need native review |
| "Continue where you left off" and topic outline on lessons | COMPLETE | `learning/views.py` (`path`, `_render_activity`), `templates/learning/` | `core/tests.py` RedesignedPagesTests | none |
| Error pages under HTMX | COMPLETE | `base.html` | config present, browser | none |
| Inactive account purge | COMPLETE (manual) | `purge_inactive` | none | must be run monthly by hand |
| Deployment (Render) | BLOCKED | `Dockerfile`, `render.yaml` | `check --deploy` | needs owner's accounts (see DEPLOYMENT.md) |
| Error alerting, backups, CI | NOT IMPLEMENTED | none | none | see PROJECT_STATUS.md |
| Analytics (cookieless) | PARTIALLY IMPLEMENTED | `base.html` | none | Plausible works; Umami needs a website ID attribute fix |
