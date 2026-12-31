# Architecture

## Overview
A single Django 5.2 project (`config/`) with seven apps, server-rendered HTML templates, one CSS file
and HTMX for smoother navigation. No JavaScript framework, no external API at runtime.

```
Browser ──HTTPS──> Render proxy ──> gunicorn ──> Django
                                                  ├─ WhiteNoise (static files)
                                                  ├─ PostgreSQL (production) / SQLite (local)
                                                  ├─ media disk (/var/data/media: lesson audio, team photos)
                                                  └─ SMTP (code, application result and password-reset emails, e.g. Brevo)
```

## Apps and responsibilities
| App | Responsibility | Main models |
|---|---|---|
| `accounts` | email sign-up with a 6-digit confirmation code, login, invite codes (cohort), profile, data download, deletion, lockout helpers | `User`, `EmailVerification`, `InviteCode` |
| `learning` | tracks, activities (lesson, quiz, scenario, Minecraft session), questions, progress, session booking | `Track`, `Level`, `Activity`, `Question`, `Choice`, `MinecraftSession`, `Attempt` |
| `guides` | step-by-step paperwork guides with official sources | `Guide`, `GuideStep`, `GuideSource` |
| `mentoring` | mentor requests and sessions, referrals and outcomes | `MentorRequest`, `MentorSession`, `Referral` |
| `surveys` | baseline / endline / satisfaction / follow-up questionnaires | `Survey`, `SurveyQuestion`, `SurveyResponse`, `SurveyAnswer` |
| `certificates` | claim, PDF (WeasyPrint + QR), public check | `Certificate` |
| `core` | public pages (home, about with team, contact us with its automatic reply, team notice and 12-month deletion in `core/contact.py`, privacy), resources, vacancies, feedback, sitemap/robots, team dashboard, CSV export, management commands | `TeamMember`, `Resource`, `Vacancy`, `Feedback` |

Shared logic: `learning/access.py` (who may open a topic), `surveys/registration.py` (the compulsory
questionnaire), `surveys/stats.py` (its totals), `surveys/testing.py` (helpers for tests only), `learning/pathways.py` (published topics grouped by learning area, for the home page, the
Learn page and a learner's Home; empty categories left out) and `learning/progress.py` (completion, certificate readiness, track progress), used by
the learner path, certificates and the dashboard.

## URLs (`config/urls.py`)
- Not translated: `/admin/`, `/i18n/` (language switch), `/robots.txt`, `/sitemap.xml`, `/team/…`, `/media/…`.
- Translated (prefix `/hy/`, `/ru/`, `/en/`): `core.urls` (home, about, privacy, contact), `accounts.urls` (join, login, logout, account, my-data, delete, password-reset),
  `learning.urls` (my-path, my-path/<area>, learn, learn/<track>, activity/<slug>, …), `guides/` (the Help page: guides, help near you and jobs; guide detail pages), `mentor/`,
  `survey/<slug>/`, `certificate/` (mine, pdf/<code>, check/<code>).

## Request flow and middleware
`SecurityMiddleware → WhiteNoise → AssetVersionMiddleware (a tab opened before an update loads its next page whole) → Session → LocaleMiddleware → TeamAreaLanguageMiddleware (admin and
team pages always English) → Common → CSRF → Auth → Messages → RegistrationQuestionnaireMiddleware (learners who have not answered it) → Clickjacking → AxesMiddleware (login lockout)`.

Authentication backends: `AxesStandaloneBackend` (blocks locked accounts) then
`accounts.backends.EmailOrPhoneBackend` (email, or internal admin username; the name is historical).
The backend does not check that the email is confirmed; `accounts.views.login_view` does, and sends an
unconfirmed person to `/join/confirm/` without logging her in.

Sign-up flow: `/join/` creates the account and emails a code → the account id is kept in the session
(`pending_verification_user`) → `/join/confirm/` checks the code, marks the email confirmed and logs
her in → the registration questionnaire → the page she wanted, or `/my-path/`. `/join/confirm/new-code/` (POST) sends a new code, at most once a minute.

## Languages
- Interface text: Django i18n. Russian and Armenian strings are kept in `scripts/ui_translations.py`
  and written to `locale/*/LC_MESSAGES/django.po|.mo` by `scripts/apply_translations.py`.
- Content: django-modeltranslation adds `_hy`, `_ru`, `_en` columns to translatable fields
  (`*/translation.py`); the admin shows HY / RU / EN tabs. Default language Armenian; fallback en → hy → ru.

## Templates and front end
- `templates/base.html`: header, mobile menu, language switcher, messages, footer, SEO tags
  (title, description, hreflang, canonical, Open Graph), HTMX with `hx-boost` and an `htmx-config`
  meta tag so error pages (404, 429, 500) are displayed.
- One folder per app under `templates/`; `templates/includes/field.html` renders form fields.
- `static/css/style.css`: design tokens (colours, spacing) at the top, then components (see `docs/DESIGN.md`).
- `static/img/`: official logo exports, favicon, pixel-art icons (`icons/`) and learner character.
- `static/fonts/`: Tinos + Commissioner (Latin, Cyrillic) and Noto Serif / Sans Armenian, self-hosted; Jost is only for
  the certificate PDF in two languages; Noto Sans Latin/Cyrillic is still used by the first certificates' PDF. `static/js/htmx.min.js` (2.0),
  `static/vendor/jquery-ui.min.js` (served locally for the admin's language tabs, see `core/apps.py`).
- Lesson text uses a tiny markup rendered safely by the `rich` filter (`core/templatetags/herworld.py`).

## Dependencies (`requirements.txt`)
Django, django-modeltranslation, django-unfold, django-axes, dj-database-url, whitenoise, gunicorn,
pillow, qrcode, weasyprint (needs Pango system libraries, installed in the `Dockerfile`), polib,
psycopg.

## Course files
`learning/course_files.py` creates courses from data, for `seed_content` (the public `core/content/courses.json`) and for
the admin page **Tracks → Import courses** (files kept private by the team). The admin accepts a JSON file:
`{"courses": [{slug, category, level, order, icon, title, summary, activities: [{slug, kind, title, minutes, body}]}]}`.
`kind` is `lesson` or `quiz`; a quiz has `questions: [{prompt, explanation, choices, correct}]` (`correct` counts from 0)
and may have its own `level`. Every text is `{"en", "ru", "hy"}`. The whole file is checked before anything is saved.
**A file with private answers must never be committed: this repository is public.**

## Management commands
- `seed_content`: starter tracks, quizzes, scenario, surveys, resources, draft guides, permission
  groups (Facilitators, Content editors) and a pilot invite code. Safe to re-run: the
  team's courses and organisations (`core/content/`) are only created, never changed; the older starter topics are rewritten.
- `prepare_site`: run at each container start: migrations, starter content and first team account on an empty
  database, logos put back.
- `purge_inactive [--dry-run]`: deletes learner accounts with no login for 2 years (privacy promise).
