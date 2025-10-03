from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db.models import Sum, Count, Q, F, ExpressionWrapper, DecimalField
from django.db.models.functions import TruncMonth, TruncDay, TruncWeek
from datetime import datetime, timedelta
from decimal import Decimal
import json
import io

from core.decorators import admin_required, staff_required
from core.template_utils import get_template_path
from jobs.models import Job
from payments.models import Payment, PaymentJob
from accounts.models import CustomerProfile, User
from management.models import Supplier, Papers, Lamination, Envelope, Stock, StockUsage

# For Excel export
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

# For PDF export
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


# Helper function to parse date filters
def parse_date_filters(request):
    """Parse date filters from request"""
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    
    if start_date_str and end_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            return start_date, end_date
        except ValueError:
            pass
    
    # Default to current month
    today = datetime.now().date()
    start_date = today.replace(day=1)
    if today.month == 12:
        end_date = today.replace(day=31)
    else:
        end_date = today.replace(month=today.month+1, day=1) - timedelta(days=1)
    
    return start_date, end_date


# Helper function to apply date filters
def apply_date_filters(queryset, start_date, end_date, date_field='date'):
    """Apply date filters to queryset"""
    return queryset.filter(**{f'{date_field}__gte': start_date, f'{date_field}__lte': end_date})


@login_required
@admin_required
def index(request):
    """Reports index page"""
    return render(request, get_template_path("reports/dashboard.html", request.user))


@login_required
@staff_required
def dashboard_home(request):
    """Main dashboard view"""
    start_date, end_date = parse_date_filters(request)
    
    # Get dashboard summary data
    total_jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date).count()
    total_revenue = Job.objects.filter(date__gte=start_date, date__lte=end_date).aggregate(
        total=Sum('total')
    )['total'] or Decimal('0.00')
    
    total_received = Job.objects.filter(date__gte=start_date, date__lte=end_date).aggregate(
        total=Sum('received')
    )['total'] or Decimal('0.00')
    
    total_balance = Job.objects.filter(date__gte=start_date, date__lte=end_date).aggregate(
        total=Sum('bal_amt')
    )['total'] or Decimal('0.00')
    
    # Get recent jobs
    recent_jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date).order_by('-date')[:10]
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'total_jobs': total_jobs,
        'total_revenue': total_revenue,
        'total_received': total_received,
        'total_balance': total_balance,
        'recent_jobs': recent_jobs,
    }
    
    return render(request, get_template_path("reports/dashboard.html", request.user), context)


@login_required
@staff_required
def dashboard_summary_data(request):
    """API endpoint for dashboard summary data"""
    start_date, end_date = parse_date_filters(request)
    
    # Get dashboard summary data
    total_jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date).count()
    total_revenue = Job.objects.filter(date__gte=start_date, date__lte=end_date).aggregate(
        total=Sum('total')
    )['total'] or Decimal('0.00')
    
    total_received = Job.objects.filter(date__gte=start_date, date__lte=end_date).aggregate(
        total=Sum('received')
    )['total'] or Decimal('0.00')
    
    total_balance = Job.objects.filter(date__gte=start_date, date__lte=end_date).aggregate(
        total=Sum('bal_amt')
    )['total'] or Decimal('0.00')
    
    # Get jobs by payment status
    paid_jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date, bal_amt__lte=0).count()
    partial_paid_jobs = Job.objects.filter(
        date__gte=start_date, date__lte=end_date, bal_amt__gt=0, received__gt=0
    ).count()
    unpaid_jobs = Job.objects.filter(
        date__gte=start_date, date__lte=end_date, received=0
    ).count()
    
    # Get revenue trend (monthly)
    revenue_trend = Job.objects.filter(date__gte=start_date, date__lte=end_date).annotate(
        month=TruncMonth('date')
    ).values('month').annotate(
        revenue=Sum('total')
    ).order_by('month')
    
    # Format revenue trend for chart
    revenue_trend_data = []
    for item in revenue_trend:
        revenue_trend_data.append({
            'month': item['month'].strftime('%b %Y'),
            'revenue': float(item['revenue'])
        })
    
    return JsonResponse({
        'success': True,
        'data': {
            'total_jobs': total_jobs,
            'total_revenue': float(total_revenue),
            'total_received': float(total_received),
            'total_balance': float(total_balance),
            'paid_jobs': paid_jobs,
            'partial_paid_jobs': partial_paid_jobs,
            'unpaid_jobs': unpaid_jobs,
            'revenue_trend': revenue_trend_data
        }
    })


