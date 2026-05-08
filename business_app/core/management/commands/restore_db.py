"""Restore the database from a backup file (with auto pre-restore snapshot).

Example
-------
::

    python manage.py restore_db business_app_backup_2026-05-08_03-00-00.sql.gz

The command takes a snapshot of the current DB before restoring. If the
restore fails partway through, the snapshot is automatically restored back
in. Both outcomes are logged in the BackupHistory table.
"""

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Restore the database from a backup file (with auto rollback)."

    def add_arguments(self, parser):
        parser.add_argument(
            "filename",
            type=str,
            help=(
                "Filename of the backup inside settings.BACKUP_DIR. Pass the "
                "filename only (e.g. business_app_backup_2026-05-08.sql.gz), "
                "not the absolute path."
            ),
        )
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Skip the interactive confirmation prompt.",
        )

    def handle(self, *args, **options):
        from core.backup_utils import run_restore

        filename = options["filename"]
        if not options["yes"]:
            self.stdout.write(self.style.WARNING(
                "About to restore the database from "
                f"{filename!r}. This will OVERWRITE current data."
            ))
            answer = input("Type 'yes' to continue: ").strip().lower()
            if answer != "yes":
                raise CommandError("Aborted.")

        try:
            snapshot = run_restore(filename)
        except FileNotFoundError as e:
            raise CommandError(str(e))
        except RuntimeError as e:
            # run_restore already wrote the failed status to BackupHistory.
            raise CommandError(f"Restore failed and was rolled back: {e}")

        self.stdout.write(self.style.SUCCESS(
            f"Restored from {filename}. "
            f"Pre-restore snapshot saved as {snapshot.filename}"
        ))
