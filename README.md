# HERworld website

Learning and support platform for displaced, refugee and migrant women in Armenia.

Built with **Django** (Python). Pages are HTML templates + one CSS file, so if you know HTML, CSS
and Python you can change anything here.

---

## 1. Run it on your laptop (about 10 minutes)

You need **Python 3.12 or newer** ([python.org](https://www.python.org/downloads/)).
Open a terminal in this folder (the one with `manage.py`), then:

```bash
python -m venv .venv
# macOS / Linux:
source .venv/bin/activate
# Windows (PowerShell):
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
python manage.py migrate          # creates the local database (db.sqlite3)
python manage.py seed_content     # loads the lessons, quizzes, scenario, surveys and prints the pilot invite code
python manage.py createsuperuser  # your team account (username, then password)
python manage.py runserver
```

Open **http://localhost:8000**: the site. Open **http://localhost:8000/admin/**: the team area.

> **PDF certificates on Windows:** WeasyPrint needs one extra install (GTK). If downloading a
> certificate shows an error, follow https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#windows.
> Everything else works without it.

Run the automatic checks any time with `python manage.py test` (163 tests: the participant journey,
locked topics, the registration questionnaire, admin permissions, login lockout and the pilot exports).

---

## 2. Where things are

| I want to change… | File / place |
|---|---|
| Lessons, quizzes, scenarios, guides, resources, vacancies, team | **The admin** (`/admin/`), no code needed. Every text has HY / RU / EN tabs. |
| Page text that is not in the admin (home, about, privacy…) | `templates/core/*.html` |
| Its Russian / Armenian translation | `scripts/ui_translations.py` then run `python scripts/apply_translations.py` |
| Colours, fonts, spacing, mobile layout | `static/css/style.css` (colours at the top: white, wine, raspberry, blush, ink); rules in `docs/DESIGN.md` |
| Design guidance used by Claude Code (not part of the site) | `.claude/skills/` (see its `README.md`; `docs/DESIGN.md` comes first) |
| The header, menu and footer (one place for all pages) | `templates/base.html` |
| Login / registration rules | `accounts/forms.py`, `accounts/views.py` |
| Pilot dashboard numbers | `core/views.py` → `pilot_metrics()` |
| Starter content (used once on a new database) | `core/management/commands/seed_content.py`; the team's courses, organisations and logos in `core/content/` |

**Apps (folders):** `accounts` (email sign-up with a confirmation code, login) · `learning` (tracks, activities, quizzes,
scenarios, Minecraft sessions, progress) · `guides` (paperwork guides) · `mentoring` (mentor
requests, referrals) · `surveys` (baseline / endline / satisfaction) · `certificates` · `core`
(public pages, dashboard, resources, vacancies, feedback).

### How content is organised
**Track** (a topic) → ordered **activities**. An activity is one of:
- **Lesson**: text (+ optional audio MP3 per language, video link). In the text, an empty line = new
  paragraph, `- ` = bullet, `## ` = subheading, `[text](https://address)` = link, `> ` = framed example,
  `! Title` followed by `> ` lines = answer hidden until opened.
- **Quiz**: questions with answer choices; tick *best answer*; write feedback for each choice.
- **Everyday scenario**: same, plus a *character* and *what the character says (in Armenian)*;
  each choice can have an *Armenian phrase to practise*.
- **Minecraft session**: describes the Minecraft centre (administrative office, interview preparation,
  career advising). It can show a scenario's dialogue on its page (*scene script*); none is linked today,
  because the website scenes are not part of the Minecraft world. Add dates under *Minecraft sessions*; after the workshop tick who attended.

**Levels:** each track has a level (*Levels* in the admin: pass mark, open without an account). To lock a
track, choose its *quiz to pass first*. The rules are in `learning/access.py`.

A track marked *required for the certificate* must be completed (Minecraft sessions do not count, because
they depend on attending). A track marked *part of the HERworld Academy certificate* counts for the second certificate. There is no approval step: a learner can
use the whole site once she has confirmed her email with the 6-digit code and answered the registration questionnaire.

---

## 3. Running the pilot (team)

1. **Sign-up**: participants join with their email. HERworld emails them a 6-digit code; once they
   type it, the account is active (no approval by the team). If a code never arrives, check the
   address with her, then *Participants* → tick → *Mark email as confirmed*. The dashboard lists
   accounts whose email is not confirmed yet.
   **Invite codes**: `seed_content` creates one for "Pilot 1" (30 uses). A code now only places the
   participant in that cohort.
2. **Team members**: create the account, tick *staff status*, add to the group **Facilitators**
   (participants, mentoring, referrals, sessions) or **Content editors** (lessons, guides, resources).
   Only a **superuser** can give staff status, groups, permissions or the facilitator/admin role, and
   only a superuser can edit or reset the password of a team account. Facilitators can set a
   participant's role to *Mentor*. The admin and the team dashboard are always in English;
   content is still written in HY / RU / EN tabs.
3. **Forgotten passwords**: participants reset them from the login page (the link is emailed).
   If that fails: open the participant in the admin → *Password* → set a temporary one.
4. **Surveys**: the starting questionnaire is the compulsory last step of registration. At the end of the pilot, tick
   *show on learners' page* for the end-of-programme and satisfaction surveys.
   Read the answers under *Survey answers* (open one response to see every answer, including
   free text). To export: filter by survey, tick the responses (or "select all"), then choose
   *Export answers of selected responses (anonymous CSV)*.
5. **Referrals**: log each introduction under *Referrals*; update the *outcome* later
   (a referral is not a job, so the dashboard counts them separately).
6. **Dashboard**: `/team/dashboard/` shows the pilot targets (30 participants, 90% completion,
   ≥15 referrals, 75% satisfaction), confidence before/after, and an **anonymous CSV export** for reports.
7. **Monthly**: run `python manage.py purge_inactive` (deletes accounts unused for 2 years, as promised
   in the privacy notice).

---

## 4. Put it online (Render)

1. Create a free **GitHub** account and upload this folder as a **private** repository
   (GitHub Desktop is the easiest way). `.gitignore` already keeps the database and secrets out.
2. Create a **Render** account → *New* → *Blueprint* → choose the repository. `render.yaml` creates
   the website (Docker, Frankfurt) and a PostgreSQL database, on the **free plan**: for showing the site, not for
   participants (the database expires after 30 days). See `docs/DEPLOYMENT.md` to move to the paid plan.
3. The site is online at its free `….onrender.com` address with nothing to type. Registration says "opens soon"
   until the email settings are filled in Render → *herworld* → *Environment* (see `docs/DEPLOYMENT.md`).
   `TRUSTED_PROXY_COUNT` defaults to 1 (Render's proxy); set it to 2 if you turn on Cloudflare proxying
   (orange cloud), otherwise the login lockout cannot see visitors' real addresses.
4. The lessons are loaded at the first start. Log in at `/admin/` with the username `admin` and the password shown
   in Render → *herworld* → *Environment* → `ADMIN_PASSWORD`, then change it (top right, *Change password*).
5. **Domain**: buy one (e.g. `herworld.am` or `.org`), add it in Render → *Settings → Custom domains*.
   HTTPS is automatic.
6. **Google**: add the domain in [Google Search Console](https://search.google.com/search-console)
   and submit `https://YOUR-DOMAIN/sitemap.xml`. Pages already include titles, descriptions,
   language alternates (hreflang) and structured data.

Every time you push to GitHub, Render rebuilds and publishes the site automatically.

---

## 5. Before inviting real participants: checklist

- [ ] **Native speakers review** all Armenian and Russian text (interface: `scripts/ui_translations.py`;
      content: admin HY/RU tabs). These first translations were drafted by AI.
- [ ] Team re-checks facts: emergency number (112), civic quiz, resources list, UNHCR hotline hours.
- [ ] Write and fact-check the paperwork guides, then tick *published* (two drafts are included).
- [ ] Replace the example Minecraft session with real dates; add team profiles (*Team members*).
- [ ] Confirm the privacy notice (`templates/core/privacy.html`) with your partner organisation.
- [ ] Test the full journey on 2–3 real phones (cheap Android included) with 3–5 women.

## Security & privacy built in
Passwords hashed by Django · an account is locked for 1 hour after 6 wrong passwords from the same
address (django-axes; other people on the same Wi-Fi are not affected) · facilitators cannot change
anyone's access rights · HTTPS-only cookies and HSTS in
production · no legal status, ID numbers or addresses stored · consent recorded at sign-up · the public certificate check shows the first name only · users can
download and delete their data · anonymous exports · no advertising trackers · all scripts and fonts
served from the site itself (no Google calls).

---

## Documentation

Detailed documentation is in [`docs/`](docs/):
[overview](docs/PROJECT_OVERVIEW.md) · [architecture](docs/ARCHITECTURE.md) ·
[features](docs/FEATURES.md) · [status](docs/PROJECT_STATUS.md) · [decisions](docs/DECISIONS.md) ·
[database](docs/DATABASE.md) · [security & privacy](docs/SECURITY_AND_PRIVACY.md) ·
[setup](docs/SETUP.md) · [deployment](docs/DEPLOYMENT.md) · [design system](docs/DESIGN.md).

Guides for the team (non-technical, PDF) are in [`team-guides/`](team-guides/), starting with
[how to use the admin](team-guides/ADMIN_HOW_TO.pdf).