# Job Reports
@login_required
@staff_required
def job_profitability_report(request):
    """Job-wise profitability report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get jobs with profitability calculation
    jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date)
    
    # Add profitability calculation (revenue - costs)
    jobs = jobs.annotate(
        profitability=ExpressionWrapper(
            F('total') - F('cost') - F('paper_cost') - F('lami_cost') - F('enve_cost'),
            output_field=DecimalField()
        )
    )
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'jobs': jobs,
    }
    
    return render(request, get_template_path("reports/jobs/job_profitability.html", request.user), context)


@login_required
@staff_required
def job_profitability_data(request):
    """API endpoint for job profitability data"""
    start_date, end_date = parse_date_filters(request)
    
    # Get jobs with profitability calculation
    jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date)
    
    # Add profitability calculation (revenue - costs)
    jobs = jobs.annotate(
        profitability=ExpressionWrapper(
            F('total') - F('cost') - F('paper_cost') - F('lami_cost') - F('enve_cost'),
            output_field=DecimalField()
        )
    )
    
    # Convert to list for JSON serialization
    data = []
    for job in jobs:
        data.append({
            'job_no': job.job_no,
            'date': job.date.strftime('%Y-%m-%d'),
            'party_name': job.party_name,
            'job_details': job.job_details,
            'total': float(job.total),
            'costs': float(job.cost + job.paper_cost + job.lami_cost + job.enve_cost),
            'profitability': float(job.profitability),
        })
    
    return JsonResponse({
        'success': True,
        'data': data
    })


@login_required
@staff_required
def jobs_completed_report(request):
    """Total jobs completed report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get jobs grouped by date and party
    jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date).order_by('-date')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'jobs': jobs,
    }
    
    return render(request, get_template_path("reports/jobs/jobs_completed.html", request.user), context)


@login_required
@staff_required
def jobs_payment_status_report(request):
    """Jobs payment status report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get jobs with payment status
    jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date).order_by('-date')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'jobs': jobs,
    }
    
    return render(request, get_template_path("reports/jobs/jobs_payment_status.html", request.user), context)


@login_required
@staff_required
def top_customers_report(request):
    """Top customers report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get top customers by revenue
    top_customers = Job.objects.filter(date__gte=start_date, date__lte=end_date).values(
        'party_name'
    ).annotate(
        total_revenue=Sum('total'),
        job_count=Count('id')
    ).order_by('-total_revenue')[:10]
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'top_customers': top_customers,
    }
    
    return render(request, get_template_path("reports/jobs/top_customers.html", request.user), context)


@login_required
@staff_required
def top_customers_data(request):
    """API endpoint for top customers data"""
    start_date, end_date = parse_date_filters(request)
    
    # Get top customers by revenue
    top_customers = Job.objects.filter(date__gte=start_date, date__lte=end_date).values(
        'party_name'
    ).annotate(
        total_revenue=Sum('total'),
        job_count=Count('id')
    ).order_by('-total_revenue')[:10]
    
    # Convert to list for JSON serialization
    data = []
    for customer in top_customers:
        data.append({
            'party_name': customer['party_name'],
            'total_revenue': float(customer['total_revenue']),
            'job_count': customer['job_count'],
        })
    
    return JsonResponse({
        'success': True,
        'data': data
    })


# Material Reports
@login_required
@staff_required
def paper_consumption_report(request):
    """Paper consumption report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get paper consumption data
    paper_jobs = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).exclude(paper='').values('paper').annotate(
        total_quantity=Count('id'),
        total_cost=Sum('paper_cost')
    ).order_by('-total_cost')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'paper_jobs': paper_jobs,
    }
    
    return render(request, get_template_path("reports/materials/paper_consumption.html", request.user), context)


@login_required
@staff_required
def ctp_usage_report(request):
    """CTP usage report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get CTP usage data
    ctp_jobs = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).exclude(ctp='').values('ctp').annotate(
        total_cost=Sum('cost'),
        job_count=Count('id')
    ).order_by('-total_cost')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'ctp_jobs': ctp_jobs,
    }
    
    return render(request, get_template_path("reports/materials/ctp_usage.html", request.user), context)


