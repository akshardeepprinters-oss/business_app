"""Admin-facing views for the database backup system.

The HTTP layer here is thin — every view delegates to
:mod:`core.backup_utils`, which is the single source of truth for what a
"backup" actually is. Adding a feature usually means changing
``backup_utils.py`` and adjusting the template; the view code rarely needs
edits.
"""

import logging
import os
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import user_passes_test
from django.http import FileResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from core.backup_utils import (
    apply_retention,
    delete_backup_file,
    list_backups,
    run_backup,
    run_restore,
)
from core.models import BackupHistory

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Admin gate
# ---------------------------------------------------------------------------
def _is_superuser(u):
    return u.is_authenticated and u.is_superuser


admin_only = user_passes_test(_is_superuser, login_url="accounts:login")


def _last_successful_backup():
    """Return the most recent successful BackupHistory row or None."""
    return (
        BackupHistory.objects
        .filter(status=BackupHistory.STATUS_SUCCESS)
        .order_by("-created_at")
        .first()
    )


# ---------------------------------------------------------------------------
# Views
# ---------------------------------------------------------------------------
def backup_management(request):
    """Admin page: list backups, show last-success age, expose actions."""
    if not request.user.is_superuser:
        return redirect("accounts:login")

    # Apply retention on every page load — cheap, and means the list never
    # shows stale files even if the Celery beat scheduler is down.
    try:
        apply_retention()
    except Exception:
        logger.exception("Retention sweep failed during backup_management")

    backups = list_backups()
    last_success = _last_successful_backup()

    # settings.BACKUP_DIR may be the empty string (env-var present but blank)
    # — show the actual resolved path the dump code will use, not a blank.
    from core.backup_utils import _backup_dir
    resolved_backup_dir = str(_backup_dir())

    return render(request, "system/backup_restore.html", {
        "backups": backups,
        "last_success": last_success,
        "backup_dir": resolved_backup_dir,
        "retention_days": getattr(settings, "BACKUP_RETENTION_DAYS", 30),
        "email_enabled": getattr(settings, "BACKUP_EMAIL_ENABLED", False),
        "email_recipients": getattr(settings, "BACKUP_EMAIL_RECIPIENTS", ""),
        "can_upload": True,
        "can_download": True,
        "can_restore": True,
        "can_delete": True,
    })


@staff_member_required
@admin_only
@require_http_methods(["POST"])
def create_backup_view(request):
    """Trigger a manual backup. POST-only."""
    record = run_backup(trigger=BackupHistory.TRIGGER_MANUAL, user=request.user)
    if record.status == BackupHistory.STATUS_SUCCESS:
        msg = f"Backup created: {record.filename} ({record.size_bytes:,} bytes)"
        if record.email_sent:
            msg += f" · emailed to {record.email_recipients}"
        messages.success(request, msg)
        return JsonResponse({
            "status": "success",
            "message": msg,
            "filename": record.filename,
            "sha256": record.sha256,
            "email_sent": record.email_sent,
        })
    messages.error(request, f"Backup failed: {record.error}")
    return JsonResponse({"status": "error", "message": record.error}, status=500)


@staff_member_required
@admin_only
@require_http_methods(["POST"])
@csrf_exempt
def upload_backup_view(request):
    """Accept an uploaded .sql or .sql.gz file into BACKUP_DIR.

    The uploaded file is NOT immediately restored — it just becomes available
    in the list. Use the Restore button to apply it.
    """
    try:
        uploaded = request.FILES["backup_file"]
    except KeyError:
        return JsonResponse({"status": "error", "message": "No file submitted"}, status=400)

    name = uploaded.name
    if not (name.endswith(".sql") or name.endswith(".sql.gz")):
        return JsonResponse({
            "status": "error",
            "message": "Only .sql or .sql.gz files are allowed.",
        }, status=400)
    if uploaded.size > 200 * 1024 * 1024:
        return JsonResponse({
            "status": "error",
            "message": "File size exceeds 200MB.",
        }, status=400)

    backup_dir = Path(settings.BACKUP_DIR)
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / name
    with open(target, "wb+") as fh:
        for chunk in uploaded.chunks():
            fh.write(chunk)

    messages.success(request, f"Uploaded {name}")
    return JsonResponse({"status": "success", "message": f"Uploaded {name}"})


