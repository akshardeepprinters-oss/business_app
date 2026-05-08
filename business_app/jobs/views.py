import io
import json
import logging
import re
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import IntegerField, Q, Sum
from django.db.models.functions import Cast, Substr
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import get_template
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from accounts.models import CustomerProfile
from core.decorators import admin_required, staff_required
from core.template_utils import get_template_path
from management.models import Stock, StockUsage, UsageTemplate
from payments.models import Payment, PaymentJob

from .forms import JobForm
from .models import DeletedJob, Job

logger = logging.getLogger(__name__)


# PDF and Excel imports with fallback
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer,
                                    Table, TableStyle)
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


@login_required
@admin_required
def job_entry(request):
    if request.method == "POST":
        try:
            # Debug: Print all POST data
            logger.debug("[job_entry] POST data: %s", dict(request.POST))
            
            # Extract form data with correct field mappings
            # Use final values from hidden inputs if available, otherwise use regular inputs
            job_data = {
                'job_no': request.POST.get('job_no_final', request.POST.get('job_no', '')).strip(),
                'date': request.POST.get('date_final', request.POST.get('date')),
                'party_name': request.POST.get('press_name', '').strip(),
                'job_size': request.POST.get('job_size', '').strip(),
                'paper': request.POST.get('paper', '').strip(),
                'quantity': request.POST.get('quantity', '').strip(),
                'job_details': request.POST.get('job_details', '').strip(),
                'ctp': request.POST.get('ctp_by', '').strip(),
                'paper_by': request.POST.get('paper_by', '').strip(),
                'lami_size': request.POST.get('lami_size', '').strip(),
                'enve_size': request.POST.get('enve_size', '').strip(),
                'ctp_no': request.POST.get('ctp_no', '').strip() or None,
                'cost': request.POST.get('printing_cost', '0').strip() or '0',
                'paper_cost': request.POST.get('paper_cost', '0').strip() or '0',
                'lami_cost': request.POST.get('lami_cost', '0').strip() or '0',
                'enve_cost': request.POST.get('enve_cost', '0').strip() or '0',
                'total': request.POST.get('total', '0').strip() or '0',
                'received': request.POST.get('received', '0').strip() or '0',
                'bal_amt': request.POST.get('balance', '0').strip() or '0',
                'payment_type': request.POST.get('payment_type', '').strip(),
                'narration': request.POST.get('narration', '').strip(),
            }
            
            # Debug: Print extracted data
            logger.debug("[job_entry] Extracted job_data: %s", job_data)
            
            # Validate required fields
            if not job_data.get('job_no', '').strip():
                raise ValueError("Job number is required")
            if not job_data.get('party_name', '').strip():
                raise ValueError("Press name is required")
            if not job_data.get('job_details', '').strip():
                raise ValueError("Job details are required")
            
            # Convert numeric fields to proper types
            for key in ['ctp_no', 'cost', 'paper_cost', 'lami_cost', 'enve_cost', 'total', 'received', 'bal_amt']:
                if job_data[key] is not None and job_data[key] != '':
                    try:
                        if key == 'ctp_no':
                            job_data[key] = int(job_data[key]) if job_data[key] else None
                        else:
                            job_data[key] = float(job_data[key]) if job_data[key] else 0
                    except (ValueError, TypeError):
                        job_data[key] = 0 if key != 'ctp_no' else None
                else:
                    job_data[key] = 0 if key != 'ctp_no' else None
            
            # Set job status based on user type
            if request.user.is_superuser:
                job_data['approval_status'] = "Approved"
            else:
                job_data['approval_status'] = "Pending"
            job_data['created_by'] = request.user
            
            # Link to customer if customer_id is provided
            customer_id = request.POST.get('customer_id', '').strip()
            if customer_id:
                try:
                    # If customer_id is just a number, format it as CUSTXXX
                    if customer_id.isdigit():
                        formatted_customer_id = f"CUST{int(customer_id):03d}"
                        customer_profile = CustomerProfile.objects.get(customer_id=formatted_customer_id)
                    else:
                        customer_profile = CustomerProfile.objects.get(customer_id=customer_id)
                    job_data['customer'] = customer_profile
                except CustomerProfile.DoesNotExist:
                    # If customer not found, we'll link by press name in the model's save method
                    pass
            
            # Create the job entry
            job = Job.objects.create(**job_data)
            
            # Handle stock deduction for paper
            try:
                paper_name = job_data.get('paper', '')
                if paper_name:
                    # Find matching paper stock
                    paper_stocks = Stock.objects.filter(
                        material_type='paper',
                        name__icontains=paper_name
                    )
                    
                    if paper_stocks.exists():
                        paper_stock = paper_stocks.first()
                        try:
                            job_quantity = int(job_data.get('quantity', '0'))
                            if job_quantity > 0:
                                # Deduct from stock
                                if paper_stock.quantity >= job_quantity:
                                    paper_stock.quantity -= job_quantity
                                    paper_stock.save()
                                    
                                    # Record usage
                                    StockUsage.objects.create(
                                        job=job,
                                        stock=paper_stock,
                                        quantity_used=job_quantity
                                    )
                                    logger.debug("[stock] Deducted %s %s from %s", job_quantity, paper_stock.unit, paper_stock.name)
                                else:
                                    logger.warning("[stock] Insufficient stock for %s. Available: %s, Required: %s", paper_stock.name, paper_stock.quantity, job_quantity)
                        except (ValueError, TypeError):
                            logger.error("[stock] Invalid quantity: %s", job_data.get('quantity'))
                
                # Handle automatic ink and chemical usage based on templates
                active_templates = UsageTemplate.objects.filter(is_active=True)
                for template in active_templates:
                    try:
                        job_quantity = job_data.get('quantity', '0')
                        job_size = job_data.get('job_size', '')
                        
                        # Calculate usage based on template
                        usage = template.calculate_usage(job_quantity, job_size)
                        
                        if usage > 0 and template.stock.quantity >= usage:
                            template.stock.quantity -= usage
                            template.stock.save()
                            
                            # Record usage
                            StockUsage.objects.create(
                                job=job,
                                stock=template.stock,
                                quantity_used=usage
                            )
                            logger.debug("[stock] Auto-deducted %s %s of %s via template %s", usage, template.stock.unit, template.stock.name, template.name)
                        elif usage > 0:
                            logger.warning("[stock] Insufficient %s for template %s. Available: %s, Required: %s", template.stock.name, template.name, template.stock.quantity, usage)
                    except Exception as e:
                        logger.exception("[stock] Error processing template %s", template.name)
            except Exception as e:
                logger.exception("[stock] Error processing stock deduction")
            
            # Debug: Print created job
            logger.info("[job_entry] Created job: ID=%s, job_no=%s, party_name=%s", job.id, job.job_no, job.party_name)
            
            # Automatically create payment if received amount > 0
            # When a new job is created:
            # - If the customer pays the full job amount at entry, automatically create a payment record and mark the job as Paid (Balance = 0).
            # - If the customer pays a partial amount, record it in the Paid Amount column, and show the remaining amount in the Balance column.
            if job.received > 0:
                # Create a payment record
                payment = Payment.objects.create(
                    user_id=job.party_name,  # Using party_name as user_id for now
                    recorded_by=request.user,
                    amount=job.received,
                    status='approved',  # Auto-approve since it's at job entry
                    approved_by=request.user
                )
                
                # Link the payment to this job
                PaymentJob.objects.create(
                    payment=payment,
                    job=job,
                    amount_applied=job.received
                )
                
                # If fully paid, update job status
                if job.bal_amt <= 0:
                    job.is_fully_paid = True
                    job.payment_type = 'RECEIVED'
                    job.save()
                else:
                    # Update job payment status for partial payments
                    job.update_payment_status()
            
            # Check if it's an AJAX request
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'Job {job.job_no} created successfully',
                    'job_id': job.id,
                    'job_no': job.job_no
                })
            
            # Redirect to job lists page for non-AJAX requests
            return redirect("jobs:job_lists")
            
        except Exception as e:
            # Handle errors
            logger.exception("[job_entry] Error saving job entry")
            
            # Check if it's an AJAX request
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': f"Error saving job entry: {str(e)}"
                })
            
            messages.error(request, f"Error saving job entry: {str(e)}")
            return render(request, "jobs/job_entry_admin.html", {
                "error": f"Error saving job entry: {str(e)}"
            })
    
    return render(request, "jobs/job_entry_admin.html")

