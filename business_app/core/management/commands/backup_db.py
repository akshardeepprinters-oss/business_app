"""Create a database backup from the command line.

Examples
--------
::

    python manage.py backup_db                # honour BACKUP_EMAIL_ENABLED
    python manage.py backup_db --no-email     # skip email even if enabled
    python manage.py backup_db --email        # force email this run
    python manage.py backup_db --retention 14 # also prune files older than 14 days

The command shares its code path with the admin UI and the Celery beat
task: every entry point routes through :func:`core.backup_utils.run_backup`,
so behaviour is uniform regardless of how the backup was triggered.
"""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create a database backup (logged to BackupHistory)."

    def add_arguments(self, parser):
        email_group = parser.add_mutually_exclusive_group()
        email_group.add_argument(
            "--email",
            dest="email",
            action="store_const",
            const=True,
            help="Force-send the backup as an email attachment.",
        )
        email_group.add_argument(
            "--no-email",
            dest="email",
            action="store_const",
            const=False,
            help="Skip email even if BACKUP_EMAIL_ENABLED is True.",
        )
        parser.add_argument(
            "--retention",
            type=int,
            default=None,
            help=(
                "Also delete backup files older than N days after a successful "
                "backup. Defaults to settings.BACKUP_RETENTION_DAYS."
            ),
        )

    def handle(self, *args, **options):
        from core.backup_utils import apply_retention, run_backup
        from core.models import BackupHistory

        record = run_backup(
            trigger=BackupHistory.TRIGGER_COMMAND,
            send_email=options.get("email"),
        )
        if record.status != BackupHistory.STATUS_SUCCESS:
            self.stderr.write(self.style.ERROR(
                f"Backup FAILED: {record.error}"
            ))
            raise SystemExit(1)

        self.stdout.write(self.style.SUCCESS(
            f"Backup created: {record.filename} "
            f"({record.size_bytes:,} bytes, sha256={record.sha256[:12]}...)"
        ))
        if record.email_sent:
            self.stdout.write(f"  Emailed to: {record.email_recipients}")

        if options.get("retention") is not None or options.get("retention") == 0:
            purged = apply_retention(options.get("retention"))
            if purged:
                self.stdout.write(f"Retention sweep: removed {purged} old file(s)")
