"""
Mixin and decorator for automatic database backups on model changes.
"""
from functools import wraps
from core.backup_utils import create_backup
import logging

logger = logging.getLogger(__name__)

def backup_on_change(func):
    """
    Decorator to create a backup after a model save or delete operation.
    """
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            # Call the original function
            result = func(self, *args, **kwargs)
            
            # Create backup after successful operation
            try:
                backup_path = create_backup()
                logger.info(f"Backup created after {func.__name__} on {self.__class__.__name__}: {backup_path}")
            except Exception as backup_error:
                logger.error(f"Failed to create backup after {func.__name__} on {self.__class__.__name__}: {str(backup_error)}")
            
            return result
        except Exception as e:
            logger.error(f"Error in {func.__name__} on {self.__class__.__name__}: {str(e)}")
            raise
    return wrapper

class BackupMixin:
    """
    Mixin to add automatic backup functionality to Django models.
    """
    @backup_on_change
    def save(self, *args, **kwargs):
        return super().save(*args, **kwargs)
    
    @backup_on_change
    def delete(self, *args, **kwargs):
        return super().delete(*args, **kwargs)