@login_required
@staff_required
def job_entry_staff(request):
    if request.method == "POST":
        try:
            # Debug: Print all POST data
            logger.debug("[job_entry_staff] POST data: %s", dict(request.POST))
            
            # Extract form data with correct field mappings
            job_data = {
                'job_no': request.POST.get('job_no_final', request.POST.get('job_no', '')).strip(),
                'date': request.POST.get('date_final', request.POST.get('date')),
                'party_name': request.POST.get('press_name', '').strip(),
                'job_size': request.POST.get('job_size', '').strip(),
                'paper': request.POST.get('paper', '').strip(),
                'quantity': request.POST.get('quantity', '').strip(),
                'job_details': request.POST.get('job_details', '').strip(),
                'ctp': request.POST.get('ctp_by', '').strip(),
                'paper_by': request.POST.get('paper_by', '').strip(),
                'lami_size': request.POST.get('lami_size', '').strip(),
                'enve_size': request.POST.get('enve_size', '').strip(),
                'ctp_no': request.POST.get('ctp_no', '').strip() or None,
                'cost': request.POST.get('printing_cost', '0').strip() or '0',
                'paper_cost': request.POST.get('paper_cost', '0').strip() or '0',
                'lami_cost': request.POST.get('lami_cost', '0').strip() or '0',
                'enve_cost': request.POST.get('enve_cost', '0').strip() or '0',
                'total': request.POST.get('total', '0').strip() or '0',
                'received': request.POST.get('received', '0').strip() or '0',
                'bal_amt': request.POST.get('balance', '0').strip() or '0',
                'payment_type': request.POST.get('payment_type', '').strip(),
                'narration': request.POST.get('narration', '').strip(),
            }
            
            # Validate required fields
            if not job_data.get('job_no', '').strip():
                raise ValueError("Job number is required")
            if not job_data.get('party_name', '').strip():
                raise ValueError("Press name is required")
            if not job_data.get('job_details', '').strip():
                raise ValueError("Job details are required")
            
            # Convert numeric fields to proper types
            for key in ['ctp_no', 'cost', 'paper_cost', 'lami_cost', 'enve_cost', 'total', 'received', 'bal_amt']:
                if job_data[key] is not None and job_data[key] != '':
                    try:
                        if key == 'ctp_no':
                            job_data[key] = int(job_data[key]) if job_data[key] else None
                        else:
                            job_data[key] = float(job_data[key]) if job_data[key] else 0
                    except (ValueError, TypeError):
                        job_data[key] = 0 if key != 'ctp_no' else None
                else:
                    job_data[key] = 0 if key != 'ctp_no' else None
            
            # Set job status based on user type
            if request.user.is_superuser:
                job_data['approval_status'] = "Approved"
            else:
                job_data['approval_status'] = "Pending"
            job_data['created_by'] = request.user
            
            # Link to customer if customer_id is provided
            customer_id = request.POST.get('customer_id', '').strip()
            if customer_id:
                try:
                    if customer_id.isdigit():
                        formatted_customer_id = f"CUST{int(customer_id):03d}"
                        customer_profile = CustomerProfile.objects.get(customer_id=formatted_customer_id)
                    else:
                        customer_profile = CustomerProfile.objects.get(customer_id=customer_id)
                    job_data['customer'] = customer_profile
                except CustomerProfile.DoesNotExist:
                    pass
            
            # Create the job entry
            job = Job.objects.create(**job_data)
            
            # Handle stock deduction for paper
            try:
                paper_name = job_data.get('paper', '')
                if paper_name:
                    paper_stocks = Stock.objects.filter(
                        material_type='paper',
                        name__icontains=paper_name
                    )
                    
                    if paper_stocks.exists():
                        paper_stock = paper_stocks.first()
                        try:
                            job_quantity = int(job_data.get('quantity', '0'))
                            if job_quantity > 0:
                                if paper_stock.quantity >= job_quantity:
                                    paper_stock.quantity -= job_quantity
                                    paper_stock.save()
                                    StockUsage.objects.create(
                                        job=job,
                                        stock=paper_stock,
                                        quantity_used=job_quantity
                                    )
                        except (ValueError, TypeError):
                            pass
                
                # Handle automatic ink and chemical usage based on templates
                active_templates = UsageTemplate.objects.filter(is_active=True)
                for template in active_templates:
                    try:
                        job_quantity = job_data.get('quantity', '0')
                        job_size = job_data.get('job_size', '')
                        usage = template.calculate_usage(job_quantity, job_size)
                        
                        if usage > 0 and template.stock.quantity >= usage:
                            template.stock.quantity -= usage
                            template.stock.save()
                            StockUsage.objects.create(
                                job=job,
                                stock=template.stock,
                                quantity_used=usage
                            )
                    except Exception:
                        pass
            except Exception:
                pass
            
            if job.received > 0:
                payment = Payment.objects.create(
                    user_id=job.party_name,
                    recorded_by=request.user,
                    amount=job.received,
                    status='approved' if request.user.is_superuser else 'pending',
                    approved_by=request.user if request.user.is_superuser else None
                )
                
                PaymentJob.objects.create(
                    payment=payment,
                    job=job,
                    amount_applied=job.received
                )
                
                if job.bal_amt <= 0:
                    job.is_fully_paid = True
                    job.payment_type = 'RECEIVED'
                    job.save()
                else:
                    job.update_payment_status()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'Job {job.job_no} created successfully',
                    'job_id': job.id,
                    'job_no': job.job_no
                })
            
            return redirect("jobs:job_lists_staff")
            
        except Exception as e:
            logger.exception("[job_entry_staff] Error saving job entry")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': f"Error saving job entry: {str(e)}"
                })
            
            messages.error(request, f"Error saving job entry: {str(e)}")
            return render(request, "jobs/job_entry_staff.html", {
                "error": f"Error saving job entry: {str(e)}"
            })
    
    return render(request, "jobs/job_entry_staff.html")
