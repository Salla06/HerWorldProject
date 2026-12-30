"""The baseline questionnaire becomes a compulsory part of registration: its questions must be answered."""
from django.db import migrations


def forwards(apps, schema_editor):
    apps.get_model("surveys", "SurveyQuestion").objects.filter(survey__kind="baseline").update(is_required=True)


class Migration(migrations.Migration):
    dependencies = [("surveys", "0002_device_and_required_questions")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
