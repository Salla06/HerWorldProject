"""Create the two starting levels, put every existing topic in the introductory one (nothing becomes
locked), and mark quizzes already finished with a sufficient score as passed."""
from django.db import migrations

LEVELS = [
    ("introductory", 1, 60, True, "Introductory", "Начальный", "Սկսնակ"),
    ("advanced", 2, 90, False, "Advanced", "Продвинутый", "Առաջադեմ"),
]


def forwards(apps, schema_editor):
    Level = apps.get_model("learning", "Level")
    for code, order, percent, is_open, en, ru, hy in LEVELS:
        Level.objects.get_or_create(code=code, defaults={
            "order": order, "pass_percent": percent, "open_to_visitors": is_open,
            "name": hy, "name_en": en, "name_ru": ru, "name_hy": hy})
    introductory = Level.objects.get(code="introductory")
    apps.get_model("learning", "Track").objects.filter(level=None).update(level=introductory)
    Attempt = apps.get_model("learning", "Attempt")
    for a in Attempt.objects.filter(activity__kind__in=["quiz", "scenario"], completed_at__isnull=False):
        a.tries = max(a.tries, 1)  # earlier retakes were not counted
        if a.activity.kind == "quiz" and a.total and a.score * 100 >= introductory.pass_percent * a.total:
            a.passed_at = a.completed_at
        a.save(update_fields=["tries", "passed_at"])


class Migration(migrations.Migration):
    dependencies = [("learning", "0006_levels_and_unlocking")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
