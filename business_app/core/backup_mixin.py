"""Legacy BackupMixin — kept as a no-op for backward compatibility.

The old implementation triggered a full ``pg_dump``/sqlite dump on EVERY
``.save()`` and ``.delete()`` of every model that inherited it. With dozens
of models inheriting it (Job, Payment, CustomerProfile, Profile, User,
DeletedUser, DeletedJob, Stock, StockUsage, PaymentJob, …), a single page
load that touched ten records produced ten full database dumps — measurable
in seconds per request and gigabytes per day of disk churn.

The mixin is now an empty class. Backups are produced by:

* the on-demand admin UI under ``/core/backup/``
* the ``manage.py backup`` management command
* the Celery beat task ``core.tasks.run_scheduled_backup``

The class is preserved (rather than deleted) because existing model migrations
declare ``bases=(core.backup_mixin.BackupMixin, models.Model)`` and removing
the import would break ``manage.py migrate`` on existing databases.
"""

import logging
import warnings

logger = logging.getLogger(__name__)


class BackupMixin:
    """No-op mixin retained for migration compatibility.

    New code should NOT inherit from this. Triggering a full database dump on
    every model write is a footgun — use the scheduled task or the admin UI.
    """

    # Intentionally empty. Do NOT override save()/delete() here.
    pass


def backup_on_change(func):
    """Deprecated decorator — now a passthrough that logs a warning once."""
    warnings.warn(
        "core.backup_mixin.backup_on_change is deprecated and is now a no-op. "
        "Use the scheduled backup task or the admin UI instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    return func
