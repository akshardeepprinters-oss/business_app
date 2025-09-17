from django.http import JsonResponse
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import Group
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.paginator import Paginator
from .models import Payment
from .forms import PaymentForm
from core.template_utils import get_template_path
from core.decorators import admin_required, staff_required
from jobs.models import Job
from jobs.models import Job

User = get_user_model()


def is_admin(user):
    """Check if user is admin or superuser"""
    return user.is_superuser or user.groups.filter(name="Admin").exists()


def is_staff_user(user):
    """Check if user is in Staff group (non-superuser staff)"""
    return user.groups.filter(name="Staff").exists()


def update_customer_balance(user_id, amount):
    """
    Update customer balance when payment is approved.
    """
    from accounts.models import CustomerProfile
    from decimal import Decimal
    
    try:
        customer_profile = CustomerProfile.objects.get(customer_id=user_id)
        # Reduce customer balance by payment amount (negative because it's a payment)
        customer_profile.balance = Decimal(str(customer_profile.balance)) - Decimal(str(amount))
        customer_profile.save()
    except CustomerProfile.DoesNotExist:
        pass


def update_customer_press_name(user_id, press_name):
    """
    Update customer press name.
    """
    from accounts.models import CustomerProfile
    
    try:
        customer_profile = CustomerProfile.objects.get(customer_id=user_id)
        if press_name and customer_profile.press_name != press_name:
            customer_profile.press_name = press_name
            customer_profile.save()
    except CustomerProfile.DoesNotExist:
        pass


@admin_required
def payment_history_admin(request):
    """
    Admin view for payment history with filtering and pagination.
    """
    from accounts.models import CustomerProfile
    from django.db.models import Q
    
    # Get all payments for admin
    payments = Payment.objects.filter(is_deleted=False).select_related('recorded_by', 'approved_by').order_by('-created_at')
    
    # Get all customers for filter dropdown
    customers = CustomerProfile.objects.all().order_by('customer_id')
    
    # Apply filters
    customer_filter = request.GET.get('customer')
    status_filter = request.GET.get('status')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if customer_filter:
        payments = payments.filter(user_id=customer_filter)
    
    if status_filter:
        payments = payments.filter(status=status_filter)
    
    if date_from:
        payments = payments.filter(created_at__date__gte=date_from)
    
    if date_to:
        payments = payments.filter(created_at__date__lte=date_to)
    
    # Paginate results (10 per page)
    paginator = Paginator(payments, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'payments': page_obj,
        'customers': customers,
        'is_admin': True
    }
    
    return render(request, 'payments/payment_history_admin.html', context)


@admin_required
def record_payment_admin(request):
    """
    Simplified admin version of record payment view.
    """
    from accounts.models import CustomerProfile
    from jobs.models import Job
    
    # Get all customers for the dropdown
    customers = CustomerProfile.objects.all().order_by('customer_id')
    
    # Prepare choices for the form
    customer_choices = [('', 'Select a user...')]
    for customer in customers:
        customer_choices.append((customer.customer_id, f"{customer.customer_id} - {customer.press_name}"))
    
    if request.method == 'POST':
        form = PaymentForm(request.POST)
        form.fields['user_id'].choices = customer_choices
        
        if form.is_valid():
            # Process the payment
            user_id = form.cleaned_data['user_id']
            amount = form.cleaned_data['amount']
            payment_mode = form.cleaned_data['payment_mode']
            payment_date = request.POST.get('payment_date', timezone.now().date())
            press_name = request.POST.get('press_name', '')
            
            # Update press name if provided
            if press_name:
                update_customer_press_name(user_id, press_name)
            
            # Create payment record
            payment = Payment.objects.create(
                user_id=user_id,
                amount=amount,
                payment_mode=payment_mode,
                status='approved',  # Auto-approve for admin
                recorded_by=request.user,
                approved_by=request.user,
                payment_date=payment_date
            )
            
            # Update customer balance
            update_customer_balance(user_id, amount)
            
            # Get selected jobs and update their balances
            selected_jobs = request.POST.getlist('selected_jobs')
            if selected_jobs:
                total_applied = amount
                for job_id in selected_jobs:
                    try:
                        job = Job.objects.get(id=job_id)
                        # Apply payment to job
                        if total_applied > 0:
                            if total_applied >= job.bal_amt:
                                # Fully pay this job
                                payment_amount = job.bal_amt
                                job.received += payment_amount
                                job.bal_amt = 0
                                job.is_fully_paid = True
                                total_applied -= payment_amount
                            else:
                                # Partially pay this job
                                payment_amount = total_applied
                                job.received += payment_amount
                                job.bal_amt -= payment_amount
                                total_applied = 0
                            
                            job.save()
                            
                            # Create PaymentJob relationship
                            from .models import PaymentJob
                            PaymentJob.objects.create(
                                payment=payment,
                                job=job,
                                amount_applied=payment_amount
                            )
                    except Job.DoesNotExist:
                        pass
            
            messages.success(request, 'Payment recorded successfully!')
            return redirect('payments:record_payment_admin')
    else:
        form = PaymentForm()
        form.fields['user_id'].choices = customer_choices
    
    context = {
        'form': form,
        'today_date': timezone.now().date(),
        'is_admin': True
    }
    
    return render(request, 'payments/record_payment_admin.html', context)