@login_required
@admin_required
def job_lists(request):
    """Display a table of all job entries with filtering, edit and delete functionality"""
    # Get filter parameters
    search = request.GET.get('search', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    payment_type = request.GET.get('payment_type', '')
    payment_status = request.GET.get('payment_status', '')
    balance_status = request.GET.get('balance_status', '')
    job_size = request.GET.get('job_size', '')
    sort_field = request.GET.get('sort', 'job_no')
    sort_direction = request.GET.get('direction', 'desc')  # Default to descending
    
    # Start with all jobs (both pending and approved) for admin
    jobs = Job.objects.select_related('customer', 'created_by').prefetch_related('stock_usages')
    logger.debug("[job_lists] Total jobs: %s", jobs.count())
    
    # Apply filters
    if search:
        jobs = jobs.filter(
            Q(job_no__icontains=search) |
            Q(party_name__icontains=search) |
            Q(job_details__icontains=search)
        )
    
    if date_from:
        jobs = jobs.filter(date__gte=date_from)
    
    if date_to:
        jobs = jobs.filter(date__lte=date_to)
    
    if payment_type:
        jobs = jobs.filter(payment_type__icontains=payment_type)
    
    if job_size:
        jobs = jobs.filter(job_size__icontains=job_size)
    
    # Payment status filter
    if payment_status:
        if payment_status == 'paid':
            jobs = jobs.filter(bal_amt__lte=0)
        elif payment_status == 'partial':
            jobs = jobs.filter(received__gt=0, bal_amt__gt=0)
        elif payment_status == 'unpaid':
            jobs = jobs.filter(received__lte=0, bal_amt__gt=0)
    
    # Balance status filter
    if balance_status:
        if balance_status == 'has_balance':
            jobs = jobs.filter(bal_amt__gt=0)
        elif balance_status == 'no_balance':
            jobs = jobs.filter(bal_amt__lte=0)
    
    # Apply sorting
    if sort_field in ['job_no', 'date', 'party_name', 'job_size', 'paper', 'quantity', 'total', 'received', 'bal_amt', 'payment_type']:
        # Special handling for job_no to sort numerically
        if sort_field == 'job_no':
            order_by_field = 'job_no_int'
            jobs = jobs.annotate(job_no_int=Cast(Substr('job_no', 4), output_field=IntegerField()))
        else:
            order_by_field = sort_field
            
        # Apply direction
        if sort_direction == 'desc':
            order_by_field = f'-{order_by_field}'
            
        # Apply ordering with tiebreakers
        jobs = jobs.order_by(order_by_field, '-date', '-id')
    else:
        # Default sorting by job number descending
        jobs = jobs.annotate(job_no_int=Cast(Substr('job_no', 4), output_field=IntegerField())).order_by('-job_no_int', '-date', '-id')
    
    # Get unique values for filter dropdowns
    payment_types = Job.objects.values_list('payment_type', flat=True).distinct().exclude(payment_type='')
    job_sizes = Job.objects.values_list('job_size', flat=True).distinct().exclude(job_size='')
    
    # Debug: Print final job count
    final_jobs = list(jobs)
    logger.debug("[job_lists] Final jobs count: %s", len(final_jobs))
    if final_jobs:
        logger.debug("[job_lists] Latest job: %s - %s", final_jobs[0].job_no, final_jobs[0].party_name)
    
    context = {
        'jobs': jobs,
        'search': search,
        'date_from': date_from,
        'date_to': date_to,
        'payment_type': payment_type,
        'payment_status': payment_status,
        'balance_status': balance_status,
        'selected_job_size': job_size,
        'payment_types': payment_types,
        'job_sizes': job_sizes,
        'total_jobs': jobs.count(),
    }
    
    # For admin users, we pass just "jobs/job_lists_admin.html" to get_template_path
    # which will correctly resolve to "admin/jobs/job_lists_admin.html"
    return render(request, get_template_path("jobs/job_lists_admin.html", request.user), context)


@login_required
def job_lists_staff(request):
    """Display a table of all job entries for staff with sorting functionality"""
    # Get sorting parameters
    sort_field = request.GET.get('sort', 'job_no')
    sort_direction = request.GET.get('direction', 'desc')  # Default to descending
    
    # Start with all jobs (both pending and approved) for staff
    jobs = Job.objects.select_related('customer', 'created_by').prefetch_related('stock_usages')
    logger.debug("[job_lists_staff] Total jobs: %s", jobs.count())
    
    # Apply sorting
    if sort_field in ['job_no', 'date', 'party_name', 'job_size', 'paper', 'quantity', 'total', 'received', 'bal_amt', 'payment_type']:
        # Special handling for job_no to sort numerically
        if sort_field == 'job_no':
            order_by_field = 'job_no_int'
            jobs = jobs.annotate(job_no_int=Cast(Substr('job_no', 4), output_field=IntegerField()))
        else:
            order_by_field = sort_field
            
        # Apply direction
        if sort_direction == 'desc':
            order_by_field = f'-{order_by_field}'
            
        # Apply ordering with tiebreakers
        jobs = jobs.order_by(order_by_field, '-date', '-id')
    else:
        # Default sorting by job number descending
        jobs = jobs.annotate(job_no_int=Cast(Substr('job_no', 4), output_field=IntegerField())).order_by('-job_no_int', '-date', '-id')
    
    # Get unique values for filter dropdowns
    payment_types = Job.objects.values_list('payment_type', flat=True).distinct().exclude(payment_type='')
    job_sizes = Job.objects.values_list('job_size', flat=True).distinct().exclude(job_size='')
    
    # Debug: Print final job count
    final_jobs = list(jobs)
    logger.debug("[job_lists_staff] Final jobs count: %s", len(final_jobs))
    if final_jobs:
        logger.debug("[job_lists_staff] Latest job: %s - %s", final_jobs[0].job_no, final_jobs[0].party_name)
    
    # Staff will only see their submitted jobs (pending + approved)
    # Filter jobs to only show those created by the current staff user
    jobs = jobs.filter(created_by=request.user)
    
    context = {
        'jobs': jobs,
        'payment_types': payment_types,
        'job_sizes': job_sizes,
        'total_jobs': jobs.count(),
    }
    
    # For staff users, use the staff-specific template
    return render(request, "jobs/job_lists_staff.html", context)


@login_required
def job_lists_customer(request):
    """Display a table of all job entries for customer with sorting functionality"""
    # Get sorting parameters
    sort_field = request.GET.get('sort', 'job_no')
    sort_direction = request.GET.get('direction', 'desc')  # Default to descending
    
    # Get customer press name from customer profile
    try:
        customer_profile = CustomerProfile.objects.get(user=request.user)
        press_name = customer_profile.press_name
    except CustomerProfile.DoesNotExist:
        press_name = request.user.username
    
    # Start with approved jobs for this customer
    jobs = Job.objects.select_related('customer', 'created_by').prefetch_related('stock_usages').filter(
        party_name=press_name, approval_status="Approved"
    )
    
    # Apply sorting
    if sort_field in ['job_no', 'date', 'party_name', 'job_size', 'paper', 'quantity', 'total', 'received', 'bal_amt', 'payment_type']:
        # Special handling for job_no to sort numerically
        if sort_field == 'job_no':
            order_by_field = 'job_no_int'
            jobs = jobs.annotate(job_no_int=Cast(Substr('job_no', 4), output_field=IntegerField()))
        else:
            order_by_field = sort_field
            
        # Apply direction
        if sort_direction == 'desc':
            order_by_field = f'-{order_by_field}'
            
        # Apply ordering with tiebreakers
        jobs = jobs.order_by(order_by_field, '-date', '-id')
    else:
        # Default sorting by job number descending
        jobs = jobs.annotate(job_no_int=Cast(Substr('job_no', 4), output_field=IntegerField())).order_by('-job_no_int', '-date', '-id')
    
    # Get unique values for filter dropdowns
    payment_types = Job.objects.values_list('payment_type', flat=True).distinct().exclude(payment_type='')
    job_sizes = Job.objects.values_list('job_size', flat=True).distinct().exclude(job_size='')
    
    # Calculate summary information
    total_balance = sum(job.bal_amt for job in jobs)
    
    # Get the most recent payment
    recent_payment = Payment.objects.filter(user_id=customer_profile.customer_id).order_by('-created_at').first()
    recent_payment_amount = recent_payment.amount if recent_payment else 0
    
    # Remaining balance is the same as total balance (total outstanding amount)
    # The term "remaining balance" here refers to the total amount still owed by the customer
    remaining_balance = total_balance
    
    context = {
        'jobs': jobs,
        'payment_types': payment_types,
        'job_sizes': job_sizes,
        'total_jobs': jobs.count(),
        'total_balance': total_balance,
        'recent_payment_amount': recent_payment_amount,
        'remaining_balance': remaining_balance,
        'user': request.user,  # Explicitly pass the user object to the template
        'customer_id': customer_profile.customer_id,  # Add customer_id to context
    }
    
    # For customers, we need to use the specific customer template
    # Check if user is a customer (not admin or staff)
    if not (request.user.is_superuser or request.user.groups.filter(name="Staff").exists() or request.user.groups.filter(name="Admin").exists()):
        # Customer user - use the customer-specific template
        template_path = "jobs/job_lists_customer.html"
    else:
        # For admin/staff, use the regular job_lists template
        template_path = "jobs/job_lists.html"
    
    return render(request, template_path, context)


def test_sorting(request):
    """Test sorting functionality"""
    return render(request, "test_sorting.html")


def test_sorting_params(request):
    """Test view to check sorting parameters"""
    sort_by = request.GET.get('sort', 'NOT_SET')
    direction = request.GET.get('direction', 'NOT_SET')
    
    context = {
        'sort_by': sort_by,
        'direction': direction,
        'get_params': request.GET.dict()
    }
    
    return render(request, "test_sorting.html", context)


def test_sorting_fixed(request):
    """Test view for the fixed sorting implementation"""
    return render(request, "test_sorting_fixed.html")


@login_required
@admin_required
def edit_job(request, job_id):
    """Edit an existing job"""
    job = get_object_or_404(Job, id=job_id)
    
    if request.method == "POST":
        try:
            # Extract form data
            job.job_no = request.POST.get('job_no', job.job_no)
            job.date = request.POST.get('date')
            job.party_name = request.POST.get('press_name', '')
            job.job_size = request.POST.get('job_size', '')
            job.paper = request.POST.get('paper', '')
            job.quantity = request.POST.get('quantity', '')
            job.job_details = request.POST.get('job_details', '')
            job.ctp = request.POST.get('ctp_by', '')
            job.paper_by = request.POST.get('paper_by', '')
            job.lami_size = request.POST.get('lami_size', '')
            job.enve_size = request.POST.get('enve_size', '')
            job.ctp_no = request.POST.get('ctp_no') or None
            job.cost = request.POST.get('printing_cost', 0) or 0
            job.paper_cost = request.POST.get('paper_cost', 0) or 0
            job.lami_cost = request.POST.get('lami_cost', 0) or 0
            job.enve_cost = request.POST.get('enve_cost', 0) or 0
            job.total = request.POST.get('total', 0) or 0
            job.received = request.POST.get('received', 0) or 0
            job.bal_amt = request.POST.get('balance', 0) or 0
            job.payment_type = request.POST.get('payment_type', '')
            job.narration = request.POST.get('narration', '')
            
            # For admin users, automatically approve the job when editing
            # Admin jobs are auto-approved
            job.approval_status = "Approved"
            
            # Convert numeric fields to proper types
            numeric_fields = ['ctp_no', 'cost', 'paper_cost', 'lami_cost', 'enve_cost', 'total', 'received', 'bal_amt']
            for field in numeric_fields:
                value = getattr(job, field)
                if value is not None:
                    try:
                        if field == 'ctp_no':
                            setattr(job, field, int(value) if value else None)
                        else:
                            setattr(job, field, float(value) if value else 0)
                    except (ValueError, TypeError):
                        setattr(job, field, 0 if field != 'ctp_no' else None)
            
            job.save()
            messages.success(request, f"Job '{job.job_no}' updated successfully and approved for customer viewing.")
            return redirect("jobs:job_lists")
            
        except Exception as e:
            messages.error(request, f"Error updating job: {str(e)}")
    
    context = {
        'job': job,
        'is_edit': True
    }
    return render(request, "jobs/job_entry_admin.html", context)


@login_required
@admin_required
def delete_job(request, job_id):
    """Delete a job (move to DeletedJob)"""
    # Log request details for debugging
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Delete job request: job_id={job_id}, method={request.method}")
    
    job = get_object_or_404(Job, id=job_id)
    
    if request.method == "POST":
        try:
            # Create a backup in DeletedJob
            deleted_job = DeletedJob.objects.create(
                date=job.date,
                party_name=job.party_name,
                job_size=job.job_size,
                paper=job.paper,
                quantity=job.quantity,
                total=job.total,
                payment_type=job.payment_type,
                job_details=job.job_details,
                ctp=job.ctp,
                paper_by=job.paper_by,
                narration=job.narration,
                lami_size=job.lami_size,
                enve_size=job.enve_size,
                ctp_no=job.ctp_no,
                cost=job.cost,
                paper_cost=job.paper_cost,
                lami_cost=job.lami_cost,
                enve_cost=job.enve_cost,
                received=job.received,
                bal_amt=job.bal_amt,
                approval_status=job.approval_status,
                created_by=job.created_by.username if job.created_by else None,
                customer=job.customer.customer_id if job.customer else None,
                is_fully_paid=job.is_fully_paid,
                job_no=job.job_no,
            )
            
            job_no = job.job_no or f"Job {job.id}"
            job.delete()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f"Job '{job_no}' has been moved to the recycle bin successfully."
                })
            
            messages.success(request, f"Job '{job_no}' has been moved to the recycle bin successfully.")
            return redirect("jobs:job_lists")
            
        except Exception as e:
            # Log the specific error for debugging
            import logging
            import traceback
            logger = logging.getLogger(__name__)
            logger.error(f"Error deleting job {job_id}: {str(e)}", exc_info=True)
            
            error_msg = f"Error deleting job: {str(e)}"
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': error_msg
                })
            messages.error(request, error_msg)
            return redirect("jobs:job_lists")
    
    # If not POST request, redirect to job lists
    return redirect("jobs:job_lists")


