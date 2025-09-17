from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_date
from jobs.models import Job
import openpyxl
import datetime
from decimal import Decimal, InvalidOperation


class Command(BaseCommand):
    help = 'Import job data from Excel file'

    def add_arguments(self, parser):
        parser.add_argument('--file', type=str, help='Path to Excel file', 
                          default='/Users/saurabhgaikwad/business_app/July MAIN.xlsx')

    def handle(self, *args, **options):
        file_path = options['file']
        
        try:
            workbook = openpyxl.load_workbook(file_path)
            sheet = workbook.active
            
            self.stdout.write(f'Reading from sheet: {sheet.title}')
            self.stdout.write(f'Total rows: {sheet.max_row}')
            
            imported_count = 0
            error_count = 0
            
            # Skip header row, start from row 2
            for row_num in range(2, sheet.max_row + 1):
                try:
                    # Read row data
                    row_data = []
                    for col in range(1, 22):  # Read first 21 columns
                        cell_value = sheet.cell(row=row_num, column=col).value
                        row_data.append(cell_value)
                    
                    # Parse data
                    date_value = row_data[0]
                    if isinstance(date_value, datetime.datetime):
                        job_date = date_value.date()
                    elif isinstance(date_value, str):
                        job_date = parse_date(date_value)
                    else:
                        job_date = datetime.date.today()
                    
                    party_name = str(row_data[1]) if row_data[1] else f'Unknown Party {row_num}'
                    job_size = str(row_data[2]) if row_data[2] else ''
                    paper = str(row_data[3]) if row_data[3] else ''
                    quantity = str(row_data[4]) if row_data[4] else ''
                    
                    # Handle total - skip Excel formulas, calculate from costs
                    total_value = row_data[5]
                    if isinstance(total_value, (int, float)):
                        total = Decimal(str(total_value))
                    else:
                        total = Decimal('0')
                    
                    payment_type = str(row_data[6]) if row_data[6] else 'CREDIT'
                    job_details = str(row_data[7]) if row_data[7] else ''
                    ctp = str(row_data[8]) if row_data[8] else ''
                    paper_by = str(row_data[9]) if row_data[9] else ''
                    narration = str(row_data[11]) if row_data[11] else ''
                    lami_size = str(row_data[12]) if row_data[12] else ''
                    enve_size = str(row_data[13]) if row_data[13] else ''
                    
                    # Handle CTP number
                    ctp_no_value = row_data[14]
                    if isinstance(ctp_no_value, (int, float)):
                        ctp_no = int(ctp_no_value)
                    else:
                        ctp_no = None
                    
                    # Handle costs
                    def safe_decimal(value):
                        try:
                            if isinstance(value, (int, float)):
                                return Decimal(str(value))
                            return Decimal('0')
                        except (InvalidOperation, TypeError):
                            return Decimal('0')
                    
                    cost = safe_decimal(row_data[15])
                    paper_cost = safe_decimal(row_data[16])
                    lami_cost = safe_decimal(row_data[17])
                    enve_cost = safe_decimal(row_data[18])
                    received = safe_decimal(row_data[19])
                    
                    # Calculate actual total if Excel formula wasn't resolved
                    if total == 0:
                        total = cost + paper_cost + lami_cost + enve_cost
                    
                    # Calculate balance
                    bal_amt = total - received
                    
                    # Generate job number
                    last_job = Job.objects.filter(job_no__isnull=False).order_by('-id').first()
                    if last_job and last_job.job_no:
                        try:
                            last_num = int(last_job.job_no.replace('JOB', ''))
                            job_no = f'JOB{last_num + 1:03d}'
                        except (ValueError, AttributeError):
                            job_no = f'JOB{Job.objects.count() + 1:03d}'
                    else:
                        job_no = f'JOB{Job.objects.count() + 1:03d}'
                    
                    # Create or update job
                    job, created = Job.objects.get_or_create(
                        date=job_date,
                        party_name=party_name,
                        job_details=job_details,
                        defaults={
                            'job_no': job_no,
                            'job_size': job_size,
                            'paper': paper,
                            'quantity': quantity,
                            'total': total,
                            'payment_type': payment_type,
                            'ctp': ctp,
                            'paper_by': paper_by,
                            'narration': narration,
                            'lami_size': lami_size,
                            'enve_size': enve_size,
                            'ctp_no': ctp_no,
                            'cost': cost,
                            'paper_cost': paper_cost,
                            'lami_cost': lami_cost,
                            'enve_cost': enve_cost,
                            'received': received,
                            'bal_amt': bal_amt,
                        }
                    )
                    
                    if created:
                        imported_count += 1
                        if imported_count % 50 == 0:
                            self.stdout.write(f'Imported {imported_count} jobs...')
                    
                except Exception as e:
                    error_count += 1
                    self.stdout.write(
                        self.style.ERROR(f'Error importing row {row_num}: {str(e)}')
                    )
                    continue
            
            self.stdout.write(
                self.style.SUCCESS(f'Import completed!')
            )
            self.stdout.write(
                self.style.SUCCESS(f'Total jobs imported: {imported_count}')
            )
            self.stdout.write(
                self.style.SUCCESS(f'Errors encountered: {error_count}')
            )
            self.stdout.write(
                self.style.SUCCESS(f'Total jobs in database: {Job.objects.count()}')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Failed to import Excel file: {str(e)}')
            )
            import traceback
            traceback.print_exc()