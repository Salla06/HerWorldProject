from django.db import migrations, models

# The topics that existed when pathways were introduced. Any other topic starts in "everyday"
# and can be moved in the admin.
CATEGORIES = {"digital-confidence": "digital", "job-interview": "career"}


def set_categories(apps, schema_editor):
    Track = apps.get_model("learning", "Track")
    for slug, category in CATEGORIES.items():
        Track.objects.filter(slug=slug).update(category=category)


class Migration(migrations.Migration):

    dependencies = [
        ("learning", "0004_scene_pictures"),
    ]

    operations = [
        migrations.AddField(
            model_name="track",
            name="category",
            field=models.CharField(
                choices=[
                    ("everyday", "Everyday life"),
                    ("digital", "Digital skills"),
                    ("career", "Career development"),
                    ("entrepreneurship", "Entrepreneurship"),
                    ("personal", "Personal development"),
                ],
                default="everyday",
                help_text="Groups the topics on the home page, the Learn page and a learner's Home. A pathway shows up "
                          "once it has a published topic.",
                max_length=20,
                verbose_name="learning pathway",
            ),
            preserve_default=False,
        ),
        migrations.RunPython(set_categories, migrations.RunPython.noop),
    ]
