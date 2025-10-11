"""
Management command to create database backups.
"""
from django.core.management.base import BaseCommand
from core.backup_utils import create_backup
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Create a backup of the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output',
            type=str,
            help='Output directory for backup (default: backups/)',
        )

    def handle(self, *args, **options):
        try:
            backup_path = create_backup()
            self.stdout.write(
                self.style.SUCCESS(f'Successfully created backup: {backup_path}')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Failed to create backup: {str(e)}')
            )
            raise