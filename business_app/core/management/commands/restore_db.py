"""
Management command to restore database from a backup.
"""
from django.core.management.base import BaseCommand
from core.backup_utils import restore_backup
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Restore database from a backup file'

    def add_arguments(self, parser):
        parser.add_argument(
            'backup_file',
            type=str,
            help='Path to the backup file to restore from',
        )

    def handle(self, *args, **options):
        try:
            backup_file = options['backup_file']
            restore_backup(backup_file)
            self.stdout.write(
                self.style.SUCCESS(f'Successfully restored database from: {backup_file}')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Failed to restore database: {str(e)}')
            )
            raise