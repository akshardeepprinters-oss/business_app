# accounts/views.py
import openpyxl
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from datetime import timedelta
from django.contrib.sites.models import Site
from urllib.parse import quote
from .forms import UserCreateForm, UserEditForm, generate_password
from .models import User, DeletedUser, Profile, CustomerProfile
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from django.contrib.auth import get_user_model
import json
from django.contrib.auth.models import Group
from core.template_utils import get_template_path, is_admin, is_staff_user, is_customer
from core.decorators import admin_required
from jobs.models import Job
from payments.models import Payment

User = get_user_model()

# Utility Functions
def is_staff_user(user):
    """Check if user is in Staff group (non-superuser staff)"""
    return user.groups.filter(name="Staff").exists()

def get_user_profile_data(user):
    """Get profile data from either account_profile or customer_profile"""
    if hasattr(user, 'account_profile') and user.account_profile:
        return {
            'whatsapp_number': user.account_profile.whatsapp_number,
            'raw_password': user.account_profile.raw_password,
            'press_name': user.account_profile.press_name,
            'staff_type': user.account_profile.staff_type
        }
    elif hasattr(user, 'customer_profile') and user.customer_profile:
        return {
            'whatsapp_number': user.customer_profile.whatsapp_number,
            'raw_password': user.customer_profile.raw_password,
            'press_name': user.customer_profile.press_name,
            'customer_type': user.customer_profile.customer_type
        }
    return {}

# Authentication Views
def custom_login(request):
    """Handle custom login with automatic role detection"""
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        remember_me = request.POST.get("remember")  # Get the value of the 'remember' checkbox

        # Authenticate using email instead of username
        from django.contrib.auth import authenticate
        user = authenticate(request, username=email, password=password)
        if user is not None:
            # Automatically detect user role
            if user.is_superuser:
                role = "admin"
            elif user.groups.filter(name="Staff").exists():
                role = "staff"
            elif user.groups.filter(name="Customer").exists():
                role = "customer"
            else:
                # Default to customer if no specific group
                role = "customer"
            
            # Login the user
            login(request, user)
            
            # Handle remember me functionality
            if not remember_me:
                request.session.set_expiry(0)  # Make session expire on browser close
            else:
                # Set session to expire in 7 days
                request.session.set_expiry(7 * 24 * 60 * 60)
            
            # Redirect based on role
            if role == "admin":
                return redirect("accounts:dashboard_home")
            elif role == "staff":
                return redirect("accounts:staff_dashboard")
            elif role == "customer":
                # Redirect customers directly to job lists page
                return redirect("jobs:job_lists_customer")
            else:
                return redirect("accounts:dashboard_home")
        else:
            messages.error(request, "Invalid Email or Password")

        return redirect("accounts:login")

    return render(request, "login.html")

def custom_logout(request):
    """Handle user logout - refresh page back to login"""
    logout(request)
    # Add a message to show logout success
    messages.success(request, "You have been successfully logged out.")
    # Redirect to login page
    return redirect("accounts:login")

@login_required
def dashboard_home(request):
    """Dashboard homepage - show data based on selected date range or monthly data"""
    from django.db.models import Sum, Count
    from django.utils.dateparse import parse_date
    from datetime import datetime
    
    current_date = timezone.now()
    current_time = timezone.now()
    
    # Get today's date for filtering
    today = timezone.now().date()
    
    # Check for date parameters in the request
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    
    # Parse dates if provided, otherwise default to monthly view
    if start_date_str and end_date_str:
        try:
            start_date = parse_date(start_date_str)
            end_date = parse_date(end_date_str)
        except ValueError:
            # If parsing fails, fall back to monthly view
            start_date = None
            end_date = None
    else:
        start_date = None
        end_date = None
    
    # If no date range provided, default to current month
    if not start_date or not end_date:
        # Calculate job statistics - ALWAYS SHOW MONTHLY DATA
        # Get first day of current month
        start_date = today.replace(day=1)
        # Get first day of next month
        if today.month == 12:
            end_date_plus_one = today.replace(year=today.year + 1, month=1, day=1)
        else:
            end_date_plus_one = today.replace(month=today.month + 1, day=1)
    else:
        # Add one day to end_date to include jobs on that day
        end_date_plus_one = end_date + timedelta(days=1)
    
    # Calculate job statistics for the selected date range
    total_jobs = Job.objects.filter(
        date__gte=start_date,
        date__lt=end_date_plus_one
    ).count()
    
    # Calculate today's jobs (always based on actual today)
    today_jobs = Job.objects.filter(date=today).count()
    
    # Calculate completed jobs for the date range (where balance is 0)
    completed_jobs = Job.objects.filter(
        date__gte=start_date,
        date__lt=end_date_plus_one,
        bal_amt=0
    ).count()
    
    # Calculate pending jobs for the date range (where balance > 0)
    pending_jobs = Job.objects.filter(
        date__gte=start_date,
        date__lt=end_date_plus_one,
        bal_amt__gt=0
    ).count()
    
    # Calculate revenue statistics for the date range
    current_month_revenue = Job.objects.filter(
        date__gte=start_date,
        date__lt=end_date_plus_one
    ).aggregate(total=Sum('total'))['total'] or 0
    
    # Today's revenue from jobs created today
    today_revenue = Job.objects.filter(
        date=today
    ).aggregate(total=Sum('total'))['total'] or 0
    
    # Get recent jobs for the date range (last 5)
    recent_jobs = Job.objects.filter(
        date__gte=start_date,
        date__lt=end_date_plus_one
    ).order_by('-date')[:5]
    
    # Get pending payments for admin dashboard
    pending_payments = []
    if request.user.is_superuser:
        pending_payments = Payment.objects.filter(status='pending').select_related('recorded_by').order_by('-created_at')[:5]
    elif request.user.groups.filter(name="Staff").exists():
        pending_payments = Payment.objects.filter(status='pending').select_related('recorded_by').order_by('-created_at')[:5]
    
    # Calculate pending approvals (pending payments that need admin approval)
    pending_approvals = Payment.objects.filter(status='pending').count()
    
    # Calculate monthly revenue (current month)
    first_day_of_month = today.replace(day=1)
    monthly_revenue = Job.objects.filter(
        date__gte=first_day_of_month,
        date__lte=today
    ).aggregate(total=Sum('total'))['total'] or 0
    
    # Get total users count
    total_users = User.objects.filter(is_deleted=False).count()
    
    # Add last updated timestamp
    last_updated = timezone.now()
    
    context = {
        "current_date": current_date,
        "current_time": current_time,
        "total_jobs": total_jobs,
        "today_jobs": today_jobs,
        "completed_jobs": completed_jobs,
        "pending_jobs": pending_jobs,
        "today_revenue": today_revenue,
        "current_month_revenue": current_month_revenue,
        "recent_jobs": recent_jobs,
        "pending_payments": pending_payments,
        "start_date": start_date,
        "end_date": end_date,
        "pending_approvals": pending_approvals,
        "monthly_revenue": monthly_revenue,
        "total_users": total_users,
        "last_updated": last_updated,
    }
    # Admin dashboard should use the admin-specific template
    return render(request, "dashboards/dashboard_home_admin.html", context)


