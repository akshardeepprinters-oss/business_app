from django.core.management.base import BaseCommand
from django.db import connection

class Command(BaseCommand):
    help = 'Reset all user numbering sequences so new users start with ID 1'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Confirm the reset (required to actually reset sequences)',
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(
                'This command will reset all user numbering sequences. '
                'Run with --confirm to actually perform the reset.'
            )
            return

        try:
            # Reset auto-increment counters for key models
            with connection.cursor() as cursor:
                # Reset primary key sequences for SQLite
                cursor.execute("DELETE FROM sqlite_sequence WHERE name='accounts_user';")
                cursor.execute("DELETE FROM sqlite_sequence WHERE name='accounts_customerprofile';")
                cursor.execute("DELETE FROM sqlite_sequence WHERE name='accounts_profile';")
            
            self.stdout.write(
                self.style.SUCCESS('Reset user auto-increment counters successfully!')
            )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error resetting user sequences: {str(e)}')
            )
            raise