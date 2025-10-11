from django.core.management.base import BaseCommand
from django.conf import settings
import os
import glob
from datetime import datetime, timedelta

class Command(BaseCommand):
    help = 'Delete backup files older than one week'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Delete backups older than specified number of days (default: 7)',
        )

    def handle(self, *args, **options):
        days = options['days']
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Get the backups directory
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        
        if not os.path.exists(backup_dir):
            self.stdout.write('Backups directory does not exist')
            return
            
        # Find all backup files
        backup_pattern = os.path.join(backup_dir, 'backup_*.db')
        backup_files = glob.glob(backup_pattern)
        
        deleted_count = 0
        
        for backup_file in backup_files:
            # Extract timestamp from filename
            # Filename format: backup_YYYYMMDD_HHMMSS.db
            filename = os.path.basename(backup_file)
            try:
                timestamp_str = filename.replace('backup_', '').replace('.db', '')
                file_date = datetime.strptime(timestamp_str, '%Y%m%d_%H%M%S')
                
                # Delete if older than cutoff date
                if file_date < cutoff_date:
                    os.remove(backup_file)
                    self.stdout.write(f'Deleted old backup: {filename}')
                    deleted_count += 1
            except ValueError:
                # Skip files that don't match the expected format
                self.stdout.write(f'Skipping file with unexpected format: {filename}')
                continue
                
        self.stdout.write(
            f'Successfully deleted {deleted_count} backup files older than {days} days'
        )