@login_required
@admin_required
def bulk_delete_jobs(request):
    """Delete multiple jobs at once"""
    try:
        # Log request details for debugging
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Bulk delete request: method={request.method}, content_type={request.content_type}")
        logger.info(f"POST data keys: {list(request.POST.keys())}")
        logger.info(f"POST data: {dict(request.POST)}")
        logger.info(f"FILES data: {dict(request.FILES)}")
        
        # Check if user is admin or staff
        from core.template_utils import is_admin, is_staff_user
        if not (is_admin(request.user) or is_staff_user(request.user)):
            error_msg = "You don't have permission to delete jobs."
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': error_msg
                })
            messages.error(request, error_msg)
            return redirect('accounts:login')
            
        if request.method == "POST":
            # Try different ways to get job_ids
            job_ids = request.POST.getlist('job_ids')
            logger.info(f"Job IDs from POST.getlist: {job_ids}")
            
            # Also try getting from POST directly
            if not job_ids:
                job_ids_str = request.POST.get('job_ids')
                if job_ids_str:
                    job_ids = [job_ids_str]
                    logger.info(f"Job IDs from POST.get: {job_ids}")
            
            if job_ids:
                # Convert to integers and filter out invalid ones
                valid_job_ids = []
                for job_id in job_ids:
                    try:
                        if isinstance(job_id, str) and job_id.isdigit():
                            valid_job_ids.append(int(job_id))
                        elif isinstance(job_id, int):
                            valid_job_ids.append(job_id)
                    except (ValueError, TypeError) as e:
                        logger.error(f"Invalid job ID: {job_id}, error: {e}")
                
                logger.info(f"Valid job IDs: {valid_job_ids}")
                
                if valid_job_ids:
                    deleted_count = 0
                    failed_count = 0
                    failed_jobs = []
                    
                    for job_id in valid_job_ids:
                        try:
                            job = Job.objects.get(id=job_id)
                            # Create a backup in DeletedJob
                            deleted_job = DeletedJob.objects.create(
                                date=job.date,
                                party_name=job.party_name,
                                job_size=job.job_size,
                                paper=job.paper,
                                quantity=job.quantity,
                                total=job.total,
                                payment_type=job.payment_type,
                                job_details=job.job_details,
                                ctp=job.ctp,
                                paper_by=job.paper_by,
                                narration=job.narration,
                                lami_size=job.lami_size,
                                enve_size=job.enve_size,
                                ctp_no=job.ctp_no,
                                cost=job.cost,
                                paper_cost=job.paper_cost,
                                lami_cost=job.lami_cost,
                                enve_cost=job.enve_cost,
                                received=job.received,
                                bal_amt=job.bal_amt,
                                approval_status=job.approval_status,
                                created_by=job.created_by.username if job.created_by else None,
                                customer=job.customer.customer_id if job.customer else None,
                                is_fully_paid=job.is_fully_paid,
                                job_no=job.job_no,
                            )
                            job.delete()
                            deleted_count += 1
                        except Job.DoesNotExist:
                            failed_count += 1
                            failed_jobs.append(f"Job ID {job_id} not found")
                        except Exception as e:
                            failed_count += 1
                            failed_jobs.append(f"Job ID {job_id}: {str(e)}")
                            # Log the specific error for debugging
                            import logging
                            logger = logging.getLogger(__name__)
                            logger.error(f"Error deleting job {job_id}: {str(e)}", exc_info=True)
                    
                    # Prepare response message
                    if deleted_count > 0 and failed_count == 0:
                        message = f"Successfully moved {deleted_count} job{'s' if deleted_count != 1 else ''} to the recycle bin."
                    elif deleted_count > 0 and failed_count > 0:
                        message = f"Moved {deleted_count} job{'s' if deleted_count != 1 else ''} to the recycle bin. Failed to delete {failed_count} job{'s' if failed_count != 1 else ''}."
                    else:
                        message = f"Failed to delete {failed_count} job{'s' if failed_count != 1 else ''}."
                    
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': deleted_count > 0,
                            'message': message,
                            'details': {
                                'deleted_count': deleted_count,
                                'failed_count': failed_count,
                                'failed_jobs': failed_jobs
                            }
                        })
                    
                    if deleted_count > 0:
                        messages.success(request, message)
                    else:
                        messages.error(request, message)
                else:
                    error_msg = "No valid job IDs provided for deletion."
                    logger.error(error_msg)
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': error_msg
                        })
                    messages.error(request, error_msg)
            else:
                error_msg = "No jobs were selected for deletion."
                logger.error(f"{error_msg} POST data: {dict(request.POST)}")
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': error_msg
                    })
                messages.error(request, error_msg)
        
        return redirect('jobs:job_lists')
    except Exception as e:
        # Handle any unexpected errors
        import traceback
        error_msg = f"An unexpected error occurred: {str(e)}"
        logger.exception("[bulk_delete_jobs] Unexpected error")
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': error_msg
            })
        messages.error(request, error_msg)
        return redirect('jobs:job_lists')