@login_required
@admin_required
def new_record_payment(request):
    """
    New simplified payment recording view with modern UI.
    """
    from accounts.models import CustomerProfile
    from jobs.models import Job
    
    # Get all customers for the dropdown
    customers = CustomerProfile.objects.all().order_by('customer_id')
    
    # Prepare choices for the form
    customer_choices = [('', 'Select a user...')]
    for customer in customers:
        customer_choices.append((customer.customer_id, f"{customer.customer_id} - {customer.press_name}"))
    
    if request.method == 'POST':
        form = PaymentForm(request.POST)
        form.fields['user_id'].choices = customer_choices
        
        if form.is_valid():
            # Process the payment
            user_id = form.cleaned_data['user_id']
            amount = form.cleaned_data['amount']
            payment_mode = form.cleaned_data['payment_mode']
            payment_date = request.POST.get('payment_date', timezone.now().date())
            press_name = request.POST.get('press_name', '')
            
            # Update press name if provided
            if press_name:
                update_customer_press_name(user_id, press_name)
            
            # Create payment record
            payment = Payment.objects.create(
                user_id=user_id,
                amount=amount,
                payment_mode=payment_mode,
                status='approved',  # Auto-approve for admin
                recorded_by=request.user,
                approved_by=request.user,
                payment_date=payment_date
            )
            
            # Update customer balance
            update_customer_balance(user_id, amount)
            
            # Get selected jobs and update their balances
            selected_jobs = request.POST.getlist('selected_jobs')
            if selected_jobs:
                total_applied = amount
                for job_id in selected_jobs:
                    try:
                        job = Job.objects.get(id=job_id)
                        # Apply payment to job
                        if total_applied > 0:
                            if total_applied >= job.bal_amt:
                                # Fully pay this job
                                payment_amount = job.bal_amt
                                job.received += payment_amount
                                job.bal_amt = 0
                                job.is_fully_paid = True
                                total_applied -= payment_amount
                            else:
                                # Partially pay this job
                                payment_amount = total_applied
                                job.received += payment_amount
                                job.bal_amt -= payment_amount
                                total_applied = 0
                            
                            job.save()
                            
                            # Create PaymentJob relationship
                            from .models import PaymentJob
                            PaymentJob.objects.create(
                                payment=payment,
                                job=job,
                                amount_applied=payment_amount
                            )
                    except Job.DoesNotExist:
                        pass
            
            messages.success(request, 'Payment recorded successfully!')
            return redirect('payments:record_payment_admin')
    else:
        form = PaymentForm()
        form.fields['user_id'].choices = customer_choices
    
    context = {
        'form': form,
        'today_date': timezone.now().date(),
        'is_admin': True
    }
    
    return render(request, 'payments/record_payment_admin.html', context)


