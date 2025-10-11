from django.core.management.base import BaseCommand
from core.backup_utils import create_backup
import os

class Command(BaseCommand):
    help = 'Test the backup functionality'

    def handle(self, *args, **options):
        try:
            backup_path = create_backup()
            self.stdout.write(
                self.style.SUCCESS(f'Successfully created backup: {backup_path}')
            )
            
            # List all backup files
            backup_dir = os.path.join(os.getcwd(), 'backups')
            if os.path.exists(backup_dir):
                backup_files = os.listdir(backup_dir)
                self.stdout.write(f'Current backups ({len(backup_files)} files):')
                for backup_file in sorted(backup_files, reverse=True):
                    self.stdout.write(f'  - {backup_file}')
            else:
                self.stdout.write('No backups directory found')
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error creating backup: {str(e)}')
            )