@login_required
@staff_required
def bulk_mark_completed(request):
    """Mark multiple jobs as completed"""
    if request.method == "POST":
        job_ids = request.POST.getlist('job_ids')
        if job_ids:
            updated_count = 0
            failed_count = 0
            failed_jobs = []
            
            for job_id in job_ids:
                try:
                    job = Job.objects.get(id=job_id)
                    # Mark job as completed by setting payment type to "RECEIVED"
                    # and received amount to total amount
                    job.payment_type = "RECEIVED"
                    job.received = job.total
                    job.bal_amt = 0
                    job.save()
                    updated_count += 1
                except Job.DoesNotExist:
                    failed_count += 1
                    failed_jobs.append(f"Job ID {job_id} not found")
                except Exception as e:
                    failed_count += 1
                    failed_jobs.append(f"Job ID {job_id}: {str(e)}")
            
            # Prepare response message
            if updated_count > 0 and failed_count == 0:
                message = f"Successfully marked {updated_count} job{'s' if updated_count != 1 else ''} as completed."
            elif updated_count > 0 and failed_count > 0:
                message = f"Marked {updated_count} job{'s' if updated_count != 1 else ''} as completed. Failed to update {failed_count} job{'s' if failed_count != 1 else ''}."
            else:
                message = f"Failed to mark {failed_count} job{'s' if failed_count != 1 else ''} as completed."
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': updated_count > 0,
                    'message': message,
                    'details': {
                        'updated_count': updated_count,
                        'failed_count': failed_count,
                        'failed_jobs': failed_jobs
                    }
                })
            
            if updated_count > 0:
                messages.success(request, message)
            else:
                messages.error(request, message)
        else:
            error_msg = "No jobs were selected to mark as completed."
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': error_msg
                })
            messages.error(request, error_msg)
    
    return redirect('jobs:job_lists')