@login_required
def payment_management(request):
    """
    Enhanced payment management view with sorting, filtering, and bulk actions.
    Show a table with: Job No, Customer, Total Amount, Paid Amount, Balance Amount, Status (Paid/Partial/Unpaid).
    Keep this page updated automatically whenever new payments are recorded.
    """
    from django.db.models import Sum, F, Value
    from django.db.models.functions import Coalesce
    from accounts.models import CustomerProfile
    from jobs.models import Job
    from .models import PaymentJob
    
    # Get all non-deleted payments for admins/staff
    if request.user.is_superuser:
        payments = Payment.objects.filter(is_deleted=False).select_related('recorded_by', 'approved_by').order_by('-created_at')
    else:
        payments = Payment.objects.filter(recorded_by=request.user, is_deleted=False).select_related('recorded_by', 'approved_by').order_by('-created_at')
    
    # Enhance payments with customer data and job information
    payment_data = []
    for payment in payments:
        # Try to get customer profile for press name
        customer_profile = payment.get_customer_profile()
        press_name = customer_profile.press_name if customer_profile else "-"
        
        # Calculate balance - this would normally come from customer profile
        balance = 0
        if customer_profile:
            balance = customer_profile.balance if hasattr(customer_profile, 'balance') else 0
        
        # Get jobs linked to this payment
        payment_jobs = payment.paymentjob_set.select_related('job').all()
        
        # For each payment job, we'll create a separate entry
        for payment_job in payment_jobs:
            # Calculate totals for this specific job
            total_amount = payment_job.job.total
            paid_amount = payment_job.amount_applied
            balance_amount = payment_job.job.bal_amt
            
            # Determine overall status
            if balance_amount <= 0:
                status = 'Paid'
            elif paid_amount > 0:
                status = 'Partial'
            else:
                status = 'Unpaid'
            
            payment_data.append({
                'id': payment.id,
                'user_id': payment.user_id,
                'amount': payment.amount,
                'status': payment.status,
                'recorded_by': payment.recorded_by,
                'approved_by': payment.approved_by,
                'created_at': payment.created_at,
                'press_name': press_name,
                'balance': balance,
                'user_profile': customer_profile,
                'payment_jobs': [payment_job],  # Just this specific payment job
                'total_amount': total_amount,
                'paid_amount': paid_amount,
                'balance_amount': balance_amount,
                'payment_status': status
            })
        
        # If there are no payment jobs (advance payment or unprocessed payment), 
        # create a single entry for the payment
        if not payment_jobs:
            # Calculate totals for jobs linked to this payment
            total_amount = sum(pj.job.total for pj in payment_jobs)
            paid_amount = sum(pj.job.received for pj in payment_jobs)
            balance_amount = sum(pj.job.bal_amt for pj in payment_jobs)
            
            # Determine overall status
            if balance_amount <= 0:
                status = 'Paid'
            elif paid_amount > 0:
                status = 'Partial'
            else:
                status = 'Unpaid'
            
            payment_data.append({
                'id': payment.id,
                'user_id': payment.user_id,
                'amount': payment.amount,
                'status': payment.status,
                'recorded_by': payment.recorded_by,
                'approved_by': payment.approved_by,
                'created_at': payment.created_at,
                'press_name': press_name,
                'balance': balance,
                'user_profile': customer_profile,
                'payment_jobs': [],  # No payment jobs
                'total_amount': total_amount,
                'paid_amount': paid_amount,
                'balance_amount': balance_amount,
                'payment_status': status
            })
    
    # Get deleted payments for Recycle Bin
    if request.user.is_superuser:
        deleted_payments = Payment.objects.filter(is_deleted=True).select_related('recorded_by', 'approved_by').order_by('-created_at')
    else:
        deleted_payments = Payment.objects.filter(recorded_by=request.user, is_deleted=True).select_related('recorded_by', 'approved_by').order_by('-created_at')
    
    context = {
        'payments': payment_data,
        'deleted_payments': deleted_payments,
        'is_admin': is_admin(request.user),
        'is_staff': is_staff_user(request.user)
    }
    
    # Use get_template_path for consistent template resolution
    return render(request, get_template_path('payments/payment_management.html', request.user), context)


@login_required
def payment_recycle_bin(request):
    """
    View for the Recycle Bin showing deleted payments.
    """
    from accounts.models import CustomerProfile
    
    # Get deleted payments for admins/staff
    if request.user.is_superuser:
        deleted_payments = Payment.objects.filter(is_deleted=True).select_related('recorded_by', 'approved_by').order_by('-created_at')
    else:
        deleted_payments = Payment.objects.filter(recorded_by=request.user, is_deleted=True).select_related('recorded_by', 'approved_by').order_by('-created_at')
    
    # Enhance deleted payments with customer data
    payment_data = []
    for payment in deleted_payments:
        # Try to get customer profile for press name
        customer_profile = payment.get_customer_profile()
        press_name = customer_profile.press_name if customer_profile else "-"
        
        # Calculate balance - this would normally come from customer profile
        # This is a placeholder calculation
        balance = 0
        if customer_profile:
            # In a real app, this would be derived from the customer's profile or transaction history
            balance = customer_profile.balance if hasattr(customer_profile, 'balance') else 0
        
        payment_data.append({
            'id': payment.id,
            'user_id': payment.user_id,
            'amount': payment.amount,
            'status': payment.status,
            'recorded_by': payment.recorded_by,
            'approved_by': payment.approved_by,
            'created_at': payment.created_at,
            'press_name': press_name,
            'balance': balance,
            'user_profile': customer_profile
        })
    
    context = {
        'deleted_payments': payment_data,
        'is_admin': is_admin(request.user),
        'is_staff': is_staff_user(request.user)
    }
    
    # Use get_template_path for consistent template resolution
    return render(request, get_template_path('payments/payment_recycle_bin.html', request.user), context)


