"""Write scripts/ui_translations.py into the .po files and compile them to .mo.

    python scripts/apply_translations.py

Run `python manage.py makemessages -l hy -l ru` first if you added new text to templates.
Needs only Python (uses the polib package from requirements.txt), so it also works on Windows.
"""
import sys
from pathlib import Path

import polib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from ui_translations import PLURALS, UI  # noqa: E402

LANGS = {"ru": 0, "hy": 1}
HEADERS = {
    "ru": "nplurals=3; plural=(n%10==1 && n%100!=11 ? 0 : n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20) ? 1 : 2);",
    "hy": "nplurals=2; plural=(n != 1);",
}

for lang, idx in LANGS.items():
    path = ROOT / "locale" / lang / "LC_MESSAGES" / "django.po"
    po = polib.pofile(str(path))
    po.metadata["Plural-Forms"] = HEADERS[lang]
    po.metadata["Language"] = lang
    po.metadata["Content-Type"] = "text/plain; charset=UTF-8"
    done = 0
    for entry in po:
        forms = PLURALS.get((entry.msgid, entry.msgid_plural)) if entry.msgid_plural else None
        if forms:
            entry.msgstr_plural = {i: s for i, s in enumerate(forms[idx])}
            done += 1
        elif not entry.msgid_plural and entry.msgid in UI:
            entry.msgstr = UI[entry.msgid][idx]
            done += 1
        else:
            # Not in the dictionaries: keep it in English. makemessages fills new strings with
            # "fuzzy" guesses from similar ones (e.g. "Check what you learned" -> "Check your email"),
            # which must never go live, so clear them instead of just dropping the flag.
            entry.msgstr = ""
            if entry.msgstr_plural:
                entry.msgstr_plural = {i: "" for i in entry.msgstr_plural}
        if "fuzzy" in entry.flags:
            entry.flags.remove("fuzzy")
    po.save(str(path))
    po.save_as_mofile(str(path.with_suffix(".mo")))
    print(f"{lang}: {done} strings translated, {len(po) - done} left in English (mostly team/admin text)")
