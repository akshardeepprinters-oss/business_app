from django.core.management.base import BaseCommand
from jobs.models import Job
from management.models import JobSize, Papers, Lamination, Envelope, Supplier
import re
from decimal import Decimal, InvalidOperation


class Command(BaseCommand):
    help = 'Extract and populate additions from imported job data'

    def handle(self, *args, **options):
        self.stdout.write('Extracting additions from job data...')
        
        job_sizes_created = 0
        papers_created = 0
        suppliers_created = 0
        
        # Extract unique job sizes
        unique_job_sizes = Job.objects.values_list('job_size', flat=True).distinct().exclude(job_size='')
        
        for size_str in unique_job_sizes:
            if size_str:
                # Try to parse dimensions like "18X23", "12X18", etc.
                match = re.match(r'(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:\.\d+)?)', size_str.strip())
                if match:
                    height = Decimal(match.group(1))
                    width = Decimal(match.group(2))
                    
                    # Determine unit (assume inches for most printing)
                    unit = 'inches'
                    
                    # Check if job size already exists
                    try:
                        job_size, created = JobSize.objects.get_or_create(
                            height=height,
                            width=width,
                            unit=unit,
                            defaults={'name': size_str}
                        )
                        
                        if created:
                            job_sizes_created += 1
                            self.stdout.write(f'Created job size: {job_size}')
                    except Exception as e:
                        self.stdout.write(f'Warning: Could not create job size {size_str}: {e}')
        
        # Extract unique papers
        unique_papers = Job.objects.values_list('paper', flat=True).distinct().exclude(paper='')
        
        for paper_str in unique_papers:
            if paper_str:
                # Try to parse GSM like "120 ART", "300 ART", etc.
                gsm_match = re.search(r'(\d+)', paper_str)
                if gsm_match:
                    try:
                        gsm = int(gsm_match.group(1))
                        
                        # Default dimensions for paper (can be updated later)
                        height = Decimal('12')
                        width = Decimal('18')
                        unit = 'inches'
                        
                        # Check if paper already exists
                        try:
                            paper, created = Papers.objects.get_or_create(
                                gsm=gsm,
                                height=height,
                                width=width,
                                unit=unit,
                                defaults={'name': paper_str}
                            )
                            
                            if created:
                                papers_created += 1
                                self.stdout.write(f'Created paper: {paper}')
                        except Exception as e:
                            self.stdout.write(f'Warning: Could not create paper {paper_str}: {e}')
                    except ValueError:
                        self.stdout.write(f'Warning: Could not parse GSM from {paper_str}')
        
        # Extract CTP suppliers
        unique_ctp_suppliers = Job.objects.values_list('ctp', flat=True).distinct().exclude(ctp='')
        
        for supplier_name in unique_ctp_suppliers:
            if supplier_name and supplier_name.upper() not in ['NA', 'N/A', 'NONE']:
                try:
                    supplier, created = Supplier.objects.get_or_create(
                        name=supplier_name,
                        supplier_type='ctp',
                        defaults={'phone': ''}
                    )
                    
                    if created:
                        suppliers_created += 1
                        self.stdout.write(f'Created CTP supplier: {supplier}')
                except Exception as e:
                    self.stdout.write(f'Warning: Could not create CTP supplier {supplier_name}: {e}')
        
        # Extract paper suppliers
        unique_paper_suppliers = Job.objects.values_list('paper_by', flat=True).distinct().exclude(paper_by='')
        
        for supplier_name in unique_paper_suppliers:
            if supplier_name and supplier_name.upper() not in ['NA', 'N/A', 'NONE', 'PARTY']:
                try:
                    supplier, created = Supplier.objects.get_or_create(
                        name=supplier_name,
                        supplier_type='paper',
                        defaults={'phone': ''}
                    )
                    
                    if created:
                        suppliers_created += 1
                        self.stdout.write(f'Created paper supplier: {supplier}')
                except Exception as e:
                    self.stdout.write(f'Warning: Could not create paper supplier {supplier_name}: {e}')
        
        self.stdout.write(
            self.style.SUCCESS(f'Extraction completed!')
        )
        self.stdout.write(
            self.style.SUCCESS(f'Job sizes created: {job_sizes_created}')
        )
        self.stdout.write(
            self.style.SUCCESS(f'Papers created: {papers_created}')
        )
        self.stdout.write(
            self.style.SUCCESS(f'Suppliers created: {suppliers_created}')
        )
        
        # Summary
        self.stdout.write(
            self.style.SUCCESS(f'\nTotal in database:')
        )
        self.stdout.write(
            self.style.SUCCESS(f'JobSizes: {JobSize.objects.count()}')
        )
        self.stdout.write(
            self.style.SUCCESS(f'Papers: {Papers.objects.count()}')
        )
        self.stdout.write(
            self.style.SUCCESS(f'Suppliers: {Supplier.objects.count()}')
        )