@login_required
def staff_dashboard(request):
    """Render staff dashboard with enhanced context data - show data based on selected date range or monthly data"""
    from django.db.models import Sum, Count
    from django.utils.dateparse import parse_date
    
    current_date = timezone.now()
    current_time = timezone.now()
    
    # Get today's date for filtering
    today = timezone.now().date()
    
    # Check for date parameters in the request
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    
    # Parse dates if provided, otherwise default to monthly view
    if start_date_str and end_date_str:
        try:
            start_date = parse_date(start_date_str)
            end_date = parse_date(end_date_str)
            # Add one day to end_date to include jobs on that day
            end_date_plus_one = end_date + timedelta(days=1)
        except ValueError:
            # If parsing fails, fall back to monthly view
            start_date = None
            end_date = None
    else:
        start_date = None
        end_date = None
    
    # If no date range provided, default to current month
    if not start_date or not end_date:
        # Calculate job statistics - ALWAYS SHOW MONTHLY DATA
        # Get first day of current month
        start_date = today.replace(day=1)
        # Get first day of next month
        if today.month == 12:
            end_date_plus_one = today.replace(year=today.year + 1, month=1, day=1)
        else:
            end_date_plus_one = today.replace(month=today.month + 1, day=1)
    else:
        # Add one day to end_date to include jobs on that day
        end_date_plus_one = end_date + timedelta(days=1)
    
    # Calculate job statistics for the selected date range
    total_jobs = Job.objects.filter(
        date__gte=start_date,
        date__lt=end_date_plus_one
    ).count()
    
    # Calculate today's jobs (always based on actual today)
    today_jobs = Job.objects.filter(date=today).count()
    
    # Calculate completed jobs for the date range (where balance is 0)
    completed_jobs = Job.objects.filter(
        date__gte=start_date,
        date__lt=end_date_plus_one,
        bal_amt=0
    ).count()
    
    # Calculate pending jobs for the date range (where balance > 0)
    pending_jobs = Job.objects.filter(
        date__gte=start_date,
        date__lt=end_date_plus_one,
        bal_amt__gt=0
    ).count()
    
    # Calculate revenue statistics for the date range
    current_month_revenue = Job.objects.filter(
        date__gte=start_date,
        date__lt=end_date_plus_one
    ).aggregate(total=Sum('total'))['total'] or 0
    
    # Today's revenue from jobs with payments received today
    today_revenue = Job.objects.filter(
        date=today
    ).aggregate(total=Sum('total'))['total'] or 0
    
    # Get recent jobs for the date range (last 5)
    recent_jobs = Job.objects.filter(
        date__gte=start_date,
        date__lt=end_date_plus_one
    ).order_by('-date')[:5]
    
    # Get pending payments for staff dashboard
    pending_payments = []
    if request.user.groups.filter(name="Staff").exists():
        pending_payments = Payment.objects.filter(status='pending').select_related('recorded_by').order_by('-created_at')[:5]
    
    
def dashboard_data_api(request):
    """API endpoint to get dashboard data for auto-refresh"""
    from django.db.models import Sum
    from datetime import date
    
    if not request.user.is_authenticated or not request.user.is_superuser:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    today = date.today()
    
    # Import models inside function to avoid linter issues
    from jobs.models import Job
    from payments.models import Payment
    
    # Calculate today's jobs
    today_jobs = Job.objects.filter(date=today).count()
    
    # Calculate completed jobs (where balance is 0)
    completed_jobs = Job.objects.filter(bal_amt=0).count()
    
    # Calculate pending approvals (pending payments)
    pending_approvals = Payment.objects.filter(status='pending').count()
    
    # Today's revenue from jobs created today
    today_revenue = Job.objects.filter(date=today).aggregate(
        total=Sum('total')
    )['total'] or 0
    
    # Calculate monthly revenue (current month)
    first_day_of_month = today.replace(day=1)
    monthly_revenue = Job.objects.filter(
        date__gte=first_day_of_month,
        date__lte=today
    ).aggregate(total=Sum('total'))['total'] or 0
    
    return JsonResponse({
        'today_jobs': today_jobs,
        'completed_jobs': completed_jobs,
        'pending_approvals': pending_approvals,
        'today_revenue': float(today_revenue),
        'monthly_revenue': float(monthly_revenue)
    })


def dashboard_charts_api(request):
    """API endpoint to get chart data for the dashboard"""
    from django.db.models import Sum
    from datetime import date
    import calendar
    
    if not request.user.is_authenticated or not request.user.is_superuser:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    today = date.today()
    
    # Import models inside function to avoid linter issues
    from jobs.models import Job
    
    # Monthly revenue trend (last 6 months)
    revenue_labels = []
    revenue_values = []
    
    for i in range(5, -1, -1):  # Last 6 months
        if today.month - i > 0:
            month = today.month - i
            year = today.year
        else:
            month = 12 + (today.month - i)
            year = today.year - 1
            
        month_name = calendar.month_abbr[month]
        revenue_labels.append(month_name)
        
        # Calculate first and last day of the month
        first_day = date(year, month, 1)
        if month == 12:
            last_day = date(year, month, 31)
        else:
            last_day = date(year, month + 1, 1) - timedelta(days=1)
            
        monthly_revenue = Job.objects.filter(
            date__gte=first_day,
            date__lte=last_day
        ).aggregate(total=Sum('total'))['total'] or 0
        
        revenue_values.append(float(monthly_revenue))
    
    # Job status distribution
    completed_jobs = Job.objects.filter(bal_amt=0).count()
    pending_jobs = Job.objects.filter(bal_amt__gt=0).count()
    partially_paid_jobs = Job.objects.filter(
        bal_amt__gt=0,
        received__gt=0
    ).count()
    
    job_status_labels = ['Completed', 'Pending', 'Partially Paid']
    job_status_values = [completed_jobs, pending_jobs, partially_paid_jobs]
    
    # Pending vs Completed jobs
    pending_vs_completed_labels = ['Pending', 'Completed']
    pending_vs_completed_values = [pending_jobs, completed_jobs]
    
    return JsonResponse({
        'revenue_trend': {
            'labels': revenue_labels,
            'values': revenue_values
        },
        'job_status': {
            'labels': job_status_labels,
            'values': job_status_values
        },
        'pending_completed': {
            'labels': pending_vs_completed_labels,
            'values': pending_vs_completed_values
        }
    })

    
    context = {
        "current_date": current_date,
        "current_time": current_time,
        "total_jobs": total_jobs,
        "today_jobs": today_jobs,
        "completed_jobs": completed_jobs,
        "pending_jobs": pending_jobs,
        "today_revenue": today_revenue,
        "current_month_revenue": current_month_revenue,
        "recent_jobs": recent_jobs,
        "pending_payments": pending_payments,
        "start_date": start_date,
        "end_date": end_date,
    }
    # Staff dashboard should always use the staff-specific template
    return render(request, "dashboards/dashboard_home_staff.html", context)


@login_required
def customer_dashboard(request):
    """Redirect customers directly to job lists page since we removed the customer dashboard"""
    return redirect("jobs:job_lists_customer")





@login_required
def job_entries(request):
    """Display job entries for the current user"""
    from jobs.models import Job
    
    # Customers should be redirected to job lists instead
    if not (request.user.is_superuser or request.user.groups.filter(name="Staff").exists()):
        return redirect("jobs:job_lists")
    
    if request.method == "POST":
        try:
            # Extract form data
            job_data = {
                'job_no': request.POST.get('job_no'),
                'date': request.POST.get('date'),
                'party_name': request.POST.get('press_name', ''),
                'job_size': request.POST.get('job_size', ''),
                'paper': request.POST.get('paper', ''),
                'quantity': request.POST.get('quantity', ''),
                'job_details': request.POST.get('job_details', ''),
                'ctp': request.POST.get('ctp_by', ''),
                'paper_by': request.POST.get('paper_by', ''),
                'lami_size': request.POST.get('lami_size', ''),
                'enve_size': request.POST.get('enve_size', ''),
                'ctp_no': request.POST.get('ctp_no') or None,
                'cost': request.POST.get('printing_cost', 0) or 0,
                'paper_cost': request.POST.get('paper_cost', 0) or 0,
                'lami_cost': request.POST.get('lami_cost', 0) or 0,
                'enve_cost': request.POST.get('enve_cost', 0) or 0,
                'total': request.POST.get('total', 0) or 0,
                'received': request.POST.get('received', 0) or 0,
                'bal_amt': request.POST.get('balance', 0) or 0,
                'payment_type': request.POST.get('payment_type', ''),
                'narration': request.POST.get('narration', ''),
            }
            
            # Convert numeric fields to proper types
            for key in ['ctp_no', 'cost', 'paper_cost', 'lami_cost', 'enve_cost', 'total', 'received', 'bal_amt']:
                if job_data[key] is not None:
                    try:
                        if key == 'ctp_no':
                            job_data[key] = int(job_data[key]) if job_data[key] else None
                        else:
                            job_data[key] = float(job_data[key]) if job_data[key] else 0
                    except (ValueError, TypeError):
                        job_data[key] = 0 if key != 'ctp_no' else None
            
            # Create the job entry
            job = Job.objects.create(**job_data)
            
            # Redirect to job entries page
            return redirect("accounts:job_entries")
            
        except Exception as e:
            # Handle errors
            messages.error(request, f"Error saving job entry: {str(e)}")
    
    # Admin and staff can see all job entries
    job_entries = Job.objects.all().order_by('-date')
    
    # Calculate totals for summary cards
    total_received = sum(job.received or 0 for job in job_entries)
    total_balance = sum(job.bal_amt or 0 for job in job_entries)
    
    context = {
        "job_entries": job_entries,
        "total_received": total_received,
        "total_balance": total_balance,
    }
    return render(request, get_template_path("jobs/job_entry_admin.html", request.user), context)

