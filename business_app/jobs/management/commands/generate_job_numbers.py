from django.core.management.base import BaseCommand
from jobs.models import Job


class Command(BaseCommand):
    help = 'Generate job numbers for jobs that don\'t have them'

    def handle(self, *args, **options):
        # Get jobs without job numbers
        jobs_without_numbers = Job.objects.filter(job_no__isnull=True).order_by('id')
        
        if not jobs_without_numbers.exists():
            self.stdout.write(
                self.style.SUCCESS('All jobs already have job numbers!')
            )
            return
        
        # Get the highest existing job number
        latest_job = Job.objects.exclude(job_no__isnull=True).exclude(job_no='').order_by('-id').first()
        
        if latest_job and latest_job.job_no:
            try:
                # Extract number from job_no (assuming format like "JOB001", "JOB002", etc.)
                if latest_job.job_no.startswith('JOB'):
                    last_number = int(latest_job.job_no[3:])
                else:
                    # If it's just a number
                    last_number = int(latest_job.job_no)
                next_number = last_number + 1
            except (ValueError, TypeError):
                # If parsing fails, start from 1
                next_number = 1
        else:
            # No previous jobs, start from 1
            next_number = 1
        
        updated_count = 0
        for job in jobs_without_numbers:
            job.job_no = f"JOB{next_number:03d}"
            job.save()
            self.stdout.write(f'Assigned {job.job_no} to job ID {job.id}')
            next_number += 1
            updated_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(f'Generated job numbers for {updated_count} jobs!')
        )
        self.stdout.write(
            self.style.SUCCESS(f'Total jobs with numbers: {Job.objects.exclude(job_no__isnull=True).exclude(job_no="").count()}')
        )