@staff_member_required
@admin_only
@require_http_methods(["POST"])
def restore_backup_view(request):
    """Restore a backup file with auto pre-restore snapshot + rollback.

    Requires ``confirm=yes`` in the POST body — UI-side JS sets this, the
    server enforces it as a second guard against accidental restores.
    """
    backup_filename = request.POST.get("backup_filename")
    if not backup_filename:
        messages.error(request, "No backup file selected for restoration")
        return JsonResponse({
            "status": "error",
            "message": "No backup file selected.",
        }, status=400)

    if request.POST.get("confirm") != "yes":
        return JsonResponse({
            "status": "error",
            "message": (
                "Restore requires confirmation. Re-submit with confirm=yes "
                "from the admin UI."
            ),
        }, status=400)

    try:
        snapshot = run_restore(backup_filename, user=request.user)
    except FileNotFoundError as e:
        messages.error(request, str(e))
        return JsonResponse({"status": "error", "message": str(e)}, status=404)
    except RuntimeError as e:
        # run_restore handles rollback internally; we just surface the error.
        messages.error(request, str(e))
        return JsonResponse({"status": "error", "message": str(e)}, status=500)

    msg = (
        f"Database restored from {backup_filename}. "
        f"Pre-restore snapshot saved as {snapshot.filename}."
    )
    messages.success(request, msg)
    return JsonResponse({
        "status": "success",
        "message": msg,
        "snapshot_filename": snapshot.filename,
    })


@staff_member_required
@admin_only
@require_http_methods(["POST"])
def delete_backup_view(request):
    backup_filename = request.POST.get("backup_filename")
    if not backup_filename:
        messages.error(request, "No backup file selected for deletion")
        return JsonResponse({
            "status": "error",
            "message": "No backup file selected.",
        }, status=400)
    if delete_backup_file(backup_filename):
        messages.success(request, f"Deleted {backup_filename}")
        return JsonResponse({"status": "success", "message": f"Deleted {backup_filename}"})
    messages.error(request, f"Backup not found: {backup_filename}")
    return JsonResponse({
        "status": "error",
        "message": f"Backup not found: {backup_filename}",
    }, status=404)


@staff_member_required
@admin_only
@require_http_methods(["GET"])
def download_backup_view(request, backup_filename):
    """Stream a backup file back to the admin's browser."""
    backup_dir = Path(settings.BACKUP_DIR)
    backup_path = backup_dir / backup_filename
    # Guard against path traversal — the resolved path must remain inside
    # BACKUP_DIR.
    try:
        backup_path = backup_path.resolve()
        backup_dir.resolve()
        if backup_dir.resolve() not in backup_path.parents:
            raise PermissionError("Path traversal blocked")
    except (OSError, PermissionError):
        messages.error(request, "Invalid backup path")
        return redirect("core:backup_management")
    if not backup_path.exists():
        messages.error(request, "Backup file not found")
        return redirect("core:backup_management")
    return FileResponse(
        open(backup_path, "rb"),
        as_attachment=True,
        filename=backup_filename,
    )


# ---------------------------------------------------------------------------
# Legacy alias kept for callers that imported cleanup_old_backups directly.
# ---------------------------------------------------------------------------
def cleanup_old_backups(days=None):
    """Backwards-compatible alias for :func:`apply_retention`."""
    return apply_retention(days)


# ---------------------------------------------------------------------------
# Update Box (Dashboard Chat) API
# ---------------------------------------------------------------------------
from django.contrib.auth.decorators import login_required
from core.models import UpdateMessage


