"""Database backup and restore primitives.

The module is built around three concerns kept deliberately separate:

* :func:`run_backup` — produces a ``.sql.gz`` dump of the configured database,
  records the attempt in :class:`core.models.BackupHistory` (success or
  failure), optionally emails the dump, and returns the history row.
* :func:`run_restore` — takes a pre-restore snapshot, attempts the restore,
  rolls the snapshot back if the restore fails, and records the outcome.
* helpers for listing/deleting backup files and applying retention.

Storage location is ``settings.BACKUP_DIR`` (env-driven via ``BACKUP_DIR``).
Email delivery is gated behind ``settings.BACKUP_EMAIL_ENABLED`` and addressed
to ``settings.BACKUP_EMAIL_RECIPIENTS``.

The previous implementation hardcoded ``/home/akshardeepprinters/backups/``,
ran ``pg_dump`` on every model save via ``BackupMixin``, and had no rollback
on failed restores. All three are fixed here.
"""

from __future__ import annotations

import gzip
import hashlib
import logging
import os
import shutil
import sqlite3
import subprocess
from dataclasses import dataclass
# Stdlib timezone is imported under an alias so it doesn't collide with
# django.utils.timezone below. We need stdlib's `timezone.utc` for
# datetime.fromtimestamp(..., tz=...) in list_backups; Django's was removed
# in Django 5.
from datetime import datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from typing import Iterable, Optional

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import connections
from django.utils import timezone

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _backup_dir() -> Path:
    """Return ``settings.BACKUP_DIR`` as a Path, creating it if missing."""
    raw = getattr(settings, "BACKUP_DIR", None) or str(settings.BASE_DIR / "backups")
    path = Path(raw)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _is_postgres() -> bool:
    return "postgresql" in settings.DATABASES["default"]["ENGINE"]


def _timestamp() -> str:
    return timezone.now().strftime("%Y-%m-%d_%H-%M-%S")


def _sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class _DumpResult:
    path: Path
    size_bytes: int
    sha256: str