@login_required
def customer_bulk_mark_completed(request):
    """Allow customers to mark their own jobs as completed"""
    if request.method == "POST":
        job_ids = request.POST.getlist('job_ids')
        if job_ids:
            updated_count = 0
            failed_count = 0
            failed_jobs = []
            
            # Filter jobs to only those belonging to the current customer
            customer_id = request.user.username  # This should be CUST001, CUST002, etc.
            customer_jobs = Job.objects.filter(party_name=customer_id)
            
            for job_id in job_ids:
                try:
                    job = customer_jobs.get(id=job_id)
                    # Mark job as completed by setting payment type to "RECEIVED"
                    # and received amount to total amount
                    job.payment_type = "RECEIVED"
                    job.received = job.total
                    job.bal_amt = 0
                    job.save()
                    updated_count += 1
                except Job.DoesNotExist:
                    failed_count += 1
                    failed_jobs.append(f"Job ID {job_id} not found or does not belong to you")
                except Exception as e:
                    failed_count += 1
                    failed_jobs.append(f"Job ID {job_id}: {str(e)}")
            
            # Prepare response message
            if updated_count > 0 and failed_count == 0:
                message = f"Successfully marked {updated_count} job{'s' if updated_count != 1 else ''} as completed."
            elif updated_count > 0 and failed_count > 0:
                message = f"Marked {updated_count} job{'s' if updated_count != 1 else ''} as completed. Failed to update {failed_count} job{'s' if failed_count != 1 else ''}."
            else:
                message = f"Failed to mark {failed_count} job{'s' if failed_count != 1 else ''} as completed."
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': updated_count > 0,
                    'message': message,
                    'details': {
                        'updated_count': updated_count,
                        'failed_count': failed_count,
                        'failed_jobs': failed_jobs
                    }
                })
            
            if updated_count > 0:
                messages.success(request, message)
            else:
                messages.error(request, message)
        else:
            error_msg = "No jobs were selected to mark as completed."
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': error_msg
                })
            messages.error(request, error_msg)
    
    # Redirect customers to their job entries page
    return redirect('accounts:job_entries')


@login_required
@admin_required
def recycle_bin(request):
    """Display deleted jobs in recycle bin"""
    deleted_jobs = DeletedJob.objects.all().order_by('-deleted_at')
    # Calculate recent deleted jobs (last 7 days)
    from django.utils import timezone
    seven_days_ago = timezone.now() - timedelta(days=7)
    recent_deleted = DeletedJob.objects.filter(deleted_at__gte=seven_days_ago).count()
    
    context = {
        'deleted_jobs': deleted_jobs,
        'total_deleted': deleted_jobs.count(),
        'recent_deleted': recent_deleted
    }
    
    return render(request, get_template_path("jobs/recycle_bin.html", request.user), context)


@login_required
@admin_required
def restore_job(request, deleted_job_id):
    """Restore a job from recycle bin"""
    deleted_job = get_object_or_404(DeletedJob, id=deleted_job_id)
    
    if request.method == "POST":
        try:
            # Generate new job number
            latest_job = Job.objects.exclude(job_no__isnull=True).exclude(job_no='').order_by('-id').first()
            if latest_job and latest_job.job_no:
                try:
                    if latest_job.job_no.startswith('JOB'):
                        last_number = int(latest_job.job_no[3:])
                    else:
                        last_number = int(latest_job.job_no)
                    next_number = last_number + 1
                except (ValueError, TypeError):
                    next_number = 1
            else:
                next_number = 1
            
            # Create a new job from the deleted job data
            restored_job = Job.objects.create(
                job_no=deleted_job.job_no or f"JOB{next_number:03d}",
                date=deleted_job.date,
                party_name=deleted_job.party_name,
                job_size=deleted_job.job_size,
                paper=deleted_job.paper,
                quantity=deleted_job.quantity,
                total=deleted_job.total,
                payment_type=deleted_job.payment_type,
                job_details=deleted_job.job_details,
                ctp=deleted_job.ctp,
                paper_by=deleted_job.paper_by,
                narration=deleted_job.narration,
                lami_size=deleted_job.lami_size,
                enve_size=deleted_job.enve_size,
                ctp_no=deleted_job.ctp_no,
                cost=deleted_job.cost,
                paper_cost=deleted_job.paper_cost,
                lami_cost=deleted_job.lami_cost,
                enve_cost=deleted_job.enve_cost,
                received=deleted_job.received,
                bal_amt=deleted_job.bal_amt,
                approval_status=deleted_job.approval_status,
                is_fully_paid=deleted_job.is_fully_paid,
            )
            
            # Restore customer relationship if it existed
            if deleted_job.customer:
                try:
                    customer_profile = CustomerProfile.objects.get(customer_id=deleted_job.customer)
                    restored_job.customer = customer_profile
                    restored_job.save()
                except CustomerProfile.DoesNotExist:
                    pass  # Customer no longer exists, leave as None
            
            # Delete from recycle bin
            deleted_job.delete()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f"Job restored successfully as {restored_job.job_no}."
                })
            
            messages.success(request, f"Job restored successfully as {restored_job.job_no}.")
            return redirect("jobs:recycle_bin")
            
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': f"Error restoring job: {str(e)}"
                })
            messages.error(request, f"Error restoring job: {str(e)}")
    
    return redirect("jobs:recycle_bin")


@login_required
@admin_required
def permanent_delete_job(request, deleted_job_id):
    """Permanently delete a job from recycle bin"""
    deleted_job = get_object_or_404(DeletedJob, id=deleted_job_id)
    
    if request.method == "POST":
        try:
            job_info = f"{deleted_job.party_name} - {deleted_job.job_details[:50]}"
            deleted_job.delete()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f"Job permanently deleted: {job_info}"
                })
            
            return redirect("jobs:recycle_bin")
            
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': f"Error permanently deleting job: {str(e)}"
                })
            messages.error(request, f"Error permanently deleting job: {str(e)}")
    
    return redirect("jobs:recycle_bin")


