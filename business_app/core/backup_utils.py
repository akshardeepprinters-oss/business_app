"""
Backup utility functions for the business app.
"""
import os
import shutil
import sqlite3
from datetime import datetime
from django.conf import settings
from django.core.management import execute_from_command_line
from django.db import connections
from django.core.management.base import BaseCommand
import logging

logger = logging.getLogger(__name__)

def create_backup():
    """
    Create a backup of the database file.
    Returns the path to the backup file.
    """
    try:
        # Get the database file path
        db_path = settings.DATABASES['default']['NAME']
        
        # Create backups directory if it doesn't exist
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        os.makedirs(backup_dir, exist_ok=True)
        
        # Create backup filename with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"backup_{timestamp}.db"
        backup_path = os.path.join(backup_dir, backup_filename)
        
        # Copy the database file
        shutil.copy2(db_path, backup_path)
        
        logger.info(f"Database backup created: {backup_path}")
        return backup_path
    except Exception as e:
        logger.error(f"Failed to create backup: {str(e)}")
        raise

def restore_backup(backup_path):
    """
    Restore database from a backup file.
    """
    try:
        # Get the database file path
        db_path = settings.DATABASES['default']['NAME']
        
        # Check if backup file exists
        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"Backup file not found: {backup_path}")
        
        # Create a backup of current database before restoring
        current_backup = create_backup()
        logger.info(f"Current database backed up to: {current_backup}")
        
        # Close all database connections
        for conn in connections.all():
            conn.close()
        
        # Copy the backup file to database location
        shutil.copy2(backup_path, db_path)
        
        logger.info(f"Database restored from: {backup_path}")
        return True
    except Exception as e:
        logger.error(f"Failed to restore backup: {str(e)}")
        raise

def get_backup_list():
    """
    Get a list of all available backups.
    Returns a list of dictionaries with backup info.
    """
    backup_dir = os.path.join(settings.BASE_DIR, 'backups')
    
    if not os.path.exists(backup_dir):
        return []
    
    backups = []
    for filename in os.listdir(backup_dir):
        if filename.endswith('.db'):
            file_path = os.path.join(backup_dir, filename)
            stat = os.stat(file_path)
            backups.append({
                'filename': filename,
                'path': file_path,
                'size': stat.st_size,
                'created': datetime.fromtimestamp(stat.st_ctime),
                'modified': datetime.fromtimestamp(stat.st_mtime),
            })
    
    # Sort by creation date (newest first)
    backups.sort(key=lambda x: x['created'], reverse=True)
    return backups

def delete_backup(backup_filename):
    """
    Delete a specific backup file.
    """
    backup_dir = os.path.join(settings.BASE_DIR, 'backups')
    backup_path = os.path.join(backup_dir, backup_filename)
    
    if os.path.exists(backup_path):
        os.remove(backup_path)
        return True
    return False