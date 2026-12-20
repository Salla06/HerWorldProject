from django.db import migrations, models


def copy_goal_to_goals(apps, schema_editor):
    """Each existing account keeps the one goal it chose: "work" becomes "work"."""
    User = apps.get_model("accounts", "User")
    for user in User.objects.exclude(goal=""):
        user.goals = user.goal
        user.save(update_fields=["goals"])


def copy_goals_back(apps, schema_editor):
    """Undo: keep the first goal only, as the old single-choice field allowed."""
    User = apps.get_model("accounts", "User")
    for user in User.objects.exclude(goals=""):
        user.goal = user.goals.split(",")[0][:20]
        user.save(update_fields=["goal"])


class Migration(migrations.Migration):
    """One goal becomes several (owner's request, 20 Dec 2026). No answer is lost."""

    dependencies = [("accounts", "0003_pilot_application")]

    operations = [
        migrations.AddField(
            model_name="user", name="goals",
            field=models.CharField(blank=True, max_length=100, verbose_name="goals"),
        ),
        migrations.RunPython(copy_goal_to_goals, copy_goals_back),
        migrations.RemoveField(model_name="user", name="goal"),
    ]