@login_required
@admin_required
def bulk_restore_jobs(request):
    """Restore multiple jobs from recycle bin"""
    if request.method == "POST":
        job_ids = request.POST.getlist('job_ids')
        
        # Debug logging
        logger.debug("[bulk_restore_jobs] Received job_ids: %s", job_ids)
        
        if job_ids:
            restored_count = 0
            for job_id in job_ids:
                try:
                    deleted_job = DeletedJob.objects.get(id=job_id)
                    
                    # Generate new job number
                    latest_job = Job.objects.exclude(job_no__isnull=True).exclude(job_no='').order_by('-id').first()
                    if latest_job and latest_job.job_no:
                        try:
                            if latest_job.job_no.startswith('JOB'):
                                last_number = int(latest_job.job_no[3:])
                            else:
                                last_number = int(latest_job.job_no)
                            next_number = last_number + 1
                        except (ValueError, TypeError):
                            next_number = 1
                    else:
                        next_number = 1
                    
                    # Create restored job
                    restored_job = Job.objects.create(
                        job_no=deleted_job.job_no or f"JOB{next_number + restored_count:03d}",
                        date=deleted_job.date,
                        party_name=deleted_job.party_name,
                        job_size=deleted_job.job_size,
                        paper=deleted_job.paper,
                        quantity=deleted_job.quantity,
                        total=deleted_job.total,
                        payment_type=deleted_job.payment_type,
                        job_details=deleted_job.job_details,
                        ctp=deleted_job.ctp,
                        paper_by=deleted_job.paper_by,
                        narration=deleted_job.narration,
                        lami_size=deleted_job.lami_size,
                        enve_size=deleted_job.enve_size,
                        ctp_no=deleted_job.ctp_no,
                        cost=deleted_job.cost,
                        paper_cost=deleted_job.paper_cost,
                        lami_cost=deleted_job.lami_cost,
                        enve_cost=deleted_job.enve_cost,
                        received=deleted_job.received,
                        bal_amt=deleted_job.bal_amt,
                        approval_status=deleted_job.approval_status,
                        is_fully_paid=deleted_job.is_fully_paid,
                    )
                    
                    # Restore customer relationship if it existed
                    if deleted_job.customer:
                        try:
                            customer_profile = CustomerProfile.objects.get(customer_id=deleted_job.customer)
                            restored_job.customer = customer_profile
                            restored_job.save()
                        except CustomerProfile.DoesNotExist:
                            pass  # Customer no longer exists, leave as None
                    
                    deleted_job.delete()
                    restored_count += 1
                except DeletedJob.DoesNotExist:
                    pass
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'{restored_count} job{"s" if restored_count != 1 else ""} restored successfully.'
                })
            
            if restored_count == 1:
                messages.success(request, "1 job was restored successfully.")
            else:
                messages.success(request, f"{restored_count} jobs were restored successfully.")
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'No jobs were selected for restoration.'
                })
            messages.error(request, "No jobs were selected for restoration.")
    
    return redirect('jobs:recycle_bin')


@login_required
@admin_required
def bulk_permanent_delete_jobs(request):
    """Permanently delete multiple jobs from recycle bin"""
    if request.method == "POST":
        job_ids = request.POST.getlist('job_ids')
        
        # Debug logging
        logger.debug("[bulk_permanent_delete_jobs] Received job_ids: %s", job_ids)
        
        if job_ids:
            deleted_count = 0
            for job_id in job_ids:
                try:
                    deleted_job = DeletedJob.objects.get(id=job_id)
                    deleted_job.delete()
                    deleted_count += 1
                except DeletedJob.DoesNotExist:
                    pass
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'{deleted_count} job{"s" if deleted_count != 1 else ""} permanently deleted.'
                })
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'No jobs were selected for deletion.'
                })
            messages.error(request, "No jobs were selected for deletion.")
    
    return redirect('jobs:recycle_bin')


