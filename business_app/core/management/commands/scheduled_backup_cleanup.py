from django.core.management.base import BaseCommand
from core.views import cleanup_old_backups
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Scheduled task to clean up old backup files'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Delete backups older than specified number of days (default: 7)',
        )

    def handle(self, *args, **options):
        days = options['days']
        
        try:
            self.stdout.write(
                f'Running scheduled backup cleanup for backups older than {days} days...'
            )
            
            # Clean up old backups
            cleanup_old_backups(days)
            
            self.stdout.write(
                f'Scheduled backup cleanup completed successfully'
            )
        except Exception as e:
            logger.error(f"Error in scheduled backup cleanup: {str(e)}")
            self.stdout.write(
                f'Error in scheduled backup cleanup: {str(e)}'
            )