@login_required
@require_http_methods(["GET"])
def get_updates(request):
    """Return the latest 50 update messages as JSON."""
    from django.utils import timezone
    import datetime
    
    # Clear messages older than the most recent Thursday 23:59
    local_now = timezone.localtime(timezone.now())
    days_since_thursday = (local_now.weekday() - 3) % 7
    last_thursday_date = local_now.date() - datetime.timedelta(days=days_since_thursday)
    last_thursday_23_59 = timezone.make_aware(
        datetime.datetime.combine(last_thursday_date, datetime.time(23, 59)),
        timezone.get_current_timezone()
    )
    if local_now < last_thursday_23_59:
        last_thursday_23_59 -= datetime.timedelta(days=7)
        
    UpdateMessage.objects.filter(created_at__lt=last_thursday_23_59).delete()

    messages_qs = (
        UpdateMessage.objects
        .select_related('sender')
        .order_by('-created_at')[:50]
    )
    data = [
        {
            'id': msg.id,
            'sender': msg.sender.first_name or msg.sender.username,
            'sender_id': msg.sender.id,
            'is_admin': msg.sender.is_superuser,
            'message': msg.message,
            'image_url': msg.image.url if msg.image else None,
            'created_at': msg.created_at.strftime('%b %d, %I:%M %p'),
        }
        for msg in reversed(messages_qs)
    ]
    return JsonResponse({'messages': data})


@login_required
@require_http_methods(["POST"])
def send_update(request):
    """Post a new update message. Admin and staff only."""
    if not (request.user.is_superuser or request.user.groups.filter(name="Staff").exists()):
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    import json
    
    # Try to parse as JSON first (backward compatibility or text-only)
    try:
        body = json.loads(request.body)
        message_text = body.get('message', '').strip()
        image = None
    except (json.JSONDecodeError, AttributeError, ValueError):
        # Fallback to form data (used for file uploads)
        message_text = request.POST.get('message', '').strip()
        image = request.FILES.get('image')
    
    if not message_text and not image:
        return JsonResponse({'error': 'Message or image cannot be empty'}, status=400)
    
    msg = UpdateMessage.objects.create(sender=request.user, message=message_text, image=image)
    return JsonResponse({
        'success': True,
        'message': {
            'id': msg.id,
            'sender': msg.sender.first_name or msg.sender.username,
            'sender_id': msg.sender.id,
            'is_admin': msg.sender.is_superuser,
            'message': msg.message,
            'image_url': msg.image.url if msg.image else None,
            'created_at': msg.created_at.strftime('%b %d, %I:%M %p'),
        }
    })

@login_required
@require_http_methods(["POST"])
def edit_update(request, pk):
    """Edit an existing update message."""
    try:
        msg = UpdateMessage.objects.get(pk=pk)
    except UpdateMessage.DoesNotExist:
        return JsonResponse({'error': 'Message not found'}, status=404)
        
    # Only sender or admin can edit
    if msg.sender != request.user and not request.user.is_superuser:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
        
    import json
    try:
        body = json.loads(request.body)
        message_text = body.get('message', '').strip()
    except (json.JSONDecodeError, AttributeError, ValueError):
        message_text = request.POST.get('message', '').strip()
        
    if not message_text:
        return JsonResponse({'error': 'Message cannot be empty'}, status=400)
        
    msg.message = message_text
    msg.save()
    
    return JsonResponse({
        'success': True,
        'message': {
            'id': msg.id,
            'message': msg.message,
        }
    })

@login_required
@require_http_methods(["POST"])
def delete_update(request, pk):
    """Delete an update message."""
    try:
        msg = UpdateMessage.objects.get(pk=pk)
    except UpdateMessage.DoesNotExist:
        return JsonResponse({'error': 'Message not found'}, status=404)
        
    # Only sender or admin can delete
    if msg.sender != request.user and not request.user.is_superuser:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
        
    msg.delete()
    return JsonResponse({'success': True})
