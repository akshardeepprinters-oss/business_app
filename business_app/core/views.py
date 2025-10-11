from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import user_passes_test
from django.http import JsonResponse, HttpResponse, HttpResponseRedirect
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.conf import settings
from django.contrib import messages
import os
import shutil
from datetime import datetime, timedelta
from .backup_utils import create_backup, restore_backup, get_backup_list, delete_backup
import logging

logger = logging.getLogger(__name__)


def backup_management(request):
    """
    Display backup management interface for admin users.
    """
    if not request.user.is_superuser:
        return redirect('accounts:login')
    
    # Automatically clean up old backups (older than 7 days)
    cleanup_old_backups()
    
    try:
        backups = get_backup_list()
        return render(request, 'admin/backup_management.html', {
            'backups': backups,
            'can_upload': request.user.is_superuser,
            'can_download': request.user.is_superuser,
            'can_restore': request.user.is_superuser,
            'can_delete': request.user.is_superuser,
        })
    except Exception as e:
        logger.error(f"Error in backup_management: {str(e)}")
        messages.error(request, "Error loading backups")
        return render(request, 'admin/backup_management.html', {
            'backups': [],
            'can_upload': request.user.is_superuser,
            'can_download': request.user.is_superuser,
            'can_restore': request.user.is_superuser,
            'can_delete': request.user.is_superuser,
        })


@staff_member_required
@user_passes_test(lambda u: u.is_superuser)
@require_http_methods(["POST"])
@csrf_exempt
def create_backup_view(request):
    """
    Create a new backup.
    """
    try:
        backup_path = create_backup()
        messages.success(request, f'Backup created successfully: {os.path.basename(backup_path)}')
        return JsonResponse({'status': 'success', 'message': f'Backup created successfully: {os.path.basename(backup_path)}'})
    except Exception as e:
        logger.error(f"Error creating backup: {str(e)}")
        messages.error(request, f'Failed to create backup: {str(e)}')
        return JsonResponse({'status': 'error', 'message': f'Failed to create backup: {str(e)}'})


@staff_member_required
@user_passes_test(lambda u: u.is_superuser)
@require_http_methods(["POST"])
@csrf_exempt
def upload_backup_view(request):
    """
    Upload a backup file.
    """
    try:
        uploaded_file = request.FILES['backup_file']
        
        # Create backups directory if it doesn't exist
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        os.makedirs(backup_dir, exist_ok=True)
        
        # Save uploaded file
        backup_filename = f"uploaded_{uploaded_file.name}"
        backup_path = os.path.join(backup_dir, backup_filename)
        
        with open(backup_path, 'wb+') as destination:
            for chunk in uploaded_file.chunks():
                destination.write(chunk)
        
        messages.success(request, f'Backup uploaded successfully: {backup_filename}')
        return JsonResponse({'status': 'success', 'message': f'Backup uploaded successfully: {backup_filename}'})
    except Exception as e:
        logger.error(f"Error uploading backup: {str(e)}")
        messages.error(request, f'Failed to upload backup: {str(e)}')
        return JsonResponse({'status': 'error', 'message': f'Failed to upload backup: {str(e)}'})


@staff_member_required
@user_passes_test(lambda u: u.is_superuser)
@require_http_methods(["POST"])
@csrf_exempt
def restore_backup_view(request):
    """
    Restore a backup.
    """
    try:
        backup_filename = request.POST.get('backup_filename')
        if backup_filename:
            backup_dir = os.path.join(settings.BASE_DIR, 'backups')
            backup_path = os.path.join(backup_dir, backup_filename)
            restore_backup(backup_path)
            messages.success(request, f'Backup restored successfully from: {backup_filename}')
            return JsonResponse({'status': 'success', 'message': f'Backup restored successfully from: {backup_filename}'})
        else:
            messages.error(request, 'No backup file selected for restoration')
            return JsonResponse({'status': 'error', 'message': 'No backup file selected for restoration'})
    except Exception as e:
        logger.error(f"Error restoring backup: {str(e)}")
        messages.error(request, f'Failed to restore backup: {str(e)}')
        return JsonResponse({'status': 'error', 'message': f'Failed to restore backup: {str(e)}'})


@staff_member_required
@user_passes_test(lambda u: u.is_superuser)
@require_http_methods(["POST"])
@csrf_exempt
def delete_backup_view(request):
    """
    Delete a backup.
    """
    try:
        backup_filename = request.POST.get('backup_filename')
        if backup_filename:
            if delete_backup(backup_filename):
                messages.success(request, f'Backup deleted successfully: {backup_filename}')
                return JsonResponse({'status': 'success', 'message': f'Backup deleted successfully: {backup_filename}'})
            else:
                messages.error(request, f'Failed to delete backup: {backup_filename}')
                return JsonResponse({'status': 'error', 'message': f'Failed to delete backup: {backup_filename}'})
        else:
            messages.error(request, 'No backup file selected for deletion')
            return JsonResponse({'status': 'error', 'message': 'No backup file selected for deletion'})
    except Exception as e:
        logger.error(f"Error deleting backup: {str(e)}")
        messages.error(request, f'Failed to delete backup: {str(e)}')
        return JsonResponse({'status': 'error', 'message': f'Failed to delete backup: {str(e)}'})


@staff_member_required
@user_passes_test(lambda u: u.is_superuser)
@require_http_methods(["GET"])
def download_backup_view(request, backup_filename):
    """
    Download a backup file.
    """
    try:
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        backup_path = os.path.join(backup_dir, backup_filename)
        
        if not os.path.exists(backup_path):
            messages.error(request, 'Backup file not found')
            return redirect('core:backup_management')
        
        with open(backup_path, 'rb') as backup_file:
            response = HttpResponse(backup_file.read(), content_type='application/octet-stream')
            response['Content-Disposition'] = f'attachment; filename="{backup_filename}"'
            return response
    except Exception as e:
        logger.error(f"Error downloading backup: {str(e)}")
        messages.error(request, f'Failed to download backup: {str(e)}')
        return redirect('core:backup_management')


def cleanup_old_backups(days=7):
    """
    Delete backup files older than specified number of days.
    """
    try:
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Get the backups directory
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        
        if not os.path.exists(backup_dir):
            return 0  # No backups deleted
            
        deleted_count = 0
        
        # Find all backup files
        for filename in os.listdir(backup_dir):
            if filename.startswith('backup_') and filename.endswith('.db'):
                try:
                    # Extract timestamp from filename
                    # Filename format: backup_YYYYMMDD_HHMMSS.db
                    timestamp_str = filename.replace('backup_', '').replace('.db', '')
                    file_date = datetime.strptime(timestamp_str, '%Y%m%d_%H%M%S')
                    
                    # Delete if older than cutoff date
                    if file_date < cutoff_date:
                        file_path = os.path.join(backup_dir, filename)
                        os.remove(file_path)
                        logger.info(f'Deleted old backup: {filename}')
                        deleted_count += 1
                except ValueError:
                    # Skip files that don't match the expected format
                    continue
                    
        return deleted_count
    except Exception as e:
        logger.error(f"Error cleaning up old backups: {str(e)}")
        return 0