@login_required
@staff_required
def lamination_usage_report(request):
    """Lamination usage report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get lamination usage data
    lami_jobs = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).exclude(lami_size='').values('lami_size').annotate(
        total_cost=Sum('lami_cost'),
        job_count=Count('id')
    ).order_by('-total_cost')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'lami_jobs': lami_jobs,
    }
    
    return render(request, get_template_path("reports/materials/lamination_usage.html", request.user), context)


@login_required
@staff_required
def envelope_jobs_report(request):
    """Envelope jobs report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get envelope jobs data
    envelope_jobs = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).exclude(enve_size='').values('enve_size').annotate(
        total_cost=Sum('enve_cost'),
        job_count=Count('id')
    ).order_by('-total_cost')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'envelope_jobs': envelope_jobs,
    }
    
    return render(request, get_template_path("reports/materials/envelope_jobs.html", request.user), context)


# Financial Reports
@login_required
@staff_required
def sales_trends_report(request):
    """Sales trends report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get sales trends data
    sales_trends = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).annotate(
        period=TruncDay('date')  # Can be changed to TruncWeek or TruncMonth
    ).values('period').annotate(
        total_sales=Sum('total'),
        job_count=Count('id')
    ).order_by('period')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'sales_trends': sales_trends,
    }
    
    return render(request, get_template_path("reports/financial/sales_trends.html", request.user), context)


@login_required
@staff_required
def collections_report(request):
    """Collections vs outstanding report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get collections data
    collections = Payment.objects.filter(
        payment_date__gte=start_date, payment_date__lte=end_date
    ).aggregate(
        total_collections=Sum('amount')
    )['total_collections'] or Decimal('0.00')
    
    # Get outstanding balances
    outstanding = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).aggregate(
        total_outstanding=Sum('bal_amt')
    )['total_outstanding'] or Decimal('0.00')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'collections': collections,
        'outstanding': outstanding,
    }
    
    return render(request, get_template_path("reports/financial/collections.html", request.user), context)


@login_required
@staff_required
def expenses_report(request):
    """Expense breakdown report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get expense data by category
    paper_expenses = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).aggregate(
        total=Sum('paper_cost')
    )['total'] or Decimal('0.00')
    
    ctp_expenses = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).aggregate(
        total=Sum('cost')
    )['total'] or Decimal('0.00')
    
    lami_expenses = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).aggregate(
        total=Sum('lami_cost')
    )['total'] or Decimal('0.00')
    
    enve_expenses = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).aggregate(
        total=Sum('enve_cost')
    )['total'] or Decimal('0.00')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'paper_expenses': paper_expenses,
        'ctp_expenses': ctp_expenses,
        'lami_expenses': lami_expenses,
        'enve_expenses': enve_expenses,
    }
    
    return render(request, get_template_path("reports/financial/expenses.html", request.user), context)


@login_required
@staff_required
def profit_loss_report(request):
    """Profit & loss report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get revenue
    total_revenue = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).aggregate(
        total=Sum('total')
    )['total'] or Decimal('0.00')
    
    # Get costs
    total_costs = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).aggregate(
        paper=Sum('paper_cost'),
        ctp=Sum('cost'),
        lami=Sum('lami_cost'),
        enve=Sum('enve_cost')
    )
    
    paper_costs = total_costs['paper'] or Decimal('0.00')
    ctp_costs = total_costs['ctp'] or Decimal('0.00')
    lami_costs = total_costs['lami'] or Decimal('0.00')
    enve_costs = total_costs['enve'] or Decimal('0.00')
    
    total_expenses = paper_costs + ctp_costs + lami_costs + enve_costs
    net_profit = total_revenue - total_expenses
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'total_revenue': total_revenue,
        'paper_costs': paper_costs,
        'ctp_costs': ctp_costs,
        'lami_costs': lami_costs,
        'enve_costs': enve_costs,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
    }
    
    return render(request, get_template_path("reports/financial/profit_loss.html", request.user), context)


# Customer Reports
@login_required
@staff_required
def customer_ledger_report(request):
    """Customer ledger report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get customer data
    customers = CustomerProfile.objects.all().order_by('customer_id')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'customers': customers,
    }
    
    return render(request, get_template_path("reports/customers/customer_ledger.html", request.user), context)


@login_required
@staff_required
def credit_vs_cash_report(request):
    """Credit vs cash customers report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get customer types
    credit_customers = CustomerProfile.objects.filter(
        customer_type__in=['Credit', 'Short Credit']
    ).count()
    
    cash_customers = CustomerProfile.objects.filter(
        customer_type='Received'
    ).count()
    
    temporary_customers = CustomerProfile.objects.filter(
        customer_type='Temporary'
    ).count()
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'credit_customers': credit_customers,
        'cash_customers': cash_customers,
        'temporary_customers': temporary_customers,
    }
    
    return render(request, get_template_path("reports/customers/credit_vs_cash.html", request.user), context)