def csrf_failure(request, reason=""):
    # Optional: Add a message to display on the login page
    messages.error(request, "Your session has expired. Please try logging in again.")
    # Redirect the user back to the login page
    return redirect('accounts:login')

# User Management Views
@login_required
def all_users(request):
    """Display list of all users with role filtering"""
    # Filter users based on current user's role
    if request.user.is_superuser:
        # Admin can see all users including superusers
        users = User.objects.filter(is_deleted=False).select_related('account_profile', 'customer_profile')
    elif request.user.groups.filter(name="Staff").exists():
        # Staff can see all users except superusers
        users = User.objects.filter(is_deleted=False, is_superuser=False).select_related('account_profile', 'customer_profile')
    else:
        # Customers can't access this page
        messages.error(request, "You don't have permission to view this page")
        return redirect("accounts:dashboard_home")
    
    # Handle role filtering from dropdown
    role_filter = request.GET.get('role')
    if role_filter:
        if role_filter == 'customer':
            # Filter for customers (users not in Admin or Staff groups)
            users = users.exclude(is_superuser=True).exclude(groups__name__in=['Admin', 'Staff'])
        elif role_filter == 'staff':
            # Filter for staff members
            users = users.filter(groups__name='Staff')
        elif role_filter == 'admin':
            # Filter for admins/superusers
            users = users.filter(is_superuser=True)
    
    # Get role counts for filter display
    if request.user.is_superuser:
        # Admin sees all users including superusers
        all_users_count = User.objects.filter(is_deleted=False).count()
        customer_users = User.objects.filter(is_deleted=False).exclude(is_superuser=True).exclude(groups__name__in=['Admin', 'Staff'])
        staff_users = User.objects.filter(is_deleted=False, groups__name='Staff')
        admin_users = User.objects.filter(is_deleted=False, is_superuser=True)
    else:
        # Staff sees users excluding superusers
        all_users_count = User.objects.filter(is_deleted=False, is_superuser=False).count()
        customer_users = User.objects.filter(is_deleted=False, is_superuser=False).exclude(groups__name__in=['Admin', 'Staff'])
        staff_users = User.objects.filter(is_deleted=False, is_superuser=False, groups__name='Staff')
        admin_users = User.objects.filter(is_deleted=False, is_superuser=False, groups__name='Admin')
    
    context = {
        "all_users": users,
        "current_role_filter": role_filter,
        "all_users_count": all_users_count,
        "customers_count": customer_users.count(),
        "staff_count": staff_users.count(),
        "admins_count": admin_users.count(),
    }
    
    return render(request, get_template_path("users/all_users.html", request.user), context)

@login_required
@user_passes_test(lambda u: is_admin(u) or is_staff_user(u))
def add_user(request):
    """Handle new user creation"""
    if request.method == "POST":
        # Handle AJAX requests
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            try:
                form = UserCreateForm(request.POST)
                
                if form.is_valid():
                    role = form.cleaned_data.get('role')
                    # Prevent non-superusers from creating Admin users (server-side enforcement)
                    if role == "Admin" and not request.user.is_superuser:
                        return JsonResponse({
                            'success': False,
                            'message': 'Only superusers can create Admin users.',
                            'errors': {'role': ['Only superusers can create Admin users.']}
                        })
                    else:
                        try:
                            user, raw_password, login_link = form.save()
                            
                            # If this is a customer, also return customer_id and press_name
                            response_data = {
                                'success': True,
                                'message': f"User {user.username} created successfully! Password: {raw_password}. Login at: {login_link}"
                            }
                            
                            # Add customer-specific data if this is a customer
                            if hasattr(user, 'customer_profile') and user.customer_profile:
                                response_data.update({
                                    'customer_id': user.customer_profile.customer_id,
                                    'press_name': user.customer_profile.press_name
                                })
                            
                            return JsonResponse(response_data)
                        except Exception as e:
                            error_message = str(e)
                            # Check for UNIQUE constraint errors
                            if "UNIQUE constraint failed" in error_message:
                                if "accounts_user.username" in error_message:
                                    return JsonResponse({
                                        'success': False,
                                        'message': "Error: A user with this username already exists. Please try again.",
                                        'errors': {'username': ['A user with this username already exists.']}
                                    })
                                elif "accounts_user.email" in error_message:
                                    return JsonResponse({
                                        'success': False,
                                        'message': "Error: A user with this email already exists. Please try again.",
                                        'errors': {'email': ['A user with this email already exists.']}
                                    })
                            return JsonResponse({
                                'success': False,
                                'message': f"Error creating user: {error_message}"
                            })
                else:
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed',
                        'errors': form.errors
                    })
            except Exception as e:
                # Catch any unexpected errors and return as JSON
                return JsonResponse({
                    'success': False,
                    'message': f'Unexpected error: {str(e)}'
                })
        else:
            # Handle traditional form submission
            form = UserCreateForm(request.POST)
            
            if form.is_valid():
                role = form.cleaned_data.get('role')
                # Prevent non-superusers from creating Admin users (server-side enforcement)
                if role == "Admin" and not request.user.is_superuser:
                    form.add_error('role', 'Only superusers can create Admin users.')
                else:
                    try:
                        user, raw_password, login_link = form.save()
                        messages.success(request, f"User {user.username} created successfully! Password: {raw_password}. Login at: {login_link}")
                        
                        # If this is an AJAX request and it's a customer, return customer data
                        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and hasattr(user, 'customer_profile') and user.customer_profile:
                            return JsonResponse({
                                'success': True,
                                'message': f"User {user.username} created successfully! Password: {raw_password}. Login at: {login_link}",
                                'customer_id': user.customer_profile.customer_id,
                                'press_name': user.customer_profile.press_name
                            })
                        
                        return redirect("accounts:all_users")
                    except Exception as e:
                        error_message = str(e)
                        # Check for UNIQUE constraint errors
                        if "UNIQUE constraint failed" in error_message:
                            if "accounts_user.username" in error_message:
                                messages.error(request, "Error: A user with this username already exists. Please try again.")
                                form.add_error('username', 'A user with this username already exists.')
                            elif "accounts_user.email" in error_message:
                                messages.error(request, "Error: A user with this email already exists. Please try again.")
                                form.add_error('email', 'A user with this email already exists.')
                            else:
                                messages.error(request, f"Error creating user: {error_message}")
                        else:
                            messages.error(request, f"Error creating user: {error_message}")
                
                # If form is not valid or there was an error, fall through to render the form with errors
                context = {
                    "form": form,
                }
                return render(request, get_template_path("users/add_user.html", request.user), context)
            else:
                # Form validation failed
                for field, errors in form.errors.items():
                    for error in errors:
                        messages.error(request, f"{field}: {error}")
                
                context = {
                    "form": form,
                }
                return render(request, get_template_path("users/add_user.html", request.user), context)
    
    # GET request - display empty form
    else:
        form = UserCreateForm()
    
    context = {
        "form": form,
    }

    return render(request, get_template_path("users/add_user.html", request.user), context)

