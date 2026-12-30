import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("learning", "0007_starter_levels")]
    operations = [
        migrations.AlterField(
            model_name="track", name="level",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="tracks",
                                    to="learning.level", verbose_name="level"),
        ),
    ]