@login_required
def restore_payment(request, payment_id):
    """
    Restore a deleted payment.
    """
    if request.method == "POST":
        # Get the payment
        if request.user.is_superuser:
            payment = get_object_or_404(Payment, id=payment_id, is_deleted=True)
        else:
            payment = get_object_or_404(Payment, id=payment_id, recorded_by=request.user, is_deleted=True)
        
        # Restore the payment
        payment.restore()
        
        messages.success(request, f"Payment #{payment.id} has been restored.")
        return redirect('payments:payment_management')
    
    messages.error(request, "Invalid request method.")
    return redirect('payments:payment_management')


@login_required
@admin_required
def delete_payment(request, payment_id):
    """
    Soft delete a payment.
    """
    if request.method == "POST":
        # Get the payment
        if request.user.is_superuser:
            payment = get_object_or_404(Payment, id=payment_id)
        else:
            payment = get_object_or_404(Payment, id=payment_id, recorded_by=request.user)
        
        # Soft delete the payment
        payment.delete()
        
        # Return JSON response for AJAX requests
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f"Payment #{payment.id} has been moved to Recycle Bin."
            })
        
        messages.success(request, f"Payment #{payment.id} has been moved to Recycle Bin.")
        return redirect('payments:payment_management')
    
    # Return JSON error for AJAX requests
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': False,
            'message': "Invalid request method."
        }, status=400)
    
    messages.error(request, "Invalid request method.")
    return redirect('payments:payment_management')


@login_required
@staff_required
def record_payment(request):
    """
    Handle payment recording for both staff and admin users.
    Staff payments go to pending status, admin payments are auto-approved.
    
    Job Entry Logic:
    - When a new job is created:
      - If the customer pays the full job amount at entry, automatically create a payment record and mark the job as Paid (Balance = 0).
      - If the customer pays a partial amount, record it in the Paid Amount column, and show the remaining amount in the Balance column.
    
    Subsequent Payments:
    - When a customer makes more payments later through this page:
      - Add the new payment to the total Paid Amount.
      - Recalculate and update the Balance Amount (Total – Paid).
      - If Balance reaches 0, automatically mark the job as Fully Paid.
    """
    from django.utils import timezone
    from jobs.models import Job
    from decimal import Decimal
    from .models import PaymentJob
    
    # Get today's date for the form
    today_date = timezone.now()
    
    # Handle AJAX request for payment history
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and request.method == 'GET':
        user_id = request.GET.get('user_id')
        if user_id:
            payments = Payment.objects.filter(user_id=user_id, is_deleted=False).select_related(
                'recorded_by', 'approved_by'
            ).order_by('-created_at')
            
            # Return JSON response with payment data
            payment_data = []
            for payment in payments:
                job_ids = [pj.job.job_no for pj in payment.paymentjob_set.all()]
                total_balance = payment.get_total_balance_amount()
                
                payment_data.append({
                    'id': payment.id,
                    'job_ids': ', '.join(job_ids) if job_ids else 'N/A',
                    'user_id': payment.user_id,
                    'date': payment.payment_date.strftime('%b %d, %Y') if payment.payment_date else payment.created_at.strftime('%b %d, %Y'),
                    'amount': float(payment.amount),
                    'balance': float(total_balance),
                    'status': payment.status
                })
            
            return JsonResponse({
                'success': True,
                'payments': payment_data
            })
    
    if request.method == "POST":
        form = PaymentForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.recorded_by = request.user
            
            # Get additional data from form
            selected_jobs = request.POST.getlist('selected_jobs', [])
            press_name = request.POST.get('press_name', '')
            payment_date = request.POST.get('payment_date', today_date.date())
            payment_mode = request.POST.get('payment_mode', 'cash')
            
            # Set payment date
            if payment_date:
                payment.payment_date = payment_date
            
            # Set payment mode
            payment.payment_mode = payment_mode
            
            # Check if user is admin
            if is_admin(request.user):
                # Admin: Auto-approve payment
                payment.status = 'approved'
                payment.approved_by = request.user
                payment.save()
                
                # Apply payment to selected jobs if any
                # Validate that selected_jobs contains valid job IDs
                valid_job_ids = []
                for job_id in selected_jobs:
                    if job_id and str(job_id).isdigit():
                        valid_job_ids.append(job_id)
                
                # Apply payment to jobs (this will handle both selected jobs and lump sum payments)
                apply_payment_to_jobs(payment, valid_job_ids)
                
                # Update customer balance
                update_customer_balance(payment.user_id, payment.amount)
                
                # Update press name if provided
                if press_name:
                    update_customer_press_name(payment.user_id, press_name)
                
                messages.success(
                    request, 
                    f"Payment of ₹{payment.amount} for user {payment.user_id} has been recorded and approved."
                )
                return redirect('payments:payment_success')
                
            elif is_staff_user(request.user):
                # Staff: Create pending payment
                payment.status = 'pending'
                payment.save()
                
                # Link selected jobs to payment even if pending
                if selected_jobs:
                    for job_id in selected_jobs:
                        # Validate job_id before processing
                        if job_id and str(job_id).isdigit():
                            try:
                                job = Job.objects.get(id=job_id)
                                # Create PaymentJob link
                                PaymentJob.objects.get_or_create(
                                    payment=payment,
                                    job=job,
                                    defaults={'amount_applied': 0}  # Will be updated when approved
                                )
                            except Job.DoesNotExist:
                                pass
                else:
                    # For lump sum payments without job selection, we'll process them when approved
                    # Create a placeholder to indicate this is a lump sum payment
                    pass
                
                # Update press name if provided
                if press_name:
                    update_customer_press_name(payment.user_id, press_name)
                
                messages.success(
                    request, 
                    f"Payment of ₹{payment.amount} for user {payment.user_id} has been recorded and is pending admin approval."
                )
                return redirect('payments:payment_success')
            else:
                messages.error(request, "You don't have permission to record payments.")
                return redirect('payments:record_payment')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PaymentForm()
        
        # If a user is selected via GET parameter, show their payment history
        user_id = request.GET.get('user_id')
        payments = Payment.objects.none()
        if user_id:
            payments = Payment.objects.filter(user_id=user_id, is_deleted=False).select_related(
                'recorded_by', 'approved_by'
            ).order_by('-created_at')
    
    context = {
        'form': form,
        'payments': payments,
        'is_admin': is_admin(request.user),
        'is_staff': is_staff_user(request.user),
        'today_date': today_date,
    }
    
    # Use get_template_path for consistent template resolution
    return render(request, get_template_path('payments/record_payment.html', request.user), context)