@login_required
@user_passes_test(is_admin)
def send_whatsapp_welcome(request, user_id):
    """Send welcome message via WhatsApp"""
    user = get_object_or_404(User, id=user_id)

    # Get user profile data using utility function
    profile_data = get_user_profile_data(user)
    whatsapp_number = profile_data.get('whatsapp_number')
    raw_password = profile_data.get('raw_password')

    if not whatsapp_number:
        messages.error(request, "User doesn't have a WhatsApp number")
        return redirect("accounts:all_users")

    current_site = Site.objects.get_current()
    login_link = f"http://{current_site.domain}/accounts/login/"

    message = f"Hello {user.first_name or user.username}, Welcome to Akshardeep Offset Printers ERP\n\n"
    message += f"Here is Your\n"
    message += f"Email: {user.email}\n"
    message += f"Password: {raw_password or 'Please contact admin for password'}\n"
    message += f"Click on this link to Login: http://akshardeepprinters.pythonanywhere.com"

    whatsapp_number = str(whatsapp_number).strip()
    whatsapp_number = ''.join(c for c in whatsapp_number if c.isdigit() or c == '+')

    if not whatsapp_number.startswith('+'):
        whatsapp_number = '+91' + whatsapp_number

    whatsapp_url = f"https://wa.me/{whatsapp_number}?text={quote(message)}"

    return redirect(whatsapp_url)

@login_required
@user_passes_test(is_admin)
def edit_user(request, user_id):
    """Edit existing user details"""
    user = get_object_or_404(User, id=user_id)

    if request.method == "POST":
        # Handle AJAX requests
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            form = UserEditForm(request.POST, instance=user)
            if form.is_valid():
                form.save()
                return JsonResponse({
                    'success': True,
                    'message': 'User updated successfully'
                })
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Form validation failed',
                    'errors': form.errors
                })
        
        # Handle traditional form submission
        form = UserEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "User updated successfully")
            return redirect("accounts:all_users")
    else:
        # Handle AJAX requests for fetching user data
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            # Get user profile data
            profile_data = get_user_profile_data(user)
            
            user_data = {
                'id': user.id,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email,
                'username': user.username,
                'raw_password': profile_data.get('raw_password', ''),
                'whatsapp_number': profile_data.get('whatsapp_number', ''),
                'press_name': profile_data.get('press_name', ''),
            }
            
            return JsonResponse({
                'success': True,
                'user': user_data
            })
        
        form = UserEditForm(instance=user)

    context = {
        "form": form,
        "user": user,
        "first_name": request.user.first_name,
    }

    return render(request, get_template_path("accounts/edit_user.html", request.user), context)

# Add API endpoint for fetching user details
@login_required
@user_passes_test(is_admin)
def get_user_details(request, user_id):
    """API endpoint to get user details for editing"""
    try:
        user = User.objects.get(id=user_id)
        profile_data = get_user_profile_data(user)
        
        user_data = {
            'id': user.id,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'username': user.username,
            'raw_password': profile_data.get('raw_password', ''),
            'whatsapp_number': profile_data.get('whatsapp_number', ''),
            'press_name': profile_data.get('press_name', ''),
        }
        
        return JsonResponse({
            'success': True,
            'user': user_data
        })
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'User not found'
        })

# Delete/Restore Views
# Removed generate_customer_ids_from_jobs function

# Removed generate_customer_ids_for_press_names function



@login_required
@user_passes_test(is_admin)
def delete_user(request, user_id):
    """Soft delete a user (move to recycle bin)"""
    try:
        user = get_object_or_404(User, id=user_id)
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': f'User not found: {str(e)}'
            })
        messages.error(request, f"User not found: {str(e)}")
        return redirect('accounts:all_users')

    if request.method == 'POST':
        try:
            role = "Admin" if user.is_superuser else \
                user.groups.first().name if user.groups.exists() else "Customer"

            profile_data = get_user_profile_data(user)
            
            # Get additional profile information
            customer_id = ''
            customer_type = ''
            staff_type = ''
            
            # Get profile-specific data
            if hasattr(user, 'customer_profile') and user.customer_profile:
                customer_id = user.customer_profile.customer_id or ''
                customer_type = user.customer_profile.customer_type or ''
            
            if hasattr(user, 'account_profile') and user.account_profile:
                staff_type = user.account_profile.staff_type or ''

            DeletedUser.objects.create(
                original_id=user.id, # Save the original ID for restoration
                first_name=user.first_name,
                last_name=user.last_name,
                username=user.username,
                email=user.email,
                whatsapp_number=profile_data.get('whatsapp_number'),
                press_name=profile_data.get('press_name'),
                raw_password=profile_data.get('raw_password'),
                role=role,
                customer_id=customer_id,
                customer_type=customer_type,
                staff_type=staff_type
            )

            user.is_deleted = True
            user.deleted_at = timezone.now()
            user.save()

            # Check if it's an AJAX request
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f"User {user.username} moved to recycle bin"
                })
            
            messages.success(request, f"User {user.username} moved to recycle bin")
            return redirect('accounts:all_users')
        except Exception as e:
            error_message = f"Error deleting user: {str(e)}"
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': error_message
                })
            messages.error(request, error_message)
            return redirect('accounts:all_users')

    # For GET requests, check if it's an AJAX request for the modal
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # Return JSON response for AJAX requests
        return JsonResponse({
            'user_id': user.id,
            'username': user.username,
        })
    
    # For non-AJAX GET requests, redirect to all users page
    return redirect('accounts:all_users')

@login_required
@user_passes_test(is_admin)
def bulk_delete_users(request):
    """Bulk delete multiple users"""
    if request.method == 'POST':
        user_ids = request.POST.getlist('user_ids')
        deleted_count = 0
        
        for user_id in user_ids:
            try:
                user = User.objects.get(id=user_id, is_deleted=False)
                role = "Admin" if user.is_superuser else \
                    user.groups.first().name if user.groups.exists() else "Customer"

                profile_data = get_user_profile_data(user)
                
                # Get additional profile information
                customer_id = ''
                customer_type = ''
                staff_type = ''
                
                # Get profile-specific data
                if hasattr(user, 'customer_profile') and user.customer_profile:
                    customer_id = user.customer_profile.customer_id or ''
                    customer_type = user.customer_profile.customer_type or ''
                
                if hasattr(user, 'account_profile') and user.account_profile:
                    staff_type = user.account_profile.staff_type or ''

                DeletedUser.objects.create(
                    original_id=user.id,
                    first_name=user.first_name,
                    last_name=user.last_name,
                    username=user.username,
                    email=user.email,
                    whatsapp_number=profile_data.get('whatsapp_number'),
                    press_name=profile_data.get('press_name'),
                    raw_password=profile_data.get('raw_password'),
                    role=role,
                    customer_id=customer_id,
                    customer_type=customer_type,
                    staff_type=staff_type
                )

                user.is_deleted = True
                user.deleted_at = timezone.now()
                user.save()
                deleted_count += 1
                
            except User.DoesNotExist:
                continue
        
        if deleted_count > 0:
            messages.success(request, f"{deleted_count} users moved to recycle bin")
        else:
            messages.warning(request, "No users were deleted")
            
        return redirect('accounts:all_users')
    
    return redirect('accounts:all_users')