# ---------------------------------------------------------------------------
# Low-level dump/restore (no DB writes, no email)
# ---------------------------------------------------------------------------
def _dump_postgres(target: Path) -> None:
    """Pipe ``pg_dump`` straight into a gzip-compressed file."""
    db = settings.DATABASES["default"]
    url = (
        f"postgresql://{db['USER']}:{db['PASSWORD']}"
        f"@{db['HOST']}:{db['PORT']}/{db['NAME']}"
    )
    # Stream pg_dump into gzip rather than buffering the whole dump in memory.
    with gzip.open(target, "wb") as gz:
        proc = subprocess.Popen(
            ["pg_dump", f"--dbname={url}", "--no-password"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert proc.stdout is not None
        shutil.copyfileobj(proc.stdout, gz)
        _, stderr = proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(
                f"pg_dump exited {proc.returncode}: {stderr.decode(errors='replace').strip()}"
            )


def _dump_sqlite(target: Path) -> None:
    """SQL-text dump of the SQLite database, gzipped on the fly."""
    db_path = settings.DATABASES["default"]["NAME"]
    conn = sqlite3.connect(db_path)
    try:
        with gzip.open(target, "wt", encoding="utf-8") as gz:
            for line in conn.iterdump():
                gz.write(f"{line}\n")
    finally:
        conn.close()


def _do_dump(filename_prefix: str) -> _DumpResult:
    """Run the appropriate dumper and return file metadata."""
    target = _backup_dir() / f"{filename_prefix}_{_timestamp()}.sql.gz"
    if _is_postgres():
        _dump_postgres(target)
    else:
        _dump_sqlite(target)
    if not target.exists() or target.stat().st_size == 0:
        raise RuntimeError(f"Backup file is missing or empty: {target}")
    return _DumpResult(
        path=target,
        size_bytes=target.stat().st_size,
        sha256=_sha256_of(target),
    )


def _restore_postgres(source: Path) -> None:
    """Stream a (possibly gzipped) dump into ``psql --single-transaction``."""
    db = settings.DATABASES["default"]
    url = (
        f"postgresql://{db['USER']}:{db['PASSWORD']}"
        f"@{db['HOST']}:{db['PORT']}/{db['NAME']}"
    )
    opener = gzip.open if source.suffix == ".gz" else open
    with opener(source, "rb") as fh:
        proc = subprocess.run(
            ["psql", f"--dbname={url}", "--no-password", "--single-transaction"],
            stdin=fh,
            capture_output=True,
        )
    if proc.returncode != 0:
        raise RuntimeError(
            f"psql restore exited {proc.returncode}: "
            f"{proc.stderr.decode(errors='replace').strip()[:2000]}"
        )


def _restore_sqlite(source: Path) -> None:
    """Apply a SQL dump to the SQLite database. Drops tables first so the
    dump's CREATE TABLE statements don't collide."""
    db_path = settings.DATABASES["default"]["NAME"]
    opener = gzip.open if source.suffix == ".gz" else open
    with opener(source, "rt", encoding="utf-8") as fh:
        sql = fh.read()
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        # Drop user tables so the dump's CREATEs apply cleanly.
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        for (table_name,) in cursor.fetchall():
            cursor.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        cursor.executescript(sql)
        conn.commit()
    finally:
        conn.close()


def _do_restore(source: Path) -> None:
    if _is_postgres():
        _restore_postgres(source)
    else:
        _restore_sqlite(source)


# ---------------------------------------------------------------------------
# Email delivery
# ---------------------------------------------------------------------------
def _email_recipients() -> list[str]:
    raw = getattr(settings, "BACKUP_EMAIL_RECIPIENTS", "") or ""
    if isinstance(raw, str):
        return [r.strip() for r in raw.split(",") if r.strip()]
    return [str(r) for r in raw if str(r).strip()]


def _email_backup(path: Path, recipients: Iterable[str]) -> None:
    """Send the backup as an attachment. Skips silently if no SMTP config."""
    recipients = list(recipients)
    if not recipients:
        return
    from_email = getattr(settings, "DEFAULT_FROM_EMAIL", None) or settings.EMAIL_HOST_USER or "backups@localhost"
    msg = EmailMessage(
        subject=f"[business_app] Database backup {path.name}",
        body=(
            "Automated database backup attached.\n\n"
            f"Generated at: {timezone.now().isoformat()}\n"
            f"File: {path.name}\n"
            f"Size: {path.stat().st_size:,} bytes\n"
        ),
        from_email=from_email,
        to=recipients,
    )
    msg.attach_file(str(path))
    msg.send(fail_silently=False)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def run_backup(*, trigger: str, user=None, send_email: Optional[bool] = None,
               filename_prefix: str = "business_app_backup"):
    """Create a backup and record it in BackupHistory.

    Returns the BackupHistory row (whether success or failure). Never raises
    for normal failure modes — callers should inspect ``result.status``.

    Parameters
    ----------
    trigger:
        One of ``BackupHistory.TRIGGER_*``. Identifies *why* the backup ran.
    user:
        The admin who triggered it, when applicable.
    send_email:
        When ``None``, defers to ``settings.BACKUP_EMAIL_ENABLED``. When
        ``False``, never email even if enabled (used by pre-restore snapshots).
    """
    # Imported lazily so this module can be imported during migrations
    # without the model existing yet.
    from core.models import BackupHistory

    record = BackupHistory(trigger=trigger, created_by=user)
    try:
        result = _do_dump(filename_prefix)
        record.filename = result.path.name
        record.path = str(result.path)
        record.size_bytes = result.size_bytes
        record.sha256 = result.sha256
        record.status = BackupHistory.STATUS_SUCCESS
        record.save()
        logger.info("Backup %s OK (%d bytes, sha256=%s, trigger=%s)",
                    record.filename, record.size_bytes, record.sha256[:12], trigger)
    except Exception as e:  # noqa: BLE001
        logger.exception("Backup failed (trigger=%s)", trigger)
        record.status = BackupHistory.STATUS_FAILED
        record.error = str(e)[:4000]
        # Still need a unique filename to satisfy the unique=True constraint.
        record.filename = f"FAILED_{_timestamp()}_{trigger}"
        record.save()
        return record

    # Email delivery — only on success, never for pre-restore snapshots.
    should_email = (
        getattr(settings, "BACKUP_EMAIL_ENABLED", False)
        if send_email is None else bool(send_email)
    )
    if should_email and trigger != BackupHistory.TRIGGER_PRE_RESTORE:
        recipients = _email_recipients()
        if recipients:
            try:
                _email_backup(Path(record.path), recipients)
                record.email_sent = True
                record.email_recipients = ", ".join(recipients)
                record.save(update_fields=["email_sent", "email_recipients"])
                logger.info("Emailed backup %s to %s", record.filename, recipients)
            except Exception as e:  # noqa: BLE001
                # Don't fail the whole backup if email blows up — the file is
                # already on disk. Just log and surface it on the record.
                logger.exception("Failed to email backup %s", record.filename)
                record.error = (record.error + "\n" if record.error else "") + f"email: {e}"[:4000]
                record.save(update_fields=["error"])

    return record


def run_restore(filename: str, *, user=None):
    """Restore a backup file with auto-rollback on failure.

    1. Take a pre-restore snapshot of the current DB.
    2. Close all Django connections.
    3. Try to restore the requested backup.
    4. If it fails, restore the snapshot and re-raise.

    Returns the BackupHistory row representing the snapshot that was taken
    (its ``status`` will be ``"restored"`` on success or ``"failed"`` if the
    rollback also fired).
    """
    from core.models import BackupHistory

    backup_path = _backup_dir() / filename
    if not backup_path.exists():
        raise FileNotFoundError(f"Backup file not found: {backup_path}")

    # Locate the BackupHistory row this file came from, if any. It's not
    # required — uploaded backups won't have one.
    source_record = BackupHistory.objects.filter(filename=filename).first()

    # 1. Pre-restore snapshot (no email — that'd defeat the rollback path).
    snapshot = run_backup(
        trigger=BackupHistory.TRIGGER_PRE_RESTORE,
        user=user,
        send_email=False,
        filename_prefix="pre_restore_snapshot",
    )
    if snapshot.status != BackupHistory.STATUS_SUCCESS:
        raise RuntimeError(
            "Aborting restore — pre-restore snapshot failed: "
            f"{snapshot.error}"
        )
    snapshot.restore_of = source_record
    snapshot.save(update_fields=["restore_of"])

    # 2. Close pooled DB connections so the restore is a clean session.
    for conn in connections.all():
        conn.close()

    # 3. Run the restore.
    try:
        _do_restore(backup_path)
    except Exception as restore_error:  # noqa: BLE001
        logger.exception("Restore FAILED — rolling back to snapshot %s",
                         snapshot.filename)
        # 4. Roll back to the snapshot.
        try:
            for conn in connections.all():
                conn.close()
            _do_restore(Path(snapshot.path))
            snapshot.status = BackupHistory.STATUS_FAILED
            snapshot.error = (
                f"Restore of {filename} failed: {restore_error}. "
                "Rolled back to this snapshot successfully."
            )[:4000]
            snapshot.save(update_fields=["status", "error"])
            raise RuntimeError(
                f"Restore failed and was rolled back. Error: {restore_error}"
            ) from restore_error
        except Exception as rollback_error:  # noqa: BLE001
            snapshot.status = BackupHistory.STATUS_FAILED
            snapshot.error = (
                f"Restore of {filename} failed: {restore_error}. "
                f"Rollback ALSO failed: {rollback_error}. "
                f"Manual intervention required — snapshot file: {snapshot.path}"
            )[:4000]
            snapshot.save(update_fields=["status", "error"])
            logger.critical("Restore AND rollback both failed. "
                            "Snapshot file at %s", snapshot.path)
            raise

    # 5. Restore succeeded.
    snapshot.status = BackupHistory.STATUS_RESTORED
    snapshot.save(update_fields=["status"])
    return snapshot


# ---------------------------------------------------------------------------
# Listing / cleanup
# ---------------------------------------------------------------------------
def list_backups():
    """Return BackupHistory rows joined with on-disk file existence."""
    from core.models import BackupHistory
    rows = list(BackupHistory.objects.all().order_by("-created_at"))
    # Surface any orphan files (e.g. uploaded backups not yet recorded) as
    # synthetic rows so the admin UI can still operate on them.
    seen = {r.filename for r in rows}
    for f in sorted(_backup_dir().iterdir(), reverse=True):
        if f.is_file() and f.name not in seen and f.suffix in {".gz", ".sql"}:
            stat = f.stat()
            rows.append(BackupHistory(
                filename=f.name,
                path=str(f),
                size_bytes=stat.st_size,
                trigger=BackupHistory.TRIGGER_MANUAL,
                status=BackupHistory.STATUS_SUCCESS,
                created_at=datetime.fromtimestamp(stat.st_mtime, tz=dt_timezone.utc),
            ))
    return rows


def delete_backup_file(filename: str) -> bool:
    """Delete the on-disk file AND mark the BackupHistory row as removed.

    Returns True if anything was actually removed.
    """
    from core.models import BackupHistory
    path = _backup_dir() / filename
    removed = False
    if path.exists():
        path.unlink()
        removed = True
    # Soft-delete the history row by leaving it in place but clearing path —
    # we want the audit trail to survive.
    BackupHistory.objects.filter(filename=filename).update(path="")
    return removed


def apply_retention(retention_days: Optional[int] = None) -> int:
    """Delete on-disk backups older than ``retention_days``.

    Returns the count of files removed. ``retention_days=None`` defers to
    ``settings.BACKUP_RETENTION_DAYS`` (default 30). The associated
    BackupHistory rows are kept — only the on-disk files are pruned.
    """
    if retention_days is None:
        retention_days = int(getattr(settings, "BACKUP_RETENTION_DAYS", 30))
    if retention_days <= 0:
        return 0  # Disabled

    cutoff_ts = (timezone.now() - timedelta(days=retention_days)).timestamp()
    removed = 0
    for f in _backup_dir().iterdir():
        if not f.is_file() or f.suffix not in {".gz", ".sql"}:
            continue
        if f.stat().st_mtime < cutoff_ts:
            try:
                f.unlink()
                removed += 1
            except OSError as e:
                logger.warning("Could not delete old backup %s: %s", f, e)
    if removed:
        logger.info("Retention sweep removed %d backup file(s) older than %d days",
                    removed, retention_days)
    return removed


# ---------------------------------------------------------------------------
# Backwards-compatible thin shims
# ---------------------------------------------------------------------------
# Older callers (templates, third-party scripts) used the simpler API. Keep
# the names alive but route them through the new functions so behaviour stays
# uniform.
def create_backup():
    record = run_backup(trigger="manual")
    if record.status != "success":
        raise RuntimeError(record.error or "Backup failed")
    return record.path


def restore_backup(backup_path):
    """Legacy entry point — accepts an absolute path or just a filename."""
    name = os.path.basename(backup_path)
    return run_restore(name)


def get_backup_list():
    """Legacy admin-UI shape: list of dicts with filename/created/size."""
    out = []
    for row in list_backups():
        out.append({
            "filename": row.filename,
            "path": row.path,
            "size": row.size_bytes,
            "created": row.created_at,
            "modified": row.created_at,
            "status": row.status,
            "trigger": row.trigger,
            "email_sent": row.email_sent,
        })
    return out


def delete_backup(filename):
    return delete_backup_file(filename)