@login_required
@staff_required
def customer_value_segmentation_report(request):
    """High-value vs low-value customers report"""
    start_date, end_date = parse_date_filters(request)
    
    # Get customer value segmentation
    customer_values = Job.objects.filter(
        date__gte=start_date, date__lte=end_date
    ).values('party_name').annotate(
        total_spent=Sum('total')
    ).order_by('-total_spent')
    
    # Segment customers
    high_value = customer_values.filter(total_spent__gte=10000)  # >= 10,000
    medium_value = customer_values.filter(
        total_spent__gte=5000, total_spent__lt=10000
    )  # 5,000 - 9,999
    low_value = customer_values.filter(total_spent__lt=5000)  # < 5,000
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'high_value_count': high_value.count(),
        'medium_value_count': medium_value.count(),
        'low_value_count': low_value.count(),
        'high_value_customers': high_value[:10],  # Top 10 high value
    }
    
    return render(request, get_template_path("reports/customers/customer_value_segmentation.html", request.user), context)


# Staff Reports
@login_required
@admin_required
def staff_salary_summary_report(request):
    """Salary summary report (basic, OT, leave adjustments)"""
    start_date, end_date = parse_date_filters(request)
    
    # Since we don't have a salary model, we'll show staff information
    staff_users = User.objects.filter(groups__name='Staff')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'staff_users': staff_users,
    }
    
    return render(request, get_template_path("reports/staff/staff_salary_summary.html", request.user), context)


@login_required
@admin_required
def staff_overtime_analysis_report(request):
    """Overtime cost analysis report"""
    start_date, end_date = parse_date_filters(request)
    
    # Since we don't have overtime tracking, we'll show placeholder data
    context = {
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, get_template_path("reports/staff/staff_overtime_analysis.html", request.user), context)


@login_required
@admin_required
def staff_payouts_report(request):
    """Staff-wise total payout report"""
    start_date, end_date = parse_date_filters(request)
    
    # Since we don't have staff payout tracking, we'll show placeholder data
    context = {
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, get_template_path("reports/staff/staff_payouts.html", request.user), context)


# Export Functions
@login_required
@staff_required
def export_job_profitability_excel(request):
    """Export job profitability data to Excel"""
    start_date, end_date = parse_date_filters(request)
    
    # Get jobs with profitability calculation
    jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date)
    
    # Add profitability calculation (revenue - costs)
    jobs = jobs.annotate(
        profitability=ExpressionWrapper(
            F('total') - F('cost') - F('paper_cost') - F('lami_cost') - F('enve_cost'),
            output_field=DecimalField()
        )
    )
    
    # Create Excel workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Job Profitability Report"
    
    # Add headers
    headers = ['Job No', 'Date', 'Party Name', 'Job Details', 'Revenue', 'Costs', 'Profitability', 'Margin %']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="9966CC", end_color="9966CC", fill_type="solid")
        cell.font = Font(color="FFFFFF")
        cell.alignment = Alignment(horizontal="center")
    
    # Add data
    for row, job in enumerate(jobs, 2):
        margin = (job.profitability / job.total * 100) if job.total > 0 else 0
        
        ws.cell(row=row, column=1, value=job.job_no)
        ws.cell(row=row, column=2, value=job.date.strftime('%Y-%m-%d'))
        ws.cell(row=row, column=3, value=job.party_name)
        ws.cell(row=row, column=4, value=job.job_details)
        ws.cell(row=row, column=5, value=float(job.total))
        ws.cell(row=row, column=6, value=float(job.cost + job.paper_cost + job.lami_cost + job.enve_cost))
        ws.cell(row=row, column=7, value=float(job.profitability))
        ws.cell(row=row, column=8, value=f"{margin:.2f}%")
    
    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = (max_length + 2)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Create response
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="job_profitability_report_{start_date}_to_{end_date}.xlsx"'
    
    # Save workbook to response
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    response.write(output.getvalue())
    
    return response


