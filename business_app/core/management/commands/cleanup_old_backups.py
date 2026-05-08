"""Apply the retention policy to on-disk backup files.

::

    python manage.py cleanup_old_backups            # use BACKUP_RETENTION_DAYS
    python manage.py cleanup_old_backups --days 14
"""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Delete backup files older than --days (defaults to BACKUP_RETENTION_DAYS)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=None,
            help="Override settings.BACKUP_RETENTION_DAYS for this run.",
        )

    def handle(self, *args, **options):
        from core.backup_utils import apply_retention

        removed = apply_retention(options.get("days"))
        self.stdout.write(self.style.SUCCESS(
            f"Removed {removed} backup file(s)."
        ))