@login_required
@user_passes_test(is_admin)
def bulk_generate_passwords(request):
    """Bulk generate passwords for selected users"""
    if request.method == 'POST':
        user_ids = request.POST.getlist('user_ids')
        generated_count = 0
        errors = []
        
        for user_id in user_ids:
            try:
                user = User.objects.get(id=user_id)
                
                # Generate new password
                new_password = generate_password()
                
                # Set the password for the user
                user.set_password(new_password)
                user.save()
                
                # Update the profile with the raw password
                profile_data = get_user_profile_data(user)
                if hasattr(user, 'customer_profile') and user.customer_profile:
                    user.customer_profile.raw_password = new_password
                    user.customer_profile.save()
                elif hasattr(user, 'account_profile') and user.account_profile:
                    user.account_profile.raw_password = new_password
                    user.account_profile.save()
                
                generated_count += 1
                
            except User.DoesNotExist:
                errors.append(f'User with ID {user_id} does not exist')
            except Exception as e:
                errors.append(f'Error generating password for user ID {user_id}: {str(e)}')
        
        if errors:
            return JsonResponse({
                'success': False,
                'message': f'Generated passwords for {generated_count} users. Errors: ' + '; '.join(errors)
            })
        else:
            return JsonResponse({
                'success': True,
                'message': f'Successfully generated passwords for {generated_count} users.'
            })
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

@login_required
@user_passes_test(is_admin)
@login_required
@user_passes_test(is_admin)
def bulk_restore_users(request):
    """Bulk restore multiple users from recycle bin"""
    if request.method == 'POST':
        user_ids = request.POST.getlist('user_ids')
        restored_count = 0
        errors = []
        
        if not user_ids:
            messages.warning(request, "No users selected for restoration")
            return redirect('accounts:recycle_bin')
        
        for deleted_id in user_ids:
            try:
                deleted_user = DeletedUser.objects.get(id=deleted_id)
                
                # Try to find the original user first
                original_user_exists = False
                try:
                    user = User.objects.get(id=deleted_user.original_id)
                    original_user_exists = True
                    
                    # Restore the original user
                    user.is_deleted = False
                    user.deleted_at = None
                    user.save()
                    
                    # Restore profile data if needed
                    if deleted_user.role == 'Customer':
                        profile, created = CustomerProfile.objects.get_or_create(user=user)
                        if deleted_user.customer_id:
                            profile.customer_id = deleted_user.customer_id
                        if deleted_user.whatsapp_number:
                            profile.whatsapp_number = deleted_user.whatsapp_number
                        if deleted_user.press_name:
                            profile.press_name = deleted_user.press_name
                        if deleted_user.customer_type:
                            profile.customer_type = deleted_user.customer_type
                        if deleted_user.raw_password:
                            profile.raw_password = deleted_user.raw_password
                        profile.save()
                    else:  # Staff or Admin
                        profile, created = Profile.objects.get_or_create(user=user)
                        if deleted_user.whatsapp_number:
                            profile.whatsapp_number = deleted_user.whatsapp_number
                        if deleted_user.press_name:
                            profile.press_name = deleted_user.press_name
                        if deleted_user.staff_type:
                            profile.staff_type = deleted_user.staff_type
                        if deleted_user.raw_password:
                            profile.raw_password = deleted_user.raw_password
                        profile.save()
                    
                except User.DoesNotExist:
                    # Original user doesn't exist, create a new one
                    original_user_exists = False
                    
                if not original_user_exists:
                    # Create new user from deleted user data
                    
                    user = User.objects.create_user(
                        username=deleted_user.username,
                        email=deleted_user.email,
                        first_name=deleted_user.first_name,
                        last_name=deleted_user.last_name,
                        password=deleted_user.raw_password or 'defaultpassword123'
                    )
                    
                    # Assign role
                    if deleted_user.role in ['Customer', 'Staff', 'Admin']:
                        group, created = Group.objects.get_or_create(name=deleted_user.role)
                        user.groups.add(group)
                    
                    # Create profile based on role
                    if deleted_user.role == 'Customer':
                        CustomerProfile.objects.create(
                            user=user,
                            customer_id=deleted_user.customer_id,
                            customer_type=deleted_user.customer_type,
                            whatsapp_number=deleted_user.whatsapp_number,
                            press_name=deleted_user.press_name,
                            raw_password=deleted_user.raw_password
                        )
                    else:  # Staff or Admin - use Profile model
                        Profile.objects.create(
                            user=user,
                            raw_password=deleted_user.raw_password,
                            whatsapp_number=deleted_user.whatsapp_number,
                            press_name=deleted_user.press_name,
                            staff_type=deleted_user.staff_type
                        )
                
                # Delete from recycle bin
                deleted_user.delete()
                restored_count += 1
                
            except DeletedUser.DoesNotExist:
                errors.append(f'Deleted user ID {deleted_id} not found')
                continue
            except Exception as e:
                errors.append(f'Error restoring user ID {deleted_id}: {str(e)}')
                continue
        
        # Provide feedback to user
        if restored_count > 0:
            success_msg = f"{restored_count} user(s) restored successfully"
            if errors:
                success_msg += f". Errors: {'; '.join(errors)}"
            messages.success(request, success_msg)
        else:
            if errors:
                messages.error(request, f"Failed to restore users. Errors: {'; '.join(errors)}")
            else:
                messages.warning(request, "No users were restored")
            
        return redirect('accounts:recycle_bin')
    
    return redirect('accounts:recycle_bin')

@login_required
@user_passes_test(is_admin)
def bulk_permanent_delete_users(request):
    """Bulk permanently delete multiple users from recycle bin"""
    if request.method == 'POST':
        # Additional security check - require confirmation parameter
        confirmation = request.POST.get('confirm_permanent_delete')
        if confirmation != 'yes':
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Permanent deletion not confirmed'
                })
            messages.error(request, "Permanent deletion not confirmed")
            return redirect('accounts:recycle_bin')
        
        # Check if request is JSON
        if request.headers.get('Content-Type') == 'application/json':
            try:
                data = json.loads(request.body)
                user_ids = data.get('user_ids', [])
            except json.JSONDecodeError:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Invalid JSON data'
                    }, status=400)
                messages.error(request, "Invalid request data")
                return redirect('accounts:recycle_bin')
        else:
            # Form data
            user_ids = request.POST.getlist('user_ids')
            
        deleted_count = 0
        errors = []
        
        for deleted_id in user_ids:
            try:
                deleted_user = DeletedUser.objects.get(id=deleted_id)
                username = deleted_user.username
                original_user_id = deleted_user.original_id
                
                # Find and hard delete the original user if it exists
                if original_user_id:
                    try:
                        user_to_delete = User.objects.get(id=original_user_id)
                        user_to_delete.hard_delete()
                    except User.DoesNotExist:
                        # Original user record not found, but we can still delete from recycle bin
                        pass
                
                # Always delete the record from DeletedUser model
                deleted_user.delete()
                deleted_count += 1
                
            except DeletedUser.DoesNotExist:
                errors.append(f'User ID {deleted_id} not found')
            except Exception as e:
                errors.append(f'Error deleting user ID {deleted_id}: {str(e)}')
        
        # Handle AJAX request
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            message = f'Successfully deleted {deleted_count} user(s) permanently'
            if errors:
                message += f'. Errors: {"; ".join(errors)}'
                
            return JsonResponse({
                'success': True if deleted_count > 0 else False,
                'message': message,
                'deleted_count': deleted_count,
                'errors': errors
            })
        
        # Handle regular form submission
        if deleted_count > 0:
            messages.success(request, f"{deleted_count} users permanently deleted successfully")
        else:
            messages.warning(request, "No users were permanently deleted")
            
        return redirect('accounts:recycle_bin')
    
    return redirect('accounts:recycle_bin')

@login_required
@user_passes_test(lambda u: is_admin(u) or is_staff_user(u))
def payment_management(request):
    """Redirect to the new payments app for payment management."""
    # Redirect to the new payments app
    return redirect('payments:record_payment')