@login_required
@admin_required
def export_pdf(request):
    """Export job lists to PDF format"""
    if not REPORTLAB_AVAILABLE:
        return JsonResponse({
            'error': 'PDF export not available. Please install reportlab: pip install reportlab'
        }, status=500)
    
    try:
        # Get the same filters as job_lists view
        search = request.GET.get('search', '')
        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')
        payment_type = request.GET.get('payment_type', '')
        payment_status = request.GET.get('payment_status', '')
        balance_status = request.GET.get('balance_status', '')
        job_size = request.GET.get('job_size', '')
        selected_jobs = request.GET.getlist('selected_jobs')
        
        # Start with all jobs or selected jobs
        if selected_jobs:
            jobs = Job.objects.filter(id__in=selected_jobs)
        else:
            jobs = Job.objects.all()
        
        # Apply the same filters as job_lists view
        if search:
            jobs = jobs.filter(
                Q(job_no__icontains=search) |
                Q(party_name__icontains=search) |
                Q(job_details__icontains=search)
            )
        
        if date_from:
            jobs = jobs.filter(date__gte=date_from)
        
        if date_to:
            jobs = jobs.filter(date__lte=date_to)
        
        if payment_type:
            jobs = jobs.filter(payment_type__icontains=payment_type)
        
        if job_size:
            jobs = jobs.filter(job_size__icontains=job_size)
        
        if payment_status:
            if payment_status == 'paid':
                jobs = jobs.filter(bal_amt__lte=0)
            elif payment_status == 'partial':
                jobs = jobs.filter(received__gt=0, bal_amt__gt=0)
            elif payment_status == 'unpaid':
                jobs = jobs.filter(received__lte=0, bal_amt__gt=0)
        
        if balance_status:
            if balance_status == 'has_balance':
                jobs = jobs.filter(bal_amt__gt=0)
            elif balance_status == 'no_balance':
                jobs = jobs.filter(bal_amt__lte=0)
        
        # Sequential sorting
        jobs = jobs.annotate(job_no_int=Cast(Substr('job_no', 4), output_field=IntegerField())).order_by('job_no_int', '-date', '-id')
        
        # Create PDF
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        
        # Build PDF content
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1  # Center alignment
        )
        story.append(Paragraph("Job Lists Report", title_style))
        story.append(Paragraph(f"Generated on: {timezone.now().strftime('%B %d, %Y at %I:%M %p')}", styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Summary
        story.append(Paragraph(f"Total Jobs: {jobs.count()}", styles['Normal']))
        story.append(Spacer(1, 20))
        
        if jobs.exists():
            # Table data
            data = [[
                'Job No.', 'Date', 'Party Name', 'Job Size', 'Paper', 'Quantity', 
                'Total', 'Received', 'Balance', 'Payment'
            ]]
            
            for job in jobs:
                data.append([
                    job.job_no or 'N/A',
                    job.date.strftime('%m/%d/%Y') if job.date else 'N/A',
                    job.party_name[:20] + '...' if len(job.party_name) > 20 else job.party_name,
                    job.job_size[:15] + '...' if len(job.job_size) > 15 else job.job_size,
                    job.paper[:15] + '...' if len(job.paper) > 15 else job.paper,
                    job.quantity,
                    f"₹{job.total:.0f}",
                    f"₹{job.received:.0f}",
                    f"₹{job.bal_amt:.0f}",
                    job.payment_type[:10] + '...' if len(job.payment_type) > 10 else job.payment_type
                ])
            
            # Create table
            table = Table(data, repeatRows=1)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
        else:
            story.append(Paragraph("No jobs found matching the criteria.", styles['Normal']))
        
        # Build PDF
        doc.build(story)
        
        # Return PDF response
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="job-lists-{timezone.now().strftime("%Y%m%d")}.pdf"'
        
        return response
        
    except Exception as e:
        return JsonResponse({'error': f'Failed to generate PDF: {str(e)}'}, status=500)


@login_required
@admin_required
def export_excel(request):
    """Export job lists to Excel format"""
    if not OPENPYXL_AVAILABLE:
        return JsonResponse({
            'error': 'Excel export not available. Please install openpyxl: pip install openpyxl'
        }, status=500)
    
    try:
        # Get the same filters as job_lists view
        search = request.GET.get('search', '')
        date_from = request.GET.get('date_from', '')
        date_to = request.GET.get('date_to', '')
        payment_type = request.GET.get('payment_type', '')
        payment_status = request.GET.get('payment_status', '')
        balance_status = request.GET.get('balance_status', '')
        job_size = request.GET.get('job_size', '')
        selected_jobs = request.GET.getlist('selected_jobs')
        
        # Start with all jobs or selected jobs
        if selected_jobs:
            jobs = Job.objects.filter(id__in=selected_jobs)
        else:
            jobs = Job.objects.all()
        
        # Apply the same filters as job_lists view
        if search:
            jobs = jobs.filter(
                Q(job_no__icontains=search) |
                Q(party_name__icontains=search) |
                Q(job_details__icontains=search)
            )
        
        if date_from:
            jobs = jobs.filter(date__gte=date_from)
        
        if date_to:
            jobs = jobs.filter(date__lte=date_to)
        
        if payment_type:
            jobs = jobs.filter(payment_type__icontains=payment_type)
        
        if job_size:
            jobs = jobs.filter(job_size__icontains=job_size)
        
        if payment_status:
            if payment_status == 'paid':
                jobs = jobs.filter(bal_amt__lte=0)
            elif payment_status == 'partial':
                jobs = jobs.filter(received__gt=0, bal_amt__gt=0)
            elif payment_status == 'unpaid':
                jobs = jobs.filter(received__lte=0, bal_amt__gt=0)
        
        if balance_status:
            if balance_status == 'has_balance':
                jobs = jobs.filter(bal_amt__gt=0)
            elif balance_status == 'no_balance':
                jobs = jobs.filter(bal_amt__lte=0)
        
        # Sequential sorting
        jobs = jobs.annotate(job_no_int=Cast(Substr('job_no', 4), output_field=IntegerField())).order_by('job_no_int', '-date', '-id')
        
        # Create Excel workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Job Lists"
        
        # Header style
        header_font = Font(bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center')
        
        # Headers
        headers = [
            'Job No.', 'Date', 'Party Name', 'Job Size', 'Paper', 'Quantity',
            'Total', 'Received', 'Balance', 'Payment Type', 'Job Details',
            'CTP', 'Paper By', 'CTP No.', 'Printing Cost', 'Paper Cost',
            'Lamination Cost', 'Envelope Cost', 'Narration'
        ]
        
        # Write headers
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
        
        # Write data
        for row, job in enumerate(jobs, 2):
            ws.cell(row=row, column=1, value=job.job_no or 'N/A')
            ws.cell(row=row, column=2, value=job.date.strftime('%Y-%m-%d') if job.date else 'N/A')
            ws.cell(row=row, column=3, value=job.party_name)
            ws.cell(row=row, column=4, value=job.job_size)
            ws.cell(row=row, column=5, value=job.paper)
            ws.cell(row=row, column=6, value=job.quantity)
            ws.cell(row=row, column=7, value=float(job.total))
            ws.cell(row=row, column=8, value=float(job.received))
            ws.cell(row=row, column=9, value=float(job.bal_amt))
            ws.cell(row=row, column=10, value=job.payment_type)
            ws.cell(row=row, column=11, value=job.job_details)
            ws.cell(row=row, column=12, value=job.ctp or 'N/A')
            ws.cell(row=row, column=13, value=job.paper_by or 'N/A')
            ws.cell(row=row, column=14, value=job.ctp_no or 'N/A')
            ws.cell(row=row, column=15, value=float(job.cost))
            ws.cell(row=row, column=16, value=float(job.paper_cost))
            ws.cell(row=row, column=17, value=float(job.lami_cost))
            ws.cell(row=row, column=18, value=float(job.enve_cost))
            ws.cell(row=row, column=19, value=job.narration or 'N/A')
        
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
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Save to memory
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        # Return Excel response
        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="job-lists-{timezone.now().strftime("%Y%m%d")}.xlsx"'
        
        return response
        
    except Exception as e:
        return JsonResponse({'error': f'Failed to generate Excel: {str(e)}'}, status=500)


@login_required
@admin_required
def get_job_details(request, job_id):
    """API to get job details for editing"""
    try:
        job = Job.objects.get(id=job_id)
        return JsonResponse({
            'success': True,
            'job': {
                'id': job.id,
                'job_no': job.job_no,
                'date': job.date.strftime('%Y-%m-%d'),
                'party_name': job.party_name,
                'job_size': job.job_size,
                'paper': job.paper,
                'quantity': job.quantity,
                'job_details': job.job_details,
                'ctp': job.ctp,
                'paper_by': job.paper_by,
                'lami_size': job.lami_size,
                'enve_size': job.enve_size,
                'ctp_no': job.ctp_no,
                'cost': float(job.cost),
                'paper_cost': float(job.paper_cost),
                'lami_cost': float(job.lami_cost),
                'enve_cost': float(job.enve_cost),
                'total': float(job.total),
                'received': float(job.received),
                'bal_amt': float(job.bal_amt),
                'payment_type': job.payment_type,
                'narration': job.narration,
            }
        })
    except Job.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Job not found'
        })


@login_required
@admin_required
def toggle_payment_status(request, job_id):
    """Toggle the payment status of a job to 'RECEIVED'"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Invalid request method'})
    
    try:
        job = get_object_or_404(Job, id=job_id)
        
        # Update payment type to RECEIVED
        job.payment_type = 'RECEIVED'
        job.received = job.total  # Set received amount to total amount
        job.bal_amt = 0  # Set balance to zero
        job.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Job {job.job_no} marked as received successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error updating payment status: {str(e)}'
        })




@login_required
def get_last_job_date(request):
    """API endpoint to get the date of the last created job"""
    try:
        last_job = Job.objects.order_by('-date').first()
        if last_job:
            return JsonResponse({
                'success': True,
                'last_date': last_job.date.strftime('%Y-%m-%d')
            })
        else:
            return JsonResponse({
                'success': True,
                'last_date': None
            })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error fetching last job date: {str(e)}'
        })


@login_required
@admin_required
def generate_job_number(request):
    """API endpoint to generate a new job number with 4-digit padding"""
    try:
        # Get the highest existing job number
        latest_job = Job.objects.filter(job_no__isnull=False).exclude(job_no='').order_by('-job_no').first()
        
        if latest_job and latest_job.job_no:
            # Extract the numeric part from the job number (e.g., "JOB0001" -> 1)
            try:
                # Remove any non-numeric characters from the end of the job number
                import re
                numeric_part = re.search(r'(\d+)$', latest_job.job_no)
                if numeric_part:
                    next_number = int(numeric_part.group(1)) + 1
                else:
                    # If no numeric part found, start from 1
                    next_number = 1
            except (ValueError, AttributeError):
                # If there's an error parsing, start from 1
                next_number = 1
        else:
            # If no jobs exist, start from 1
            next_number = 1
        
        # Format the job number as JOB0001, JOB0002, etc. (4-digit padding)
        job_number = f"JOB{next_number:04d}"
        
        return JsonResponse({
            'success': True,
            'job_number': job_number
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error generating job number: {str(e)}'
        })
