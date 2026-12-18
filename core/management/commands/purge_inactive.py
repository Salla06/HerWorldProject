"""Delete learner accounts with no login for 2 years (promised in the privacy notice).

Run it regularly, e.g. once a month:   python manage.py purge_inactive
Add --dry-run to see how many accounts would be deleted without deleting them.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from accounts.models import User


class Command(BaseCommand):
    help = "Delete learner accounts inactive for more than 2 years."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, dry_run=False, **options):
        limit = timezone.now() - timedelta(days=730)
        qs = User.objects.filter(role=User.Role.LEARNER, is_staff=False).filter(
            Q(last_login__lt=limit) | Q(last_login__isnull=True, date_joined__lt=limit))
        n = qs.count()
        if not dry_run:
            qs.delete()
        self.stdout.write(f"{'Would delete' if dry_run else 'Deleted'} {n} inactive account(s).")
