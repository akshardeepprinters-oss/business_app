from django.core.management.base import BaseCommand
from management.models import JobSize


class Command(BaseCommand):
    help = 'Add sample job sizes for testing the dropdown functionality'

    def handle(self, *args, **options):
        sample_sizes = [
            {'height': 12, 'width': 18, 'unit': 'inches', 'name': 'A3'},
            {'height': 8.5, 'width': 11, 'unit': 'inches', 'name': 'Letter'},
            {'height': 8.5, 'width': 14, 'unit': 'inches', 'name': 'Legal'},
            {'height': 11, 'width': 17, 'unit': 'inches', 'name': 'Tabloid'},
            {'height': 4, 'width': 6, 'unit': 'inches', 'name': 'Postcard'},
            {'height': 21, 'width': 29.7, 'unit': 'cm', 'name': 'A4'},
            {'height': 29.7, 'width': 42, 'unit': 'cm', 'name': 'A3'},
            {'height': 14.8, 'width': 21, 'unit': 'cm', 'name': 'A5'},
        ]
        
        created_count = 0
        for size_data in sample_sizes:
            job_size, created = JobSize.objects.get_or_create(
                height=size_data['height'],
                width=size_data['width'],
                unit=size_data['unit'],
                defaults={'name': size_data['name']}
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created: {job_size}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Already exists: {job_size}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(f'Total job sizes created: {created_count}')
        )
        self.stdout.write(
            self.style.SUCCESS(f'Total job sizes in database: {JobSize.objects.count()}')
        )