@login_required
@staff_required
def export_job_profitability_pdf(request):
    """Export job profitability data to PDF"""
    start_date, end_date = parse_date_filters(request)
    
    # Get jobs with profitability calculation
    jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date)
    
    # Add profitability calculation (revenue - costs)
    jobs = jobs.annotate(
        profitability=ExpressionWrapper(
            F('total') - F('cost') - F('paper_cost') - F('lami_cost') - F('enve_cost'),
            output_field=DecimalField()
        )
    )
    
    # Create PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], alignment=1)
    story.append(Paragraph('Job Profitability Report', title_style))
    story.append(Paragraph(f'Period: {start_date} to {end_date}', styles['Normal']))
    story.append(Spacer(1, 12))
    
    # Table data
    data = [['Job No', 'Date', 'Party Name', 'Revenue', 'Costs', 'Profitability', 'Margin %']]
    for job in jobs:
        margin = (job.profitability / job.total * 100) if job.total > 0 else 0
        data.append([
            job.job_no,
            job.date.strftime('%Y-%m-%d'),
            job.party_name,
            f'₹{job.total:.2f}',
            f'₹{job.cost + job.paper_cost + job.lami_cost + job.enve_cost:.2f}',
            f'₹{job.profitability:.2f}',
            f'{margin:.2f}%'
        ])
    
    # Create table
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#9966CC')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(table)
    
    # Build PDF
    doc.build(story)
    pdf = buffer.getvalue()
    buffer.close()
    
    # Create response
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="job_profitability_report_{start_date}_to_{end_date}.pdf"'
    
    return response


@login_required
@staff_required
def export_top_customers_excel(request):
    """Export top customers data to Excel"""
    start_date, end_date = parse_date_filters(request)
    
    # Get top customers by revenue
    top_customers = Job.objects.filter(date__gte=start_date, date__lte=end_date).values(
        'party_name'
    ).annotate(
        total_revenue=Sum('total'),
        job_count=Count('id')
    ).order_by('-total_revenue')[:10]
    
    # Create Excel workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Top Customers Report"
    
    # Add headers
    headers = ['Rank', 'Customer Name', 'Total Revenue', 'Jobs Count', 'Avg. Job Value']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="9966CC", end_color="9966CC", fill_type="solid")
        cell.font = Font(color="FFFFFF")
        cell.alignment = Alignment(horizontal="center")
    
    # Add data
    for row, customer in enumerate(top_customers, 2):
        avg_job_value = customer['total_revenue'] / customer['job_count'] if customer['job_count'] > 0 else 0
        
        ws.cell(row=row, column=1, value=row-1)
        ws.cell(row=row, column=2, value=customer['party_name'])
        ws.cell(row=row, column=3, value=float(customer['total_revenue']))
        ws.cell(row=row, column=4, value=customer['job_count'])
        ws.cell(row=row, column=5, value=float(avg_job_value))
    
    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = (max_length + 2)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Create response
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="top_customers_report_{start_date}_to_{end_date}.xlsx"'
    
    # Save workbook to response
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    response.write(output.getvalue())
    
    return response


@login_required
@staff_required
def export_top_customers_pdf(request):
    """Export top customers data to PDF"""
    start_date, end_date = parse_date_filters(request)
    
    # Get top customers by revenue
    top_customers = Job.objects.filter(date__gte=start_date, date__lte=end_date).values(
        'party_name'
    ).annotate(
        total_revenue=Sum('total'),
        job_count=Count('id')
    ).order_by('-total_revenue')[:10]
    
    # Create PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], alignment=1)
    story.append(Paragraph('Top Customers Report', title_style))
    story.append(Paragraph(f'Period: {start_date} to {end_date}', styles['Normal']))
    story.append(Spacer(1, 12))
    
    # Table data
    data = [['Rank', 'Customer Name', 'Total Revenue', 'Jobs Count', 'Avg. Job Value']]
    for i, customer in enumerate(top_customers, 1):
        avg_job_value = customer['total_revenue'] / customer['job_count'] if customer['job_count'] > 0 else 0
        data.append([
            i,
            customer['party_name'],
            f'₹{customer["total_revenue"]:.2f}',
            customer['job_count'],
            f'₹{avg_job_value:.2f}'
        ])
    
    # Create table
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#9966CC')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(table)
    
    # Build PDF
    doc.build(story)
    pdf = buffer.getvalue()
    buffer.close()
    
    # Create response
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="top_customers_report_{start_date}_to_{end_date}.pdf"'
    
    return response