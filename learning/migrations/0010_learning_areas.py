"""Move the topics from the five pathways of 25 Dec 2026 to the curriculum's four learning areas.

Only the grouping changes: results, locks and certificates do not depend on it.
"""
from django.db import migrations, models

AREAS = {"everyday": "practical", "digital": "practical", "career": "economic",
         "entrepreneurship": "economic", "personal": "empowerment"}
# "Everyday life" held topics that now belong to three different areas.
EXCEPTIONS = {"a-day-in-herworld": "social", "womens-rights": "empowerment"}


def forwards(apps, schema_editor):
    Track = apps.get_model("learning", "Track")
    for slug, area in EXCEPTIONS.items():
        Track.objects.filter(slug=slug, category="everyday").update(category=area)
    for old, new in AREAS.items():
        Track.objects.filter(category=old).update(category=new)
    # Pass mark of the curriculum's beginner courses: 6 of 8.
    apps.get_model("learning", "Level").objects.get_or_create(code="beginner-quiz", defaults={
        "order": 3, "pass_percent": 75, "open_to_visitors": True, "name": "Սկսնակների դասընթացի թեստ",
        "name_en": "Beginner course quiz", "name_ru": "Тест начального курса", "name_hy": "Սկսնակների դասընթացի թեստ"})


def backwards(apps, schema_editor):
    """Close to the old grouping: small business and digital topics are not told apart again."""
    Track = apps.get_model("learning", "Track")
    Track.objects.filter(slug="digital-confidence").update(category="digital")
    Track.objects.filter(slug__in=EXCEPTIONS).update(category="everyday")
    for new, old in {"practical": "everyday", "social": "everyday", "economic": "career",
                     "empowerment": "personal"}.items():
        Track.objects.filter(category=new).update(category=old)


class Migration(migrations.Migration):
    dependencies = [("learning", "0009_track_counts_for_academy")]
    operations = [
        migrations.AlterField(
            model_name="track", name="category",
            field=models.CharField(
                choices=[("practical", "Practical Integration"), ("social", "Social Integration"),
                         ("economic", "Economic Integration"), ("empowerment", "Personal Empowerment")],
                help_text="Groups the topics on the home page, the Learn page and a learner's Home. An area shows up "
                          "once it has a published topic.",
                max_length=20, verbose_name="learning area"),
        ),
        migrations.RunPython(forwards, backwards),
    ]