@login_required
@admin_required
def pending_payments_list(request):
    """
    View for admins to see all pending payments that need approval.
    """
    if not is_admin(request.user):
        messages.error(request, "You don't have permission to view pending payments.")
        return redirect('accounts:dashboard_home')
    
    pending_payments = Payment.objects.filter(status='pending', is_deleted=False).select_related(
        'recorded_by'
    ).order_by('-created_at')
    
    context = {
        'payments': pending_payments,
        'total_pending': pending_payments.count(),
        'total_amount': sum(payment.amount for payment in pending_payments),
    }
    
    # Only admin should access this page
    return render(request, get_template_path('payments/pending_payments.html', request.user), context)


@login_required
@admin_required
def approve_payment(request, payment_id):
    """
    View for admins to approve a pending payment.
    """
    if not is_admin(request.user):
        messages.error(request, "You don't have permission to approve payments.")
        return redirect('accounts:dashboard_home')
    
    payment = get_object_or_404(Payment, id=payment_id, status='pending', is_deleted=False)
    
    if request.method == "POST":
        # Get selected jobs for this payment
        payment_jobs = payment.paymentjob_set.all()
        selected_job_ids = [pj.job.id for pj in payment_jobs]
        
        # Apply payment to jobs (this will handle both selected jobs and lump sum payments)
        apply_payment_to_jobs(payment, selected_job_ids)
        
        # Update payment status
        payment.status = 'approved'
        payment.approved_by = request.user
        payment.save()
        
        # Update customer balance
        update_customer_balance(payment.user_id, payment.amount)
        
        messages.success(
            request, 
            f"Payment of ₹{payment.amount} for user {payment.user_id} has been approved."
        )
        return redirect('payments:pending_payments_list')
    
    # Get jobs linked to this payment for display
    payment_jobs = payment.paymentjob_set.select_related('job').all()
    
    context = {
        'payment': payment,
        'payment_jobs': payment_jobs,
    }
    
    # Only admin should access this page
    return render(request, get_template_path('payments/approve_payment.html', request.user), context)


@login_required
@admin_required
def reject_payment(request, payment_id):
    """
    View for admins to reject a pending payment.
    """
    if not is_admin(request.user):
        messages.error(request, "You don't have permission to reject payments.")
        return redirect('accounts:dashboard_home')
    
    payment = get_object_or_404(Payment, id=payment_id, status='pending', is_deleted=False)
    
    if request.method == "POST":
        payment.status = 'rejected'
        payment.save()
        
        messages.success(
            request, 
            f"Payment of ₹{payment.amount} for user {payment.user_id} has been rejected."
        )
        return redirect('payments:pending_payments_list')
    
    context = {
        'payment': payment,
    }
    
    # Only admin should access this page
    return render(request, get_template_path('payments/reject_payment.html', request.user), context)