@login_required
@user_passes_test(is_admin)
def permanent_delete_user(request, deleted_user_id):
    """Permanently delete a user from the recycle bin."""
    try:
        deleted_user = get_object_or_404(DeletedUser, id=deleted_user_id)
        
        if request.method == 'POST':
            # Additional security check - require confirmation parameter
            confirmation = request.POST.get('confirm_permanent_delete')
            if confirmation != 'yes':
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Permanent deletion not confirmed'
                    })
                messages.error(request, "Permanent deletion not confirmed")
                return redirect('accounts:recycle_bin')
            
            username = deleted_user.username
            original_user_id = deleted_user.original_id
            
            # Find and hard delete the original user if it exists
            if original_user_id:
                try:
                    user_to_delete = User.objects.get(id=original_user_id)
                    user_to_delete.hard_delete()
                    messages.success(request, f"User {username} and associated records permanently deleted.")
                except User.DoesNotExist:
                    messages.success(request, f"Original user record for {username} not found. Deleting from recycle bin.")
            
            deleted_user.delete() # Always delete the record from DeletedUser model

            # Return JSON response for AJAX requests
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'User {username} permanently deleted'
                })

            return redirect('accounts:recycle_bin')

        # Check if it's an AJAX request for the modal
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            # Return JSON response for AJAX requests
            return JsonResponse({
                'user_id': deleted_user.id,
                'username': deleted_user.username,
            })

        return render(request, get_template_path("accounts/confirm_permanent_delete.html", request.user), {"user": deleted_user})

    except Exception as e:
        messages.error(request, f"Error deleting user: {str(e)}")
        return redirect('accounts:recycle_bin')

@login_required
@user_passes_test(is_admin)
def restore_user(request, deleted_user_id):
    """Restore a user from recycle bin"""
    deleted_user = get_object_or_404(DeletedUser, id=deleted_user_id)

    if request.method == 'POST':
        # Try to find the original user record first
        original_user_exists = False
        user = None
        
        try:
            user = User.objects.get(id=deleted_user.original_id)
            original_user_exists = True
            
            # Restore the original user
            user.is_deleted = False
            user.deleted_at = None
            user.save()
            
            # Update user data from deleted user if needed
            user.first_name = deleted_user.first_name
            user.last_name = deleted_user.last_name
            user.email = deleted_user.email
            user.save()
            
            messages.success(request, f"User {user.username} restored successfully")
            
        except User.DoesNotExist:
            # Original user doesn't exist, create a new one
            original_user_exists = False
            
            # Check if username already exists (to avoid duplicates)
            if User.objects.filter(username=deleted_user.username).exists():
                messages.error(request, f"Username {deleted_user.username} already exists. Cannot restore.")
                deleted_user.delete()  # Still remove from recycle bin
                return redirect('accounts:all_users')
            
            try:
                user = User.objects.create_user(
                    username=deleted_user.username,
                    email=deleted_user.email,
                    first_name=deleted_user.first_name,
                    last_name=deleted_user.last_name,
                    password=deleted_user.raw_password or 'defaultpassword123'
                )
                
                # Assign role
                if deleted_user.role in ['Customer', 'Staff', 'Admin']:
                    group, created = Group.objects.get_or_create(name=deleted_user.role)
                    user.groups.add(group)
                
                # Create profile based on role
                if deleted_user.role == 'Customer':
                    CustomerProfile.objects.create(
                        user=user,
                        customer_id=deleted_user.customer_id,
                        customer_type=deleted_user.customer_type,
                        whatsapp_number=deleted_user.whatsapp_number,
                        press_name=deleted_user.press_name,
                        raw_password=deleted_user.raw_password
                    )
                else:  # Staff or Admin - use Profile model
                    Profile.objects.create(
                        user=user,
                        raw_password=deleted_user.raw_password,
                        whatsapp_number=deleted_user.whatsapp_number,
                        press_name=deleted_user.press_name,
                        staff_type=deleted_user.staff_type
                    )
                
                messages.success(request, f"User {deleted_user.username} restored successfully (recreated)")
                
            except Exception as e:
                messages.error(request, f"Error creating new user for {deleted_user.username}: {str(e)}")
                return redirect('accounts:recycle_bin')

        deleted_user.delete()
        return redirect('accounts:all_users')

    # Check if it's an AJAX request for the modal
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        # Return JSON response for AJAX requests
        return JsonResponse({
            'user_id': deleted_user.id,
            'username': deleted_user.username,
        })

    return render(request, get_template_path("accounts/confirm_restore.html", request.user), {"user": deleted_user})

@login_required
@admin_required
@login_required
@user_passes_test(is_admin)
def recycle_bin(request):
    """Dedicated recycle bin page for managing deleted users"""
    deleted_users = DeletedUser.objects.all().order_by('-deleted_at')
    
    # Get statistics
    total_deleted = deleted_users.count()
    recent_deleted = deleted_users.filter(deleted_at__gte=timezone.now() - timedelta(days=7)).count()
    
    context = {
        'deleted_users': deleted_users,
        'total_deleted': total_deleted,
        'recent_deleted': recent_deleted,
        'page_title': 'Recycle Bin - Deleted Users Management'
    }
    
    return render(request, "extra/recycle_bin.html", context)

