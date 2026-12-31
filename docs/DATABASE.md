# Database

- **Production:** PostgreSQL (Render), configured by `DATABASE_URL`.
- **Local:** SQLite file `db.sqlite3` (git-ignored), used when `DATABASE_URL` is not set.
- Primary keys: `BigAutoField`. Times stored in UTC, shown in Asia/Yerevan.
- Translated fields have one column per language (`title_hy`, `title_ru`, `title_en`, …), marked † below.

## Models

### accounts
**User** (custom, `AUTH_USER_MODEL`)
- `email` (unique; required by the sign-up form since 18 Dec 2026, still nullable in the database for
  old phone accounts), `phone` (unique, optional, normalised to `+374…`; no longer collected, kept so
  no data is lost), `display_name`
  (preferred name), `preferred_language`, `role` (learner / mentor / facilitator / admin),
  `goals` (one or more of citizenship / work / everyday, stored comma-joined, e.g. `citizenship,work`;
  read with `goal_list` / `get_goals_display()`; replaced the single `goal` field on 21 Dec 2026,
  migration `0004_user_goals` copies the old value, so no answer is lost; older values shown as stored), `cohort`,
  `application_status` (pending / accepted / waitlisted, default pending), `application_decided_at`,
  `application_decided_by` → User (set to null if that team account is deleted), `email_verified_at` (empty until the emailed code is entered; such accounts cannot
  log in), `consent_at`, `public_id` (UUID used in exports),
  plus Django's password hash, `username` (generated, never shown), `is_staff`, `is_superuser`,
  `last_login`, `date_joined`.
- `is_approved` and `approved_at` were removed in migration `accounts.0002_email_verification`
  (no more approval by the team). That migration first sets `email_verified_at = date_joined` on every
  existing account, so nobody created before the change is locked out.

- Migration `accounts.0003_pilot_application` adds the application fields and marks every account that
  already existed as accepted, so nobody loses access to saved progress.

**PilotApplication**: a proxy of User (no table) used only for the admin list of applications.

**EmailVerification**: one row per person waiting to confirm her email. `user` (one-to-one, deleted
with the user), `code_hash` (HMAC-SHA256 of the 6-digit code, never the code), `sent_at`, `attempts`.
Deleted once the email is confirmed.

**InviteCode**: `code` (unique, 6 characters), `cohort`, `uses_left`, `expires_on`, `note`.

### learning
- **Level**: `code` (unique), `name`†, `order`, `pass_percent` (0 to 100), `open_to_visitors`. Two rows are
  created by migration `0007`: Introductory (60, open) and Advanced (90, members). Migration `0010` adds Beginner course
  quiz (75, open), set on the quizzes of the curriculum's beginner courses.
- **Track**: `title`†, `slug`, `summary`†, `icon`, `step` (learn / practise), `category` (learning area:
  practical / social / economic / empowerment), `level` → Level (required, protected),
  `required_quiz` → Activity (optional; the quiz that opens the topic; protected from deletion; loops refused), `order`,
  `required_for_certificate` (now: listed on the first certificates' check page only), `counts_for_academy` (now: listed on old Academy
  certificates only), `is_published`.
- **Activity** → Track: `kind` (lesson / quiz / scenario / minecraft), `title`†, `slug`, `intro`†,
  `body`†, `audio`† (file per language), `video_url`, `minutes`, `script` → Activity (scenario used
  in a Minecraft session), `level` → Level (optional, a quiz harder or easier than its topic), `counts_for_certificate` (not read any more, hidden from the admin), `notice`† (short message shown before a quiz), `source_label`†,
  `source_url` (where the quiz facts come from), `is_published`.
- **Question** → Activity: `character`†, `character_line` (Armenian), `scene_title`†, `image` (scene picture, `media/scenes/`), `image_alt`†
  (picture description, shown in words while there is no picture), `prompt`†, `explanation`† (shown
  after any answer), `order`. Migration `learning.0003_quiz_explanations_and_sources` adds the four new
  fields; all are optional, so existing data is unchanged. Migration `learning.0004_scene_pictures` adds
  `scene_title`, `image` and `image_alt` (optional) and a help text on `Choice.is_correct`.
- **Choice** → Question: `text`†, `phrase` (Armenian), `is_correct`, `feedback`†, `order`.
- **MinecraftSession** → Activity: `starts_at`, `place`, `join_instructions`†, `capacity`,
  `facilitator` → User, `registered` ↔ User, `attended` ↔ User.
- **Attempt**: User × Activity (unique together), `score`, `total`, `completed_at` (best score kept), `tries` (finished runs),
  `passed_at` (first time the pass mark was reached; never cleared). A row with an empty
  `completed_at` means "in progress": it is created when an accepted participant starts a quiz or scene.

### guides
- **Guide**: `title`†, `slug`, `category`, `summary`†, `you_need`†, `cost_and_time`†, `where`†,
  `last_checked`, `checked_by`, `is_published` (default off), `order`.
- **GuideStep** → Guide: `title`†, `details`†. **GuideSource** → Guide: `label`†, `url`.

### mentoring
- **MentorRequest** → User: `topic` (since 21 Dec: `hr`, `social_worker`, `teacher`; older topics kept
  for earlier requests), `message` (optional, max 1,000 characters, checked by
  `mentoring/forms.py`), `preferred_contact` (`email` for requests sent through the site form since
  21 Dec 2026; `instagram` for the few made in between), `status`, `mentor` → User
  (role mentor), `team_notes` (not shown to the learner).
- **MentorSession** → MentorRequest: `date`, `minutes`, `summary`.
- **Referral** → User: `kind`, `organisation`, `date`, `outcome`, `outcome_date`, `notes`,
  `logged_by` → User. A referral is not a job: outcomes are tracked separately.

### surveys
- **Survey**: `title`†, `slug`, `kind` (baseline, endline, satisfaction, follow-ups, other),
  `intro`†, `is_active`, `open_to_learners`.
- **SurveyQuestion** → Survey: `code` (same code in baseline and endline = compared), `text`†,
  `kind` (scale 1–5 / yes-no / text / device), `is_required`.
- **SurveyResponse**: Survey × User (unique together). **SurveyAnswer** → Response, Question: `value`.

### certificates
**Certificate** → User: `kind` (`areas`; `pathway` and `academy` for those given before 31 Dec 2026), `name_on_certificate` (full name),
`name_in_armenian` (optional, Academy only), `code` (unique, `HW-XXXXX-XXXXX`),
`issued_on`, `is_revoked`. `public_name` (property) = first name, shown on the public check page.

### core
**TeamMember** (`role`†, `bio`†, `location`†, `photo`), **Resource** (`name`†, `description`†, `logo` (optional, `media/logos/`),
`category`, `url`, `phone`, `city`, `is_published`), **Vacancy** (`title`†, `description`†,
`employer`, `url`, `closes_on`, `is_published`), **Feedback** (`name`, `email` (optional), `rating`, `message`, `page`,
`is_handled`, `acknowledged_at` = automatic reply sent, `submission_key` (unique hash of the page load and the text, so a
double click is stored once)).

Third-party tables: django-axes (`AccessAttempt`, `AccessFailureLog`, `AccessLog`), sessions, auth groups and permissions.

## Deletion behaviour
Deleting a User cascades to attempts, mentor requests (and their sessions), referrals, survey
responses and answers, and certificates. Minecraft registrations/attendance rows are removed.
`facilitator`, `mentor` and `logged_by` links are set to empty.

## Migrations
30 Dec 2026: `learning 0006` to `0008` (levels; existing topics become Introductory, existing results count
as one attempt), `surveys 0002` and `0003` (device kind, required questions), `core 0002` (logo). They only add
columns and tables. Same day: `learning 0009` and `certificates 0002` add columns; `core 0003` moves the old Help categories
(training to jobs, childcare to family). 31 Dec 2026: `learning 0010` changes the values of `Track.category` to the four learning areas and adds one level; no
result, lock or certificate changes. Going back restores the five old groups only approximately.
`learning 0011` and `certificates 0003` change labels and choices only.
Migrations run automatically at container start (`Dockerfile`).
Check with `python manage.py makemigrations --check` before committing model changes.

## Personal data
See [SECURITY_AND_PRIVACY.md](SECURITY_AND_PRIVACY.md). The model never stores legal status, ID
numbers, nationality or address.
