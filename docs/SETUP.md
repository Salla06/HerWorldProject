# Local setup

## Requirements
- Python 3.12 or newer (the production image uses 3.13).
- Optional, for certificate PDFs: WeasyPrint's system libraries (Pango). On Windows install GTK as
  described at https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#windows.
- Optional, to add new interface text: GNU gettext (`makemessages`).

## Install and run
```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate              # creates db.sqlite3
python manage.py seed_content         # starter content + prints the pilot invite code
python manage.py createsuperuser      # your team account
python manage.py runserver
```
Site: http://localhost:8000 · Admin: http://localhost:8000/admin/ · Dashboard: http://localhost:8000/team/dashboard/

No environment variables are needed locally: `DEBUG` is on, SQLite is used, emails are printed in
the terminal. See `.env.example` for production variables.

## Tests
```bash
python manage.py test                 # 31 tests
python manage.py check
python manage.py makemigrations --check --dry-run
```
Tests live in `core/tests.py` (participant journey, dashboard, export) and `accounts/tests.py`
(admin permissions, login lockout) and `surveys/tests.py` (survey answers for the team).

## Translations
1. Wrap new text in `{% translate %}` / `gettext`.
2. `python manage.py makemessages -l hy -l ru`
3. Add the Russian and Armenian text to `scripts/ui_translations.py`.
4. `python scripts/apply_translations.py` (writes and compiles the `.po`/`.mo` files).

## Troubleshooting
- **Certificate PDF error locally:** WeasyPrint libraries missing (see above). Everything else works.
- **"Too many attempts" while testing:** wait an hour or run `python manage.py axes_reset`.
- **`Missing staticfiles manifest entry` with `DJANGO_DEBUG=false`:** run `python manage.py collectstatic` first.
- **Admin shows English while the site is in Armenian:** expected; the team area is English-only.
