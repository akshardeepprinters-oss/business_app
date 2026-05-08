"""Celery tasks for the core app.

The scheduled backup runs nightly via Celery beat (see
``CELERY_BEAT_SCHEDULE`` in ``core/settings.py``). It calls the same
``run_backup`` entry point as the admin UI and the management command, so
the trigger label is the only thing that differs across paths.
"""
import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="core.run_scheduled_backup")
def run_scheduled_backup():
    """Nightly DB dump + email + retention sweep.

    Returns a small dict so Celery's result backend has something useful
    (filename + status + bytes + retention count).
    """
    # Imported lazily — Celery autodiscovery imports this file at startup,
    # well before Django apps are ready.
    from core.backup_utils import apply_retention, run_backup
    from core.models import BackupHistory

    record = run_backup(trigger=BackupHistory.TRIGGER_SCHEDULED)
    purged = apply_retention()
    return {
        "filename": record.filename,
        "status": record.status,
        "size_bytes": record.size_bytes,
        "email_sent": record.email_sent,
        "purged_files": purged,
        "error": record.error or None,
    }