# Import/Export Views
@login_required
@user_passes_test(is_admin)
def download_excel(request):
    """Export users to Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Users"

    headers = ["First Name", "Last Name", "Username", "Email", "Password", "Role", "WhatsApp", "Press Name", "Status"]
    ws.append(headers)

    users = User.objects.all().select_related('account_profile', 'customer_profile')
    for user in users:
        role = "Admin" if user.is_superuser else \
            user.groups.first().name if user.groups.exists() else "User"

        profile_data = get_user_profile_data(user)
        whatsapp = profile_data.get('whatsapp_number') or "-"
        password = profile_data.get('raw_password') or "-"
        press_name = profile_data.get('press_name') or "-"

        status = "Active" if not user.is_deleted else "Deleted"

        ws.append([
            user.first_name,
            user.last_name,
            user.username,
            user.email,
            password,
            role,
            whatsapp,
            press_name,
            status
        ])

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = 'attachment; filename="users.xlsx"'
    wb.save(response)
    return response

@login_required
@user_passes_test(is_admin)
def download_pdf(request):
    """Export users to PDF"""
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="users.pdf"'

    doc = SimpleDocTemplate(response, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("User List", styles["Title"]))

    data = [["First Name", "Last Name", "Username", "Email", "Password", "Role", "Status"]]

    users = User.objects.all().select_related('account_profile', 'customer_profile')
    for user in users:
        role = "Admin" if user.is_superuser else \
            user.groups.first().name if user.groups.exists() else "User"

        profile_data = get_user_profile_data(user)
        password = profile_data.get('raw_password') or "-"

        status = "Active" if not user.is_deleted else "Deleted"

        data.append([
            user.first_name,
            user.last_name,
            user.username,
            user.email,
            password,
            role,
            status
        ])

    table = Table(data)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.grey),
        ("TEXTCOLOR", (0,0), (-1,0), colors.whitesmoke),
        ("ALIGN", (0,0), (-1,-1), "CENTER"),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0,0), (-1,-0), 12),
        ("BACKGROUND", (0,1), (-1,-1), colors.beige),
        ("GRID", (0,0), (-1,-1), 1, colors.black),
    ]))

    elements.append(table)
    doc.build(elements)
    return response

@login_required
def fetch_user_details(request):
    """API endpoint to fetch customer user details by username, user ID, customer ID, or sequential number for job entry form"""
    if request.method == 'GET':
        user_input = request.GET.get('username', '').strip()
        
        if not user_input:
            return JsonResponse({'success': False, 'message': 'User ID, customer ID, or username is required'})
        
        try:
            user = None
            
            # Debug: Check what we have in the database
            debug_info = []
            all_customers = CustomerProfile.objects.all()
            debug_info.append(f"Total customer profiles: {all_customers.count()}")
            
            for cp in all_customers:
                try:
                    debug_info.append(f"Profile: user_id={cp.user_id}, customer_id={cp.customer_id}, username={cp.user.username}, groups={[g.name for g in cp.user.groups.all()]}")
                except:
                    debug_info.append(f"Profile: user_id={cp.user_id}, customer_id={cp.customer_id}, username=ERROR")
            
            # First try to find user by customer_id (like CUST001)
            if user_input.upper().startswith('CUST'):
                try:
                    # Try less strict first
                    customer_profile = CustomerProfile.objects.filter(
                        customer_id__iexact=user_input
                    ).first()
                    
                    if customer_profile:
                        user = customer_profile.user
                        debug_info.append(f"Found by customer_id: {user.username}")
                    else:
                        debug_info.append(f"No profile found with customer_id: {user_input}")
                        
                except Exception as e:
                    debug_info.append(f"Error searching by customer_id: {e}")
            
            # If not found by customer_id and input is numeric, try sequential customer numbering
            if user is None and user_input.isdigit():
                try:
                    # Convert sequential number to customer ID format
                    # e.g., 1 -> CUST0001, 20 -> CUST0020
                    sequential_number = int(user_input)
                    customer_id_to_find = f"CUST{sequential_number:04d}"
                    
                    # Try to find customer by the formatted customer ID
                    customer_profile = CustomerProfile.objects.filter(
                        customer_id=customer_id_to_find
                    ).first()
                    
                    if customer_profile:
                        user = customer_profile.user
                        debug_info.append(f"Found by sequential number {user_input} -> {customer_id_to_find}: {user.username}")
                    else:
                        debug_info.append(f"No profile found with customer_id: {customer_id_to_find}")
                        
                except Exception as e:
                    debug_info.append(f"Error in sequential search: {e}")
            
            # If still not found, try by username (less strict)
            if user is None:
                try:
                    user = User.objects.filter(username=user_input).first()
                    if user:
                        debug_info.append(f"Found by username: {user.username}")
                    else:
                        debug_info.append(f"No user found with username: {user_input}")
                except Exception as e:
                    debug_info.append(f"Error searching by username: {e}")
            
            if user:
                # Get profile data
                profile_data = get_user_profile_data(user)
                
                # Get customer_id from profile
                customer_id = ''
                if hasattr(user, 'customer_profile') and user.customer_profile:
                    customer_id = user.customer_profile.customer_id or ''
                elif hasattr(user, 'customerprofile'):
                    customer_id = user.customerprofile.customer_id or ''
                
                # Prepare response data
                user_data = {
                    'success': True,
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'customer_id': customer_id,
                        'display_id': customer_id if customer_id else user.username,
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                        'email': user.email,
                        'full_name': f"{user.first_name} {user.last_name}".strip(),
                        'whatsapp_number': profile_data.get('whatsapp_number', ''),
                        'contact_number': profile_data.get('whatsapp_number', ''),
                        'press_name': profile_data.get('press_name', ''),
                        'raw_password': profile_data.get('raw_password', ''),
                        'customer_type': profile_data.get('customer_type', ''),
                    },
                    'debug': debug_info  # Include debug info temporarily
                }
                
                return JsonResponse(user_data)
            else:
                return JsonResponse({
                    'success': False, 
                    'message': f'Customer user with ID "{user_input}" not found.',
                    'debug': debug_info
                })
                
        except Exception as e:
            return JsonResponse({
                'success': False, 
                'message': f'Error fetching customer details: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'message': 'Only GET method allowed'})


# ========================
# RECYCLE BIN API ENDPOINTS
# ========================

def api_test_auth(request):
    """Simple test endpoint to verify authentication"""
    return JsonResponse({
        'authenticated': request.user.is_authenticated,
        'username': request.user.username if request.user.is_authenticated else None,
        'is_admin': is_admin(request.user) if request.user.is_authenticated else False,
        'session_key': request.session.session_key,
        'csrf_token': request.META.get('CSRF_COOKIE'),
    })

def api_db_check(request):
    """Check database for deleted users"""
    try:
        deleted_users = DeletedUser.objects.all()
        return JsonResponse({
            'success': True,
            'count': deleted_users.count(),
            'users': [{
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role,
                'deleted_at': user.deleted_at.isoformat() if user.deleted_at else None
            } for user in deleted_users]
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

def debug_recycle_bin(request):
    """Debug page for testing recycle bin functionality"""
    return render(request, 'debug_recycle_bin.html')

def api_deleted_users(request):
    """API endpoint to get deleted users as JSON"""
    # Check if user is admin for API requests
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    if not is_admin(request.user):
        return JsonResponse({
            'success': False,
            'message': 'Admin access required'
        }, status=403)
        
    if request.method == 'GET':
        try:
            deleted_users = DeletedUser.objects.all().order_by('-deleted_at')
            users_data = []
            
            for deleted_user in deleted_users:
                users_data.append({
                    'id': deleted_user.id,
                    'first_name': deleted_user.first_name,
                    'last_name': deleted_user.last_name,
                    'username': deleted_user.username,
                    'email': deleted_user.email,
                    'role': deleted_user.role,
                    'whatsapp_number': deleted_user.whatsapp_number or '',
                    'press_name': deleted_user.press_name or '',
                    'deleted_at': deleted_user.deleted_at.strftime('%Y-%m-%d %H:%M') if deleted_user.deleted_at else ''
                })
            
            return JsonResponse({
                'success': True,
                'deleted_users': users_data,
                'count': len(users_data)
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error fetching deleted users: {str(e)}'
            }, status=500)
    
    return JsonResponse({'success': False, 'message': 'Only GET method allowed'}, status=405)


def api_restore_user(request, user_id):
    """API endpoint to restore a single user"""
    # Check if user is admin for API requests
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    if not is_admin(request.user):
        return JsonResponse({
            'success': False,
            'message': 'Admin access required'
        }, status=403)
        
    if request.method == 'POST':
        try:
            deleted_user = get_object_or_404(DeletedUser, id=user_id)
            
            # Try to find the original user first
            original_user_exists = False
            user = None
            
            try:
                user = User.objects.get(id=deleted_user.original_id)
                original_user_exists = True
                
                # Restore the original user
                user.is_deleted = False
                user.deleted_at = None
                user.save()
                
                # Update user data from deleted user if needed
                user.first_name = deleted_user.first_name
                user.last_name = deleted_user.last_name
                user.email = deleted_user.email
                user.save()
                
                # Restore or update profile data
                if deleted_user.role == 'Customer':
                    profile, created = CustomerProfile.objects.get_or_create(user=user)
                    if deleted_user.customer_id:
                        profile.customer_id = deleted_user.customer_id
                    if deleted_user.customer_type:
                        profile.customer_type = deleted_user.customer_type
                    if deleted_user.whatsapp_number:
                        profile.whatsapp_number = deleted_user.whatsapp_number
                    if deleted_user.press_name:
                        profile.press_name = deleted_user.press_name
                    if deleted_user.raw_password:
                        profile.raw_password = deleted_user.raw_password
                    profile.save()
                else:  # Staff or Admin
                    profile, created = Profile.objects.get_or_create(user=user)
                    if deleted_user.whatsapp_number:
                        profile.whatsapp_number = deleted_user.whatsapp_number
                    if deleted_user.press_name:
                        profile.press_name = deleted_user.press_name
                    if deleted_user.staff_type:
                        profile.staff_type = deleted_user.staff_type
                    if deleted_user.raw_password:
                        profile.raw_password = deleted_user.raw_password
                    profile.save()
                
            except User.DoesNotExist:
                # Original user doesn't exist, create a new one
                original_user_exists = False
                
                # Check if username already exists (to avoid duplicates)
                if User.objects.filter(username=deleted_user.username).exists():
                    return JsonResponse({
                        'success': False,
                        'message': f'Username {deleted_user.username} already exists. Cannot restore.'
                    })
                
                user = User.objects.create_user(
                    username=deleted_user.username,
                    email=deleted_user.email,
                    first_name=deleted_user.first_name,
                    last_name=deleted_user.last_name,
                    password=deleted_user.raw_password or 'defaultpassword123'
                )
                
                # Assign role
                if deleted_user.role in ['Customer', 'Staff', 'Admin']:
                    group, created = Group.objects.get_or_create(name=deleted_user.role)
                    user.groups.add(group)
                
                # Create profile based on role
                if deleted_user.role == 'Customer':
                    CustomerProfile.objects.create(
                        user=user,
                        customer_id=deleted_user.customer_id,
                        customer_type=deleted_user.customer_type,
                        whatsapp_number=deleted_user.whatsapp_number,
                        press_name=deleted_user.press_name,
                        raw_password=deleted_user.raw_password
                    )
                else:  # Staff or Admin - use Profile model
                    Profile.objects.create(
                        user=user,
                        raw_password=deleted_user.raw_password,
                        whatsapp_number=deleted_user.whatsapp_number,
                        press_name=deleted_user.press_name,
                        staff_type=deleted_user.staff_type
                    )
            
            # Delete from recycle bin
            username = deleted_user.username
            deleted_user.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'User {username} restored successfully'
            })
            
        except DeletedUser.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Deleted user not found'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error restoring user: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'message': 'Only POST method allowed'})


def api_permanent_delete_user(request, user_id):
    """API endpoint to permanently delete a user"""
    # Check if user is admin for API requests
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    if not is_admin(request.user):
        return JsonResponse({
            'success': False,
            'message': 'Admin access required'
        }, status=403)
        
    if request.method == 'POST':
        try:
            deleted_user = get_object_or_404(DeletedUser, id=user_id)
            username = deleted_user.username
            original_user_id = deleted_user.original_id
            
            # Find and hard delete the original user if it exists
            if original_user_id:
                try:
                    user_to_delete = User.objects.get(id=original_user_id)
                    user_to_delete.hard_delete()  # Use hard_delete method to actually remove from database
                except User.DoesNotExist:
                    # Original user record not found, but we can still delete from recycle bin
                    pass
            
            # Always delete the record from DeletedUser model
            deleted_user.delete()
            
            return JsonResponse({
                'success': True,
                'message': f'User {username} permanently deleted'
            })
            
        except DeletedUser.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Deleted user not found'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error permanently deleting user: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'message': 'Only POST method allowed'})


def api_bulk_restore_users(request):
    """API endpoint to restore multiple users"""
    # Check if user is admin for API requests
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    if not is_admin(request.user):
        return JsonResponse({
            'success': False,
            'message': 'Admin access required'
        }, status=403)
        
    if request.method == 'POST':
        try:
            user_ids = request.POST.getlist('user_ids')
            if not user_ids:
                return JsonResponse({
                    'success': False,
                    'message': 'No users selected for restoration'
                })
            
            restored_count = 0
            errors = []
            
            for user_id in user_ids:
                try:
                    deleted_user = DeletedUser.objects.get(id=user_id)
                    
                    # Try to find the original user first
                    original_user_exists = False
                    user = None
                    
                    try:
                        user = User.objects.get(id=deleted_user.original_id)
                        original_user_exists = True
                        
                        # Restore the original user
                        user.is_deleted = False
                        user.deleted_at = None
                        user.save()
                        
                        # Update user data from deleted user if needed
                        user.first_name = deleted_user.first_name
                        user.last_name = deleted_user.last_name
                        user.email = deleted_user.email
                        user.save()
                        
                        # Restore or update profile data
                        if deleted_user.role == 'Customer':
                            profile, created = CustomerProfile.objects.get_or_create(user=user)
                            if deleted_user.customer_id:
                                profile.customer_id = deleted_user.customer_id
                            if deleted_user.customer_type:
                                profile.customer_type = deleted_user.customer_type
                            if deleted_user.whatsapp_number:
                                profile.whatsapp_number = deleted_user.whatsapp_number
                            if deleted_user.press_name:
                                profile.press_name = deleted_user.press_name
                            if deleted_user.raw_password:
                                profile.raw_password = deleted_user.raw_password
                            profile.save()
                        else:  # Staff or Admin
                            profile, created = Profile.objects.get_or_create(user=user)
                            if deleted_user.whatsapp_number:
                                profile.whatsapp_number = deleted_user.whatsapp_number
                            if deleted_user.press_name:
                                profile.press_name = deleted_user.press_name
                            if deleted_user.staff_type:
                                profile.staff_type = deleted_user.staff_type
                            if deleted_user.raw_password:
                                profile.raw_password = deleted_user.raw_password
                            profile.save()
                        
                    except User.DoesNotExist:
                        # Original user doesn't exist, create a new one
                        original_user_exists = False
                        
                        # Check if username already exists (to avoid duplicates)
                        if User.objects.filter(username=deleted_user.username).exists():
                            errors.append(f'Username {deleted_user.username} already exists. Skipping.')
                            continue
                        
                        user = User.objects.create_user(
                            username=deleted_user.username,
                            email=deleted_user.email,
                            first_name=deleted_user.first_name,
                            last_name=deleted_user.last_name,
                            password=deleted_user.raw_password or 'defaultpassword123'
                        )
                        
                        # Assign role
                        if deleted_user.role in ['Customer', 'Staff', 'Admin']:
                            group, created = Group.objects.get_or_create(name=deleted_user.role)
                            user.groups.add(group)
                        
                        # Create profile based on role
                        if deleted_user.role == 'Customer':
                            CustomerProfile.objects.create(
                                user=user,
                                customer_id=deleted_user.customer_id,
                                customer_type=deleted_user.customer_type,
                                whatsapp_number=deleted_user.whatsapp_number,
                                press_name=deleted_user.press_name,
                                raw_password=deleted_user.raw_password
                            )
                        else:  # Staff or Admin - use Profile model
                            Profile.objects.create(
                                user=user,
                                raw_password=deleted_user.raw_password,
                                whatsapp_number=deleted_user.whatsapp_number,
                                press_name=deleted_user.press_name,
                                staff_type=deleted_user.staff_type
                            )
                    
                    # Delete from recycle bin
                    deleted_user.delete()
                    restored_count += 1
                    
                except DeletedUser.DoesNotExist:
                    errors.append(f'User ID {user_id} not found')
                except Exception as e:
                    errors.append(f'Error restoring user ID {user_id}: {str(e)}')
            
            message = f'Successfully restored {restored_count} user(s)'
            if errors:
                message += f'. Errors: {"; ".join(errors)}'
            
            return JsonResponse({
                'success': True,
                'message': message,
                'restored_count': restored_count,
                'errors': errors
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error in bulk restore: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'message': 'Only POST method allowed'})


def api_bulk_permanent_delete_users(request):
    """API endpoint to permanently delete multiple users"""
    # Check if user is admin for API requests
    if not request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'message': 'Authentication required'
        }, status=401)
    
    if not is_admin(request.user):
        return JsonResponse({
            'success': False,
            'message': 'Admin access required'
        }, status=403)
        
    if request.method == 'POST':
        try:
            user_ids = request.POST.getlist('user_ids')
            if not user_ids:
                return JsonResponse({
                    'success': False,
                    'message': 'No users selected for permanent deletion'
                })
            
            deleted_count = 0
            errors = []
            
            for user_id in user_ids:
                try:
                    deleted_user = DeletedUser.objects.get(id=user_id)
                    username = deleted_user.username
                    original_user_id = deleted_user.original_id
                    
                    # Find and hard delete the original user if it exists
                    if original_user_id:
                        try:
                            user_to_delete = User.objects.get(id=original_user_id)
                            user_to_delete.hard_delete()  # Use hard_delete method to actually remove from database
                        except User.DoesNotExist:
                            # Original user record not found, but we can still delete from recycle bin
                            pass
                    
                    # Always delete the record from DeletedUser model
                    deleted_user.delete()
                    deleted_count += 1
                    
                except DeletedUser.DoesNotExist:
                    errors.append(f'User ID {user_id} not found')
                except Exception as e:
                    errors.append(f'Error deleting user ID {user_id}: {str(e)}')
            
            message = f'Successfully deleted {deleted_count} user(s) permanently'
            if errors:
                message += f'. Errors: {"; ".join(errors)}'
            
            return JsonResponse({
                'success': True,
                'message': message,
                'deleted_count': deleted_count,
                'errors': errors
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error in bulk permanent delete: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'message': 'Only POST method allowed'})