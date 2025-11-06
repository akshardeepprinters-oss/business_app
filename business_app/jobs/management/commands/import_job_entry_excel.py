from django.core.management.base import BaseCommand
from django.utils.dateparse import parse_date
from django.contrib.auth import get_user_model
from jobs.models import Job
import openpyxl
import datetime
from decimal import Decimal, InvalidOperation


class Command(BaseCommand):
    help = 'Import job data from Job Entry Excel file'

    def add_arguments(self, parser):
        parser.add_argument('--file', type=str, help='Path to Excel file', 
                          default='/Users/saurabhgaikwad/business_app/Job Entry.xlsx')

    def handle(self, *args, **options):
        file_path = options['file']
        
        try:
            workbook = openpyxl.load_workbook(file_path)
            sheet = workbook.active
            
            self.stdout.write(f'Reading from sheet: {sheet.title}')
            self.stdout.write(f'Total rows: {sheet.max_row}')
            
            imported_count = 0
            error_count = 0
            
            # Get the admin user for created_by field
            User = get_user_model()
            admin_user = User.objects.filter(is_superuser=True).first()
            if not admin_user:
                admin_user = User.objects.first()
            
            # Skip header row, start from row 2
            for row_num in range(2, min(sheet.max_row + 1, 3145)):  # Process up to row 3144
                try:
                    # Read row data (28 columns based on the Excel file structure)
                    row_data = []
                    for col in range(1, 29):  # Read all 28 columns
                        cell_value = sheet.cell(row=row_num, column=col).value
                        row_data.append(cell_value)
                    
                    # Check if row has data
                    if not any(row_data[1:5]):  # Skip if no meaningful data in key fields
                        continue
                    
                    # Parse data based on the Job Entry.xlsx structure
                    # Column mapping:
                    # 1: Sr. No. (skip)
                    # 2: DATE
                    # 3: PRESS NAME (party_name)
                    # 4: JOB SIZE
                    # 5: PAPER
                    # 6: QUANTITY
                    # 7: TOTAL
                    # 8: JOB DETAILS
                    # 9: COST
                    # 10: CTP
                    # 11: CTP NO.
                    # 12: PAPER COST
                    # 13: LAMI COST
                    # 14: ENVE COST
                    # 15: CUTTING (skip)
                    # 16: RECIEVED
                    # 17: BAL AMT
                    # 18: PAPER BY
                    # 19: LAMINATION
                    # 20: LAMI SIZE
                    # 21: ENVE SIZE
                    # 22: NARRATION
                    # 23: PAYMENT TYPE
                    
                    date_value = row_data[1]  # DATE (column 2)
                    if isinstance(date_value, datetime.datetime):
                        job_date = date_value.date()
                    elif isinstance(date_value, str):
                        job_date = parse_date(date_value)
                    else:
                        job_date = datetime.date.today()
                    
                    party_name = str(row_data[2]) if row_data[2] else f'Unknown Party {row_num}'
                    job_size = str(row_data[3]) if row_data[3] else ''
                    paper = str(row_data[4]) if row_data[4] else ''
                    quantity = str(row_data[5]) if row_data[5] else ''
                    
                    # Handle costs
                    def safe_decimal(value):
                        try:
                            if isinstance(value, (int, float)):
                                return Decimal(str(value))
                            elif isinstance(value, str) and value.replace('.', '').isdigit():
                                return Decimal(value)
                            return Decimal('0')
                        except (InvalidOperation, TypeError, ValueError):
                            return Decimal('0')
                    
                    # Handle total - if it's a formula, calculate from individual costs
                    total_value = row_data[6]
                    if isinstance(total_value, str) and total_value.startswith('='):
                        # Formula detected, calculate from individual costs
                        cost = safe_decimal(row_data[8])      # COST (column 9)
                        paper_cost = safe_decimal(row_data[11])  # PAPER COST (column 12)
                        lami_cost = safe_decimal(row_data[12])   # LAMI COST (column 13)
                        enve_cost = safe_decimal(row_data[13])   # ENVE COST (column 14)
                        total = cost + paper_cost + lami_cost + enve_cost
                    elif isinstance(total_value, (int, float)):
                        total = Decimal(str(total_value))
                    else:
                        # Calculate from individual costs if total is not a valid number
                        cost = safe_decimal(row_data[8])      # COST (column 9)
                        paper_cost = safe_decimal(row_data[11])  # PAPER COST (column 12)
                        lami_cost = safe_decimal(row_data[12])   # LAMI COST (column 13)
                        enve_cost = safe_decimal(row_data[13])   # ENVE COST (column 14)
                        total = cost + paper_cost + lami_cost + enve_cost
                    
                    job_details = str(row_data[7]) if row_data[7] else ''
                    ctp = str(row_data[9]) if row_data[9] else ''  # CTP (column 10)
                    paper_by = str(row_data[17]) if row_data[17] else ''  # PAPER BY (column 18)
                    narration = str(row_data[21]) if row_data[21] else ''  # NARRATION (column 22)
                    payment_type = str(row_data[22]) if row_data[22] else 'CREDIT'  # PAYMENT TYPE (column 23)
                    
                    # Lamination and envelope sizes
                    lami_size = str(row_data[19]) if row_data[19] else ''  # LAMI SIZE (column 20)
                    enve_size = str(row_data[20]) if row_data[20] else ''  # ENVE SIZE (column 21)
                    
                    # Handle CTP number
                    ctp_no_value = row_data[10]  # CTP NO. (column 11)
                    if isinstance(ctp_no_value, (int, float)):
                        ctp_no = int(ctp_no_value)
                    else:
                        ctp_no = None
                    
                    # Handle individual costs
                    cost = safe_decimal(row_data[8])      # COST (column 9)
                    paper_cost = safe_decimal(row_data[11])  # PAPER COST (column 12)
                    lami_cost = safe_decimal(row_data[12])   # LAMI COST (column 13)
                    enve_cost = safe_decimal(row_data[13])   # ENVE COST (column 14)
                    
                    # Handle received amount
                    received_value = row_data[15]  # RECIEVED (column 16)
                    received = safe_decimal(received_value)
                    
                    # Handle balance amount
                    bal_amt_value = row_data[16]  # BAL AMT (column 17)
                    if isinstance(bal_amt_value, str) and bal_amt_value.startswith('='):
                        # Formula detected, calculate balance
                        bal_amt = total - received
                    elif isinstance(bal_amt_value, (int, float)):
                        bal_amt = Decimal(str(bal_amt_value))
                    else:
                        # Calculate balance if not a valid number
                        bal_amt = total - received
                    
                    # Create job with auto-generated job number
                    job = Job.objects.create(
                        date=job_date,
                        party_name=party_name,
                        job_size=job_size,
                        paper=paper,
                        quantity=quantity,
                        total=total,
                        payment_type=payment_type,
                        job_details=job_details,
                        ctp=ctp,
                        paper_by=paper_by,
                        narration=narration,
                        lami_size=lami_size,
                        enve_size=enve_size,
                        ctp_no=ctp_no,
                        cost=cost,
                        paper_cost=paper_cost,
                        lami_cost=lami_cost,
                        enve_cost=enve_cost,
                        received=received,
                        bal_amt=bal_amt,
                        created_by=admin_user,
                        approval_status="Approved"  # Auto-approve imported jobs
                    )
                    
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