@login_required
def payment_success(request):
    """
    Success page after recording a payment.
    """
    # Check user type and return appropriate template
    return render(request, get_template_path('payments/payment_success.html', request.user))


@login_required
@admin_required
def payment_history(request):
    """
    Enhanced payment history view with sorting, filtering, and bulk actions.
    """
    from django.db.models import Sum, F, Value
    from django.db.models.functions import Coalesce
    from accounts.models import CustomerProfile
    
    # Get all non-deleted payments for admins
    payments = Payment.objects.filter(is_deleted=False).select_related('recorded_by', 'approved_by').order_by('-created_at')
    
    # Enhance payments with customer data
    payment_data = []
    for payment in payments:
        # Try to get customer profile for press name
        customer_profile = payment.get_customer_profile()
        press_name = customer_profile.press_name if customer_profile else "-"
        
        # Calculate balance - this would normally come from customer profile
        # This is a placeholder calculation
        balance = 0
        if customer_profile:
            # In a real app, this would be derived from the customer's profile or transaction history
            balance = customer_profile.balance if hasattr(customer_profile, 'balance') else 0
        
        payment_data.append({
            'id': payment.id,
            'user_id': payment.user_id,
            'amount': payment.amount,
            'status': payment.status,
            'recorded_by': payment.recorded_by,
            'approved_by': payment.approved_by,
            'created_at': payment.created_at,
            'press_name': press_name,
            'balance': balance,
            'user_profile': customer_profile
        })
    
    context = {
        'payments': payment_data,
        'is_admin': True
    }
    
    return render(request, get_template_path('payments/payment_history_new.html', request.user), context)


@login_required
def get_user_jobs(request):
    """
    AJAX view to get pending jobs for a specific user
    """
    user_id = request.GET.get('user_id', None)
    if not user_id:
        return JsonResponse({'error': 'User ID is required'}, status=400)
    
    try:
        # Import models here to avoid circular imports
        from accounts.models import CustomerProfile
        from jobs.models import Job
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        # Get the user object first
        user = None
        customer_profile = None
        
        try:
            # Try to get user by ID first (in case it's passed as database ID)
            if user_id.isdigit():
                user = User.objects.get(id=user_id)
            else:
                # If not a digit, it's likely the customer ID (CUST001, etc.)
                user = User.objects.get(username=user_id)
            
            # Get customer profile for press name and balance
            customer_profile = CustomerProfile.objects.get(user=user)
            press_name = customer_profile.press_name or ""
            current_balance = float(customer_profile.balance) if customer_profile.balance else 0.0
            customer_id = customer_profile.customer_id or user.username
        except User.DoesNotExist:
            # If we can't find the user, try to get customer profile directly by customer_id
            try:
                customer_profile = CustomerProfile.objects.get(customer_id=user_id)
                press_name = customer_profile.press_name or ""
                current_balance = float(customer_profile.balance) if customer_profile.balance else 0.0
                customer_id = user_id
                user = customer_profile.user
            except CustomerProfile.DoesNotExist:
                press_name = ""
                current_balance = 0.0
                customer_id = user_id
                user = None
        except CustomerProfile.DoesNotExist:
            press_name = ""
            current_balance = 0.0
            customer_id = user_id if user else user_id
        
        # Get all jobs for the user with pending balance
        # Filter by press_name (party_name) or customer_id if press_name is empty
        job_filter = Job.objects.filter(bal_amt__gt=0).exclude(
            payment_type__in=['RECEIVED', 'RECIEVED']
        ).order_by('-date')
        
        if press_name:
            # Filter by press name if available
            jobs = job_filter.filter(party_name=press_name)
        elif user:
            # Fallback to filter by customer ID if press name is not available
            jobs = job_filter.filter(party_name=customer_id)
        else:
            # If we can't identify the user, return empty list
            jobs = Job.objects.none()
        
        # Format jobs for response
        jobs_data = []
        for job in jobs:
            jobs_data.append({
                'id': job.id,
                'job_no': job.job_no or f"JOB{job.id:03d}",
                'date': job.date.strftime('%Y-%m-%d') if job.date else '',
                'size': job.job_size,
                'paper': job.paper,
                'quantity': job.quantity,
                'description': job.job_details,
                'total': float(job.total),
                'received': float(job.received),
                'balance': float(job.bal_amt)
            })
        
        return JsonResponse({
            'success': True,
            'jobs': jobs_data,
            'press_name': press_name,
            'customer_balance': current_balance
        })
    except Exception as e:
        return JsonResponse({'error': f'Error fetching jobs: {str(e)}'}, status=500)


@login_required
def get_user_payments(request):
    """
    AJAX view to get payment history for a specific user
    """
    user_id = request.GET.get('user_id', None)
    if not user_id:
        return JsonResponse({'error': 'User ID is required'}, status=400)
    
    try:
        # Get payments for the user
        payments = Payment.objects.filter(user_id=user_id, is_deleted=False).select_related(
            'recorded_by', 'approved_by'
        ).order_by('-created_at')
        
        # Format payments for response
        payment_data = []
        for payment in payments:
            job_ids = [pj.job.job_no for pj in payment.paymentjob_set.all()]
            total_balance = payment.get_total_balance_amount()
            
            payment_data.append({
                'id': payment.id,
                'job_ids': ', '.join(job_ids) if job_ids else 'N/A',
                'user_id': payment.user_id,
                'date': payment.payment_date.strftime('%b %d, %Y') if payment.payment_date else payment.created_at.strftime('%b %d, %Y'),
                'amount': float(payment.amount),
                'balance': float(total_balance),
                'status': payment.status
            })
        
        return JsonResponse({
            'success': True,
            'payments': payment_data
        })
    except Exception as e:
        return JsonResponse({'error': f'Error fetching payments: {str(e)}'}, status=500)


@login_required
def customer_payment_history(request, customer_id):
    """
    View payment history for a specific customer.
    """
    # Get payments for the customer
    payments = Payment.objects.filter(user_id=customer_id, is_deleted=False).select_related(
        'recorded_by', 'approved_by'
    ).order_by('-created_at')
    
    # Get customer profile for additional info
    from accounts.models import CustomerProfile
    try:
        customer_profile = CustomerProfile.objects.get(customer_id=customer_id)
        press_name = customer_profile.press_name
    except CustomerProfile.DoesNotExist:
        press_name = "Unknown Customer"
    
    # Calculate total amount and latest payment
    total_amount = sum(payment.amount for payment in payments)
    latest_payment_amount = payments.first().amount if payments.first() else 0
    
    context = {
        'payments': payments,
        'customer_id': customer_id,
        'press_name': press_name,
        'is_admin': request.user.is_superuser,
        'is_staff': request.user.groups.filter(name="Staff").exists(),
        'total_amount': total_amount,
        'latest_payment_amount': latest_payment_amount
    }
    
    # Use the correct template path - it's now in the customer directory directly
    return render(request, get_template_path('payments/customer_payment_history.html', request.user), context)


@login_required
@admin_required
def edit_payment(request, payment_id):
    """
    Edit an existing payment.
    """
    payment = get_object_or_404(Payment, id=payment_id)
    
    if request.method == "POST":
        # Get the new amount and payment date
        new_amount = request.POST.get('amount')
        new_payment_date = request.POST.get('payment_date')
        
        if new_amount:
            from decimal import Decimal
            new_amount = Decimal(new_amount)
            
            # Store the old amount for balance adjustment
            old_amount = payment.amount
            
            # Update payment
            payment.amount = new_amount
            if new_payment_date:
                payment.payment_date = new_payment_date
            payment.updated_at = timezone.now()
            payment.save()
            
            # Recalculate job balances
            # First, revert the old payment
            revert_payment_from_jobs(payment, old_amount)
            
            # Then apply the new payment
            payment_jobs = payment.paymentjob_set.all()
            job_ids = [pj.job.id for pj in payment_jobs]
            apply_payment_to_jobs(payment, job_ids)
            
            # Update customer balance
            update_customer_balance(payment.user_id, new_amount - old_amount)
            
            messages.success(request, f"Payment #{payment.id} has been updated successfully.")
            return redirect('payments:payment_management')
    
    context = {
        'payment': payment,
        'is_admin': is_admin(request.user),
    }
    
    return render(request, get_template_path('payments/edit_payment.html', request.user), context)


def revert_payment_from_jobs(payment, old_amount):
    """
    Revert a payment from jobs to restore their previous state.
    """
    from decimal import Decimal
    
    # Get all payment jobs for this payment
    payment_jobs = payment.paymentjob_set.all()
    
    # Revert each job to its previous state
    for payment_job in payment_jobs:
        job = payment_job.job
        amount_applied = payment_job.amount_applied
        
        # Revert the applied amount
        job.received = Decimal(str(job.received)) - amount_applied
        job.bal_amt = Decimal(str(job.bal_amt)) + amount_applied
        
        # Reset payment type and fully paid status if needed
        if job.bal_amt > 0 and job.payment_type == 'RECEIVED':
            job.payment_type = ''  # Reset to empty or previous value
            job.is_fully_paid = False
            
        job.save()
        
        # Delete the payment job link
        payment_job.delete()
    
    # Reset the payment amount to 0 or delete it if needed
    # In this case, we're just reverting for recalculation


@login_required
def send_whatsapp_payment_message(request, payment_id):
    """
    Send a WhatsApp message for a payment.
    """
    payment = get_object_or_404(Payment, id=payment_id)
    
    # Get customer profile for WhatsApp number and press name
    customer_profile = payment.get_customer_profile()
    
    if not customer_profile:
        messages.error(request, "Customer profile not found.")
        return redirect('payments:record_payment')
    
    # Get WhatsApp number
    whatsapp_number = customer_profile.whatsapp_number
    press_name = customer_profile.press_name or "Customer"
    
    # Calculate total balance
    total_balance = payment.get_total_balance_amount()
    
    # Format payment date
    payment_date = payment.payment_date or payment.created_at.date()
    
    # Format the date to a more readable format (e.g., "Sep 08, 2025")
    formatted_date = payment_date.strftime("%b %d, %Y")
    
    # Create WhatsApp message in the new format
    message = f"*Job Details Summary*\n\n"
    message += f"{formatted_date} | Payment | - | Qty: 1 | Total: ₹{payment.amount} | Balance: ₹{total_balance}\n"
    message += f"Payment received for outstanding balance\n\n"
    message += f"*Summary*\n"
    message += f"Total Jobs: 1\n"
    message += f"Total Amount: ₹{payment.amount}\n"
    message += f"Total Balance: ₹{total_balance}"
    
    # Create WhatsApp URL
    import urllib.parse
    encoded_message = urllib.parse.quote(message)
    whatsapp_url = f"https://wa.me/{whatsapp_number}?text={encoded_message}"
    
    # Redirect to WhatsApp
    return redirect(whatsapp_url)


def apply_payment_to_jobs(payment, selected_jobs):
    """
    Apply payment amount to selected jobs in order until payment is exhausted.
    Updates job balances and links payment to jobs.
    When a customer makes more payments later:
    - Add the new payment to the total Paid Amount.
    - Recalculate and update the Balance Amount (Total – Paid).
    - If Balance reaches 0, automatically mark the job as Fully Paid.
    """
    from jobs.models import Job
    from decimal import Decimal
    from .models import PaymentJob
    
    if not selected_jobs:
        # If no jobs are selected, fetch all jobs with outstanding balances for this customer
        # ordered by job date (oldest first)
        try:
            # Get customer profile to get the press name
            from accounts.models import CustomerProfile
            customer_profile = CustomerProfile.objects.get(customer_id=payment.user_id)
            press_name = customer_profile.press_name or ""
            
            # Get all jobs for this customer with outstanding balance, ordered by date (oldest first)
            jobs = Job.objects.filter(
                party_name=press_name,
                bal_amt__gt=0
            ).exclude(
                payment_type__in=['RECEIVED', 'RECIEVED']
            ).order_by('date')
            
            # Convert to list of job IDs
            selected_jobs = [job.id for job in jobs]
        except CustomerProfile.DoesNotExist:
            # If we can't find the customer profile, we can't process the payment
            return
    
    remaining_amount = payment.amount
    
    # Process jobs in order (oldest first)
    for job_id in selected_jobs:
        # Validate job_id before processing
        if not job_id or not str(job_id).isdigit():
            continue
            
        if remaining_amount <= 0:
            break
            
        try:
            job = Job.objects.get(id=job_id)
            
            # Calculate how much to apply to this job (minimum of job balance and remaining payment)
            amount_to_apply = min(Decimal(str(job.bal_amt)), remaining_amount)
            
            # Update job balances
            job.received = Decimal(str(job.received)) + amount_to_apply
            job.bal_amt = Decimal(str(job.bal_amt)) - amount_to_apply
            
            # If fully paid, update payment_type and is_fully_paid status
            if job.bal_amt <= 0:
                job.payment_type = 'RECEIVED'
                job.is_fully_paid = True
            
            job.save()
            
            # Create/update PaymentJob link with amount applied
            payment_job, created = PaymentJob.objects.get_or_create(
                payment=payment,
                job=job,
                defaults={'amount_applied': amount_to_apply}
            )
            if not created:
                payment_job.amount_applied = amount_to_apply
                payment_job.save()
            
            # Reduce remaining payment amount
            remaining_amount -= amount_to_apply
            
        except Job.DoesNotExist:
            continue
    
    # If there's still remaining amount after processing all jobs, it's an advance payment
    # This is handled at the UI level with a warning
