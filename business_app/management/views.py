from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.db import models
from django.db.models import Sum, Count, Q, F
import datetime
from datetime import timedelta, date
import random
from django.contrib import messages
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter
import io

from core.decorators import admin_required
from core.template_utils import get_template_path
from .models import Supplier, JobSize, Papers, Lamination, Envelope, Stock, UsageTemplate
from .forms import SupplierForm, JobSizeForm, PapersForm, LaminationForm, EnvelopeForm, StockForm, PaperStockForm, UsageTemplateForm
from jobs.models import Job
from payments.models import Payment
from accounts.models import CustomerProfile

from jobs.models import Job
from payments.models import Payment
from accounts.models import CustomerProfile


# Additions Management Views
@login_required
@admin_required
def additions_job_size(request):
    """Job size additions management"""
    items = JobSize.objects.all().order_by('-created_at')
    
    # Handle AJAX request for getting item details
    if request.GET.get('get_item') and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        try:
            item = JobSize.objects.get(id=request.GET.get('get_item'))
            return JsonResponse({
                'success': True,
                'data': {
                    'height': str(item.height),
                    'width': str(item.width),
                    'unit': item.unit,
                    'name': item.name or ''
                }
            })
        except JobSize.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Item not found'})
    
    if request.method == 'POST':
        # Check if this is an edit operation
        item_id = request.POST.get('item_id')
        if item_id:
            try:
                item = JobSize.objects.get(id=item_id)
                form = JobSizeForm(request.POST, instance=item)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Job size '{item}' updated successfully."
                        })
                    messages.success(request, f"Job size '{item}' updated successfully.")
                    return redirect('management:additions_job_size')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
            except JobSize.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Job size not found.'
                    })
                messages.error(request, "Job size not found.")
        else:
            # Add new item
            form = JobSizeForm(request.POST)
            if form.is_valid():
                item = form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': f"Job size '{item}' added successfully!"
                    })
                messages.success(request, f"Job size '{item}' added successfully!")
                return redirect('management:additions_job_size')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
    else:
        form = JobSizeForm()
    
    context = {
        "addition_type": "Job Size",
        "items": items,
        "form": form
    }
    return render(request, get_template_path("management/additions.html", request.user), context)

@login_required
@admin_required
def additions_papers(request):
    """Papers additions management"""
    items = Papers.objects.all().order_by('-created_at')
    
    # Handle AJAX request for getting item details
    if request.GET.get('get_item') and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        try:
            item = Papers.objects.get(id=request.GET.get('get_item'))
            return JsonResponse({
                'success': True,
                'data': {
                    'height': str(item.height),
                    'width': str(item.width),
                    'gsm': item.gsm,
                    'unit': item.unit,
                    'name': item.name or ''
                }
            })
        except Papers.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Item not found'})
    
    if request.method == 'POST':
        # Check if this is an edit operation
        item_id = request.POST.get('item_id')
        if item_id:
            try:
                item = Papers.objects.get(id=item_id)
                form = PapersForm(request.POST, instance=item)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Paper '{item}' updated successfully."
                        })
                    messages.success(request, f"Paper '{item}' updated successfully.")
                    return redirect('management:additions_papers')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
            except Papers.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Paper not found.'
                    })
                messages.error(request, "Paper not found.")
        else:
            # Add new item
            form = PapersForm(request.POST)
            if form.is_valid():
                item = form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': f"Paper '{item}' added successfully!"
                    })
                messages.success(request, f"Paper '{item}' added successfully!")
                return redirect('management:additions_papers')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
    else:
        form = PapersForm()
    
    context = {
        "addition_type": "Papers",
        "items": items,
        "form": form
    }
    return render(request, get_template_path("management/additions.html", request.user), context)

@login_required
@admin_required
def additions_lamination(request):
    """Lamination additions management"""
    items = Lamination.objects.all().order_by('-created_at')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        item_id = request.POST.get('item_id')
        if item_id:
            try:
                item = Lamination.objects.get(id=item_id)
                form = LaminationForm(request.POST, instance=item)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Lamination '{item}' updated successfully."
                        })
                    messages.success(request, f"Lamination '{item}' updated successfully.")
                    return redirect('management:additions_lamination')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Please correct the errors below.',
                            'errors': form.errors
                        })
                    # For non-AJAX requests, we'll re-render the page with the form errors
            except Lamination.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Lamination not found.'
                    })
                messages.error(request, "Lamination not found.")
        else:
            # Add new item
            form = LaminationForm(request.POST)
            if form.is_valid():
                item = form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': f"Lamination '{item}' added successfully!"
                    })
                messages.success(request, f"Lamination '{item}' added successfully!")
                return redirect('management:additions_lamination')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Please correct the errors below.',
                        'errors': form.errors
                    })
    else:
        form = LaminationForm()
    
    context = {
        "addition_type": "Lamination",
        "items": items,
        "form": form
    }
    return render(request, get_template_path("management/additions.html", request.user), context)

@login_required
@admin_required
def additions_envelope(request):
    """Envelope additions management"""
    items = Envelope.objects.all().order_by('-created_at')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        item_id = request.POST.get('item_id')
        if item_id:
            try:
                item = Envelope.objects.get(id=item_id)
                form = EnvelopeForm(request.POST, instance=item)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Envelope '{item}' updated successfully."
                        })
                    messages.success(request, f"Envelope '{item}' updated successfully.")
                    return redirect('management:additions_envelope')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Please correct the errors below.',
                            'errors': form.errors
                        })
                    # For non-AJAX requests, we'll re-render the page with the form errors
            except Envelope.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Envelope not found.'
                    })
                messages.error(request, "Envelope not found.")
        else:
            # Add new item
            form = EnvelopeForm(request.POST)
            if form.is_valid():
                item = form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': f"Envelope '{item}' added successfully!"
                    })
                messages.success(request, f"Envelope '{item}' added successfully!")
                return redirect('management:additions_envelope')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Please correct the errors below.',
                        'errors': form.errors
                    })
    else:
        form = EnvelopeForm()
    
    context = {
        "addition_type": "Envelope",
        "items": items,
        "form": form
    }
    return render(request, get_template_path("management/additions.html", request.user), context)


@login_required
@admin_required
def additions_binding(request):
    """Binding additions management"""
    return render(request, get_template_path("management/additions.html", request.user), {"addition_type": "Binding"})


@login_required
@admin_required
def additions_others(request):
    """Other additions management"""
    return render(request, get_template_path("management/additions.html", request.user), {"addition_type": "Others"})


# Suppliers Management Views
@login_required
@admin_required
def suppliers(request):
    """All suppliers management"""
    suppliers_list = Supplier.objects.all().order_by('name')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        supplier_id = request.POST.get('supplier_id')
        if supplier_id:
            # Edit existing supplier
            try:
                supplier = Supplier.objects.get(id=supplier_id)
                form = SupplierForm(request.POST, instance=supplier)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Supplier '{supplier.name}' updated successfully."
                        })
                    messages.success(request, f"Supplier '{supplier.name}' updated successfully.")
                    return redirect('management:suppliers')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
            except Supplier.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Supplier not found.'
                    })
                messages.error(request, "Supplier not found.")
        else:
            # Add new supplier
            form = SupplierForm(request.POST)
            if form.is_valid():
                form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': "Supplier added successfully!"
                    })
                messages.success(request, "Supplier added successfully!")
                return redirect('management:suppliers')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
    else:
        form = SupplierForm()
    
    context = {
        "supplier_type": "All",
        "suppliers": suppliers_list,
        "form": form
    }
    return render(request, get_template_path("management/suppliers.html", request.user), context)


@login_required
@admin_required
def suppliers_ctp(request):
    """CTP suppliers management"""
    suppliers_list = Supplier.objects.filter(supplier_type='ctp').order_by('name')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        supplier_id = request.POST.get('supplier_id')
        if supplier_id:
            # Edit existing supplier
            try:
                supplier = Supplier.objects.get(id=supplier_id)
                form = SupplierForm(request.POST, instance=supplier)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Supplier '{supplier.name}' updated successfully."
                        })
                    messages.success(request, f"Supplier '{supplier.name}' updated successfully.")
                    return redirect('management:suppliers_ctp')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
            except Supplier.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Supplier not found.'
                    })
                messages.error(request, "Supplier not found.")
        else:
            # Add new supplier
            form = SupplierForm(request.POST)
            if form.is_valid():
                form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': "Supplier added successfully!"
                    })
                messages.success(request, "Supplier added successfully!")
                return redirect('management:suppliers_ctp')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
    else:
        form = SupplierForm(initial={'supplier_type': 'ctp'})
    
    context = {
        "supplier_type": "CTP",
        "suppliers": suppliers_list,
        "form": form
    }
    return render(request, get_template_path("management/suppliers.html", request.user), context)


@login_required
@admin_required
def suppliers_paper(request):
    """Paper suppliers management"""
    suppliers_list = Supplier.objects.filter(supplier_type='paper').order_by('name')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        supplier_id = request.POST.get('supplier_id')
        if supplier_id:
            # Edit existing supplier
            try:
                supplier = Supplier.objects.get(id=supplier_id)
                form = SupplierForm(request.POST, instance=supplier)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Supplier '{supplier.name}' updated successfully."
                        })
                    messages.success(request, f"Supplier '{supplier.name}' updated successfully.")
                    return redirect('management:suppliers_paper')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
            except Supplier.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Supplier not found.'
                    })
                messages.error(request, "Supplier not found.")
        else:
            # Add new supplier
            form = SupplierForm(request.POST)
            if form.is_valid():
                form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': "Supplier added successfully!"
                    })
                messages.success(request, "Supplier added successfully!")
                return redirect('management:suppliers_paper')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
    else:
        form = SupplierForm(initial={'supplier_type': 'paper'})
    
    context = {
        "supplier_type": "Paper",
        "suppliers": suppliers_list,
        "form": form
    }
    return render(request, get_template_path("management/suppliers.html", request.user), context)


@login_required
@admin_required
def suppliers_lamination(request):
    """Lamination suppliers management"""
    suppliers_list = Supplier.objects.filter(supplier_type='lamination').order_by('name')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        supplier_id = request.POST.get('supplier_id')
        if supplier_id:
            # Edit existing supplier
            try:
                supplier = Supplier.objects.get(id=supplier_id)
                form = SupplierForm(request.POST, instance=supplier)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Supplier '{supplier.name}' updated successfully."
                        })
                    messages.success(request, f"Supplier '{supplier.name}' updated successfully.")
                    return redirect('management:suppliers_lamination')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
            except Supplier.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Supplier not found.'
                    })
                messages.error(request, "Supplier not found.")
        else:
            # Add new supplier
            form = SupplierForm(request.POST)
            if form.is_valid():
                form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': "Supplier added successfully!"
                    })
                messages.success(request, "Supplier added successfully!")
                return redirect('management:suppliers_lamination')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
    else:
        form = SupplierForm(initial={'supplier_type': 'lamination'})
    
    context = {
        "supplier_type": "Lamination",
        "suppliers": suppliers_list,
        "form": form
    }
    return render(request, get_template_path("management/suppliers.html", request.user), context)


@login_required
@admin_required
def suppliers_envelope(request):
    """Envelope suppliers management"""
    suppliers_list = Supplier.objects.filter(supplier_type='envelope').order_by('name')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        supplier_id = request.POST.get('supplier_id')
        if supplier_id:
            # Edit existing supplier
            try:
                supplier = Supplier.objects.get(id=supplier_id)
                form = SupplierForm(request.POST, instance=supplier)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Supplier '{supplier.name}' updated successfully."
                        })
                    messages.success(request, f"Supplier '{supplier.name}' updated successfully.")
                    return redirect('management:suppliers_envelope')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
            except Supplier.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Supplier not found.'
                    })
                messages.error(request, "Supplier not found.")
        else:
            # Add new supplier
            form = SupplierForm(request.POST)
            if form.is_valid():
                form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': "Supplier added successfully!"
                    })
                messages.success(request, "Supplier added successfully!")
                return redirect('management:suppliers_envelope')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
    else:
        form = SupplierForm(initial={'supplier_type': 'envelope'})
    
    context = {
        "supplier_type": "Envelope",
        "suppliers": suppliers_list,
        "form": form
    }
    return render(request, get_template_path("management/suppliers.html", request.user), context)


@login_required
@admin_required
def suppliers_binding(request):
    """Binding suppliers management"""
    suppliers_list = Supplier.objects.filter(supplier_type='binding').order_by('name')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        supplier_id = request.POST.get('supplier_id')
        if supplier_id:
            # Edit existing supplier
            try:
                supplier = Supplier.objects.get(id=supplier_id)
                form = SupplierForm(request.POST, instance=supplier)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Supplier '{supplier.name}' updated successfully."
                        })
                    messages.success(request, f"Supplier '{supplier.name}' updated successfully.")
                    return redirect('management:suppliers_binding')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
            except Supplier.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Supplier not found.'
                    })
                messages.error(request, "Supplier not found.")
        else:
            # Add new supplier
            form = SupplierForm(request.POST)
            if form.is_valid():
                form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': "Supplier added successfully!"
                    })
                messages.success(request, "Supplier added successfully!")
                return redirect('management:suppliers_binding')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
    else:
        form = SupplierForm(initial={'supplier_type': 'binding'})
    
    context = {
        "supplier_type": "Binding",
        "suppliers": suppliers_list,
        "form": form
    }
    return render(request, get_template_path("management/suppliers.html", request.user), context)


@login_required
@admin_required
def suppliers_others(request):
    """Other suppliers management"""
    suppliers_list = Supplier.objects.filter(supplier_type='other').order_by('name')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        supplier_id = request.POST.get('supplier_id')
        if supplier_id:
            # Edit existing supplier
            try:
                supplier = Supplier.objects.get(id=supplier_id)
                form = SupplierForm(request.POST, instance=supplier)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Supplier '{supplier.name}' updated successfully."
                        })
                    messages.success(request, f"Supplier '{supplier.name}' updated successfully.")
                    return redirect('management:suppliers_others')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
            except Supplier.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Supplier not found.'
                    })
                messages.error(request, "Supplier not found.")
        else:
            # Add new supplier
            form = SupplierForm(request.POST)
            if form.is_valid():
                form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': "Supplier added successfully!"
                    })
                messages.success(request, "Supplier added successfully!")
                return redirect('management:suppliers_others')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
    else:
        form = SupplierForm(initial={'supplier_type': 'other'})
    
    context = {
        "supplier_type": "Other",
        "suppliers": suppliers_list,
        "form": form
    }
    return render(request, get_template_path("management/suppliers.html", request.user), context)


@login_required
@admin_required
def delete_supplier(request, supplier_id):
    """Delete a supplier"""
    try:
        supplier = Supplier.objects.get(id=supplier_id)
        supplier_type = supplier.supplier_type  # Store the raw supplier_type value
        supplier_name = supplier.name
        supplier.delete()
        messages.success(request, f"{supplier_name} ({supplier.get_supplier_type_display()}) was deleted successfully.")
    except Supplier.DoesNotExist:
        messages.error(request, "Supplier not found.")
        return redirect('management:suppliers')
    
    # Redirect back to the appropriate supplier list
    if supplier_type == "ctp":
        return redirect('management:suppliers_ctp')
    elif supplier_type == "paper":
        return redirect('management:suppliers_paper')
    elif supplier_type == "lamination":
        return redirect('management:suppliers_lamination')
    elif supplier_type == "envelope":
        return redirect('management:suppliers_envelope')
    elif supplier_type == "binding":
        return redirect('management:suppliers_binding')
    elif supplier_type == "other":
        return redirect('management:suppliers_others')
    else:
        return redirect('management:suppliers')


@login_required
@admin_required
def bulk_delete_suppliers(request):
    """Delete multiple suppliers at once"""
    if request.method == "POST":
        supplier_ids = request.POST.getlist('supplier_ids')
        if supplier_ids:
            deleted_count = 0
            for supplier_id in supplier_ids:
                try:
                    supplier = Supplier.objects.get(id=supplier_id)
                    supplier.delete()
                    deleted_count += 1
                except Supplier.DoesNotExist:
                    pass
            
            if deleted_count == 1:
                messages.success(request, f"1 supplier was deleted successfully.")
            else:
                messages.success(request, f"{deleted_count} suppliers were deleted successfully.")
        else:
            messages.error(request, "No suppliers were selected for deletion.")
    
    # Redirect back to the previous page or to the main suppliers page
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    else:
        return redirect('management:suppliers')


@login_required
@admin_required
def edit_supplier(request, supplier_id):
    """Edit an existing supplier"""
    try:
        supplier = Supplier.objects.get(id=supplier_id)
    except Supplier.DoesNotExist:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'Supplier not found.'
            })
        messages.error(request, "Supplier not found.")
        return redirect('management:suppliers')
    
    if request.method == "POST":
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f"Supplier '{supplier.name}' updated successfully."
                })
            messages.success(request, f"Supplier '{supplier.name}' updated successfully.")
            
            # Redirect based on supplier type
            supplier_type = supplier.supplier_type  # Use the raw supplier_type value
            if supplier_type == "ctp":
                return redirect('management:suppliers_ctp')
            elif supplier_type == "paper":
                return redirect('management:suppliers_paper')
            elif supplier_type == "lamination":
                return redirect('management:suppliers_lamination')
            elif supplier_type == "envelope":
                return redirect('management:suppliers_envelope')
            elif supplier_type == "binding":
                return redirect('management:suppliers_binding')
            elif supplier_type == "other":
                return redirect('management:suppliers_others')
            else:
                return redirect('management:suppliers')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Form validation failed.',
                    'errors': form.errors
                })
            # If not AJAX, re-render the form with errors
            context = {
                "form": form,
                "supplier": supplier,
                "supplier_type": supplier.get_supplier_type_display(),
                "is_edit": True
            }
            return render(request, get_template_path("management/edit_supplier.html", request.user), context)
    else:
        form = SupplierForm(instance=supplier)
    
    # For AJAX requests with GET method, we don't render a template
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' and request.method != "POST":
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method.'
        })
    
    context = {
        "form": form,
        "supplier": supplier,
        "supplier_type": supplier.get_supplier_type_display(),
        "is_edit": True
    }
    return render(request, get_template_path("management/edit_supplier.html", request.user), context)


@login_required
@admin_required
def get_supplier_details(request, supplier_id):
    """API to get supplier details for editing"""
    try:
        supplier = Supplier.objects.get(id=supplier_id)
        return JsonResponse({
            'success': True,
            'supplier': {
                'id': supplier.id,
                'name': supplier.name,
                'phone': supplier.phone,
                'supplier_type': supplier.supplier_type,
                'type_display': supplier.get_supplier_type_display()
            }
        })
    except Supplier.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Supplier not found'
        })


@login_required
def get_suppliers(request):
    """API to get suppliers based on type"""
    supplier_type = request.GET.get('type', '')
    
    if supplier_type:
        suppliers = Supplier.objects.filter(supplier_type=supplier_type).values('id', 'name')
    else:
        suppliers = Supplier.objects.all().values('id', 'name', 'supplier_type')
    
    return JsonResponse({
        'success': True,
        'suppliers': list(suppliers)
    })

@login_required
def get_additions(request):
    """API to get all additions data"""
    try:
        job_sizes = JobSize.objects.all().values('id', 'height', 'width', 'unit', 'name')
        papers = Papers.objects.all().values('id', 'height', 'width', 'gsm', 'unit', 'name')
        laminations = Lamination.objects.all().values('id', 'height', 'width', 'lamination_type', 'name')
        envelopes = Envelope.objects.all().values('id', 'height', 'width', 'name')
        
        return JsonResponse({
            'success': True,
            'additions': {
                'job_sizes': list(job_sizes),
                'papers': list(papers),
                'laminations': list(laminations),
                'envelopes': list(envelopes)
            }
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error fetching additions: {str(e)}'
        })

@login_required
def get_stock(request):
    """API to get all stock data"""
    try:
        stock_items = Stock.objects.all().values('id', 'name', 'material_type', 'quantity', 'quantity_unit', 'reorder_level')
        
        return JsonResponse({
            'success': True,
            'stock': list(stock_items)
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error fetching stock: {str(e)}'
        })





# Export functions for supplier reports
@login_required
@admin_required
def export_supplier_report_pdf(request, supplier_type):
    """Export supplier report to PDF"""
    # Get supplier_id and date range from query parameters
    supplier_id = request.GET.get('supplier_id')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    # Parse dates if provided
    if start_date and end_date:
        from datetime import datetime
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    # Create a file-like buffer to receive PDF data
    buffer = io.BytesIO()
    
    # Create the PDF object, using the buffer as its "file."
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    # Add title
    p.setFont("Helvetica-Bold", 16)
    
    # Get supplier name and type if supplier_id is provided
    supplier_name = "Supplier"
    supplier_type_display = ""
    if supplier_id:
        try:
            supplier = Supplier.objects.get(id=supplier_id)
            supplier_name = supplier.name
            supplier_type_display = supplier.get_supplier_type_display()
        except Supplier.DoesNotExist:
            pass
    
    title = f"{supplier_name} Report"
    p.drawString(50, height - 50, title)
    
    # Add date range if provided
    p.setFont("Helvetica", 10)
    if start_date and end_date:
        p.drawString(50, height - 70, f"Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    p.drawString(50, height - 85, f"Generated on: {date.today().strftime('%Y-%m-%d')}")
    
    # Get real data from database
    data = []
    headers = []
    
    if supplier_id:
        try:
            supplier = Supplier.objects.get(id=supplier_id)
            
            # Get jobs related to this supplier based on supplier type with date filtering
            if supplier.supplier_type == 'lamination':
                # For lamination suppliers, get jobs with lamination entries
                jobs_query = Job.objects.filter(lami_size__icontains=supplier.name)
                if start_date and end_date:
                    jobs_query = jobs_query.filter(date__gte=start_date, date__lte=end_date)
                jobs = jobs_query
                headers = ['Date', 'Party Name', 'Description', 'Job Size', 'Type', 'Amount']
                data = [headers]
                for job in jobs:
                    data.append([
                        job.date.strftime('%Y-%m-%d'),
                        job.party_name,
                        job.job_details,
                        job.job_size,
                        supplier.get_supplier_type_display(),
                        f"₹{float(job.total):.2f}"
                    ])
            elif supplier.supplier_type == 'paper':
                # For paper suppliers, get jobs with paper entries
                jobs_query = Job.objects.filter(paper_by__icontains=supplier.name)
                if start_date and end_date:
                    jobs_query = jobs_query.filter(date__gte=start_date, date__lte=end_date)
                jobs = jobs_query
                headers = ['Date', 'Party Name', 'Description', 'Paper Size', 'GSM', 'Amount']
                data = [headers]
                for job in jobs:
                    data.append([
                        job.date.strftime('%Y-%m-%d'),
                        job.party_name,
                        job.job_details,
                        job.job_size,
                        job.paper,
                        f"₹{float(job.total):.2f}"
                    ])
            elif supplier.supplier_type == 'ctp':
                # For CTP suppliers, get jobs with CTP entries
                jobs_query = Job.objects.filter(ctp__icontains=supplier.name)
                if start_date and end_date:
                    jobs_query = jobs_query.filter(date__gte=start_date, date__lte=end_date)
                jobs = jobs_query
                headers = ['Date', 'Party Name', 'Description', 'CTP Size', 'Amount']
                data = [headers]
                for job in jobs:
                    data.append([
                        job.date.strftime('%Y-%m-%d'),
                        job.party_name,
                        job.job_details,
                        job.job_size,
                        f"₹{float(job.total):.2f}"
                    ])
            elif supplier.supplier_type == 'stock':
                # For stock suppliers, get stock usage data
                stock_items = Stock.objects.filter(supplier=supplier)
                headers = ['Date', 'Item', 'In', 'Out', 'Balance']
                data = [headers]
                for item in stock_items:
                    data.append([
                        item.created_at.strftime('%Y-%m-%d') if item.created_at else '-',
                        item.name,
                        str(item.quantity) if item.quantity_unit == 'rim' else '-',
                        '-',
                        str(item.quantity)
                    ])
        except Supplier.DoesNotExist:
            # Use sample data if supplier not found
            pass
        except Exception as e:
            # Handle any other errors
            pass
    
    # If no data was fetched, use sample data
    if not data:
        if supplier_type == 'lamination':
            headers = ['Date', 'Party Name', 'Description', 'Job Size', 'Type', 'Amount']
            data = [
                headers,
                ['2023-06-01', 'ABC Printers', 'Business Cards', '3.5 × 2 inches', 'Glossy', '₹1,200.00'],
                ['2023-06-05', 'XYZ Graphics', 'Brochure', '8.5 × 11 inches', 'Matte', '₹3,500.00']
            ]
        elif supplier_type == 'paper':
            headers = ['Date', 'Party Name', 'Description', 'Paper Size', 'GSM', 'Amount']
            data = [
                headers,
                ['2023-06-02', 'DEF Solutions', 'Flyers', '8.5 × 11 inches', '120', '₹2,400.00'],
                ['2023-06-07', 'GHI Enterprises', 'Posters', '12 × 18 inches', '150', '₹4,200.00']
            ]
        elif supplier_type == 'ctp':
            headers = ['Date', 'Party Name', 'Description', 'CTP Size', 'Amount']
            data = [
                headers,
                ['2023-06-03', 'JKL Press', 'Magazine', '8.5 × 11 inches', '₹5,000.00'],
                ['2023-06-08', 'MNO Publishing', 'Book', '6 × 9 inches', '₹7,800.00']
            ]
        elif supplier_type == 'stock':
            headers = ['Date', 'Item', 'In', 'Out', 'Balance']
            data = [
                headers,
                ['2023-06-04', 'Art Paper (A4)', '500 sheets', '', '500 sheets'],
                ['2023-06-09', 'Ink (Black)', '2 liters', '', '2 liters']
            ]
        else:
            headers = ['Date', 'Details', 'Amount']
            data = [
                headers,
                ['2023-06-01', 'Sample Item', '₹1,000.00'],
                ['2023-06-02', 'Another Item', '₹2,000.00']
            ]
    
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
    
    # Calculate table position
    table.wrapOn(p, width, height)
    table.drawOn(p, 50, height - 200 - len(data) * 20)
    
    # Close the PDF object cleanly
    p.showPage()
    p.save()
    
    # Get the value of the BytesIO buffer and write it to the response
    pdf = buffer.getvalue()
    buffer.close()
    
    # Generate filename with supplier name, type and month
    filename_date = date.today().strftime('%Y-%m')
    if start_date:
        filename_date = start_date.strftime('%Y-%m')
    
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{supplier_name.replace(" ", "_")}_{supplier_type_display.replace(" ", "_")}_{filename_date}.pdf"'
    return response


@login_required
@admin_required
def export_supplier_report_excel(request, supplier_type):
    """Export supplier report to Excel"""
    # Get supplier_id and date range from query parameters
    supplier_id = request.GET.get('supplier_id')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    # Parse dates if provided
    if start_date and end_date:
        from datetime import datetime
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    # Create a workbook and add a worksheet
    output = io.BytesIO()
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    
    # Get supplier name and type if supplier_id is provided
    supplier_name = "Supplier"
    supplier_type_display = ""
    if supplier_id:
        try:
            supplier = Supplier.objects.get(id=supplier_id)
            supplier_name = supplier.name
            supplier_type_display = supplier.get_supplier_type_display()
            worksheet.title = f"{supplier_name} Report"
        except Supplier.DoesNotExist:
            worksheet.title = f"{supplier_type.title()} Report"
    else:
        worksheet.title = f"{supplier_type.title()} Report"
    
    # Add title and date range
    worksheet['A1'] = f"{supplier_name} Report"
    worksheet['A1'].font = Font(bold=True, size=14)
    
    if start_date and end_date:
        worksheet['A2'] = f"Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
        worksheet['A2'].font = Font(italic=True)
        worksheet['A3'] = f"Generated on: {date.today().strftime('%Y-%m-%d')}"
    else:
        worksheet['A2'] = f"Generated on: {date.today().strftime('%Y-%m-%d')}"
    
    # Get real data from database
    headers = []
    data = []
    
    if supplier_id:
        try:
            supplier = Supplier.objects.get(id=supplier_id)
            
            # Get jobs related to this supplier based on supplier type with date filtering
            if supplier.supplier_type == 'lamination':
                # For lamination suppliers, get jobs with lamination entries
                jobs_query = Job.objects.filter(lami_size__icontains=supplier.name)
                if start_date and end_date:
                    jobs_query = jobs_query.filter(date__gte=start_date, date__lte=end_date)
                jobs = jobs_query
                headers = ['Date', 'Party Name', 'Description', 'Job Size', 'Type', 'Amount']
                for job in jobs:
                    data.append([
                        job.date.strftime('%Y-%m-%d'),
                        job.party_name,
                        job.job_details,
                        job.job_size,
                        supplier.get_supplier_type_display(),
                        f"₹{float(job.total):.2f}"
                    ])
            elif supplier.supplier_type == 'paper':
                # For paper suppliers, get jobs with paper entries
                jobs_query = Job.objects.filter(paper_by__icontains=supplier.name)
                if start_date and end_date:
                    jobs_query = jobs_query.filter(date__gte=start_date, date__lte=end_date)
                jobs = jobs_query
                headers = ['Date', 'Party Name', 'Description', 'Paper Size', 'GSM', 'Amount']
                for job in jobs:
                    data.append([
                        job.date.strftime('%Y-%m-%d'),
                        job.party_name,
                        job.job_details,
                        job.job_size,
                        job.paper,
                        f"₹{float(job.total):.2f}"
                    ])
            elif supplier.supplier_type == 'ctp':
                # For CTP suppliers, get jobs with CTP entries
                jobs_query = Job.objects.filter(ctp__icontains=supplier.name)
                if start_date and end_date:
                    jobs_query = jobs_query.filter(date__gte=start_date, date__lte=end_date)
                jobs = jobs_query
                headers = ['Date', 'Party Name', 'Description', 'CTP Size', 'Amount']
                for job in jobs:
                    data.append([
                        job.date.strftime('%Y-%m-%d'),
                        job.party_name,
                        job.job_details,
                        job.job_size,
                        f"₹{float(job.total):.2f}"
                    ])
            elif supplier.supplier_type == 'stock':
                # For stock suppliers, get stock usage data
                stock_items = Stock.objects.filter(supplier=supplier)
                headers = ['Date', 'Item', 'In', 'Out', 'Balance']
                for item in stock_items:
                    data.append([
                        item.created_at.strftime('%Y-%m-%d') if item.created_at else '-',
                        item.name,
                        str(item.quantity) if item.quantity_unit == 'rim' else '-',
                        '-',
                        str(item.quantity)
                    ])
        except Supplier.DoesNotExist:
            # Use sample data if supplier not found
            pass
        except Exception as e:
            # Handle any other errors
            pass
    
    # If no data was fetched, use sample data
    if not headers:
        if supplier_type == 'lamination':
            headers = ['Date', 'Party Name', 'Description', 'Job Size', 'Type', 'Amount']
            data = [
                ['2023-06-01', 'ABC Printers', 'Business Cards', '3.5 × 2 inches', 'Glossy', '₹1,200.00'],
                ['2023-06-05', 'XYZ Graphics', 'Brochure', '8.5 × 11 inches', 'Matte', '₹3,500.00']
            ]
        elif supplier_type == 'paper':
            headers = ['Date', 'Party Name', 'Description', 'Paper Size', 'GSM', 'Amount']
            data = [
                ['2023-06-02', 'DEF Solutions', 'Flyers', '8.5 × 11 inches', '120', '₹2,400.00'],
                ['2023-06-07', 'GHI Enterprises', 'Posters', '12 × 18 inches', '150', '₹4,200.00']
            ]
        elif supplier_type == 'ctp':
            headers = ['Date', 'Party Name', 'Description', 'CTP Size', 'Amount']
            data = [
                ['2023-06-03', 'JKL Press', 'Magazine', '8.5 × 11 inches', '₹5,000.00'],
                ['2023-06-08', 'MNO Publishing', 'Book', '6 × 9 inches', '₹7,800.00']
            ]
        elif supplier_type == 'stock':
            headers = ['Date', 'Item', 'In', 'Out', 'Balance']
            data = [
                ['2023-06-04', 'Art Paper (A4)', '500 sheets', '', '500 sheets'],
                ['2023-06-09', 'Ink (Black)', '2 liters', '', '2 liters']
            ]
        else:
            headers = ['Date', 'Details', 'Amount']
            data = [
                ['2023-06-01', 'Sample Item', '₹1,000.00'],
                ['2023-06-02', 'Another Item', '₹2,000.00']
            ]
    
    # Write headers (starting from row 5 to leave space for title and dates)
    header_row = 5
    for col_num, header in enumerate(headers, 1):
        cell = worksheet.cell(row=header_row, column=col_num, value=header)
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="9966CC", end_color="9966CC", fill_type="solid")
        cell.font = Font(color="FFFFFF")
    
    # Write data
    for row_num, row_data in enumerate(data, header_row + 1):
        for col_num, cell_value in enumerate(row_data, 1):
            worksheet.cell(row=row_num, column=col_num, value=cell_value)
    
    # Adjust column widths
    for column in worksheet.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = (max_length + 2)
        worksheet.column_dimensions[column_letter].width = adjusted_width
    
    # Save the workbook
    workbook.save(output)
    output.seek(0)
    
    # Generate filename with supplier name, type and month
    filename_date = date.today().strftime('%Y-%m')
    if start_date:
        filename_date = start_date.strftime('%Y-%m')
    
    # Create the HttpResponse
    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{supplier_name.replace(" ", "_")}_{supplier_type_display.replace(" ", "_")}_{filename_date}.xlsx"'
    return response


@login_required
@admin_required
def additions_overview(request):
    """Overview of all additions data"""
    from jobs.models import Job
    
    # Get all unique values for analysis
    job_sizes = Job.objects.values_list('job_size', flat=True).distinct().exclude(job_size='')
    papers = Job.objects.values_list('paper', flat=True).distinct().exclude(paper='')
    ctp_suppliers = Job.objects.values_list('ctp', flat=True).distinct().exclude(ctp='')
    paper_suppliers = Job.objects.values_list('paper_by', flat=True).distinct().exclude(paper_by='')
    
    # Get recent jobs for context
    recent_jobs = Job.objects.all().order_by('-date')[:50]
    
    # Statistics
    total_jobs = Job.objects.count()
    total_revenue = Job.objects.aggregate(total=models.Sum('total'))['total'] or 0
    total_received = Job.objects.aggregate(received=models.Sum('received'))['received'] or 0
    total_balance = Job.objects.aggregate(balance=models.Sum('bal_amt'))['balance'] or 0
    
    context = {
        'job_sizes': sorted(job_sizes),
        'papers': sorted(papers),
        'ctp_suppliers': sorted(ctp_suppliers),
        'paper_suppliers': sorted(paper_suppliers),
        'recent_jobs': recent_jobs,
        'total_jobs': total_jobs,
        'total_revenue': total_revenue,
        'total_received': total_received,
        'total_balance': total_balance,
    }
    return render(request, get_template_path("management/additions_overview.html", request.user), context)


@login_required
def get_job_sizes(request):
    """API to get all job sizes for dropdowns"""
    try:
        job_sizes = JobSize.objects.all().values('id', 'height', 'width', 'unit', 'name')
        formatted_sizes = []
        
        for size in job_sizes:
            if size['name']:
                display_text = size['name']
            else:
                display_text = f"{size['height']} × {size['width']} {size['unit']}"
            
            formatted_sizes.append({
                'id': size['id'],
                'value': display_text,
                'display_text': display_text
            })
        
        return JsonResponse({
            'success': True,
            'job_sizes': formatted_sizes
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error fetching job sizes: {str(e)}'
        })


@login_required
def get_papers(request):
    """API to get all papers for dropdowns"""
    try:
        papers = Papers.objects.all().values('id', 'height', 'width', 'gsm', 'unit', 'name')
        formatted_papers = []
        
        for paper in papers:
            if paper['name']:
                display_text = paper['name']
            else:
                display_text = f"{paper['gsm']} GSM"
            
            formatted_papers.append({
                'id': paper['id'],
                'value': display_text,
                'display_text': display_text
            })
        
        return JsonResponse({
            'success': True,
            'papers': formatted_papers
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error fetching papers: {str(e)}'
        })


@login_required
@admin_required
def get_laminations(request):
    """API to get all laminations for dropdowns"""
    try:
        laminations = Lamination.objects.all().values('id', 'height', 'width', 'lamination_type', 'name')
        formatted_laminations = []
        
        for lamination in laminations:
            if lamination['name']:
                display_text = lamination['name']
            else:
                display_text = lamination['lamination_type'].replace('_', ' ').title()
            
            formatted_laminations.append({
                'id': lamination['id'],
                'display_text': display_text,
                'value': display_text,
                'lamination_type': lamination['lamination_type']
            })
        
        return JsonResponse({
            'success': True,
            'laminations': formatted_laminations
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error fetching laminations: {str(e)}'
        })


@login_required
@admin_required
def get_job_size_details(request, item_id):
    try:
        item = JobSize.objects.get(id=item_id)
        return JsonResponse({
            'success': True,
            'data': {
                'height': str(item.height),
                'width': str(item.width),
                'unit': item.unit,
                'name': item.name or ''
            }
        })
    except JobSize.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Job size not found'
        })


@login_required
def get_additions(request):
    """API to get all additions data"""
    try:
        job_sizes = JobSize.objects.all().values('id', 'height', 'width', 'unit', 'name')
        papers = Papers.objects.all().values('id', 'height', 'width', 'gsm', 'unit', 'name')
        laminations = Lamination.objects.all().values('id', 'height', 'width', 'lamination_type', 'name')
        envelopes = Envelope.objects.all().values('id', 'height', 'width', 'name')
        
        # Format job sizes
        formatted_job_sizes = []
        for size in job_sizes:
            if size['name']:
                display_text = size['name']
            else:
                display_text = f"{size['height']} × {size['width']} {size['unit']}"
            
            formatted_job_sizes.append({
                'id': size['id'],
                'value': display_text,
                'display_text': display_text
            })
        
        # Format papers
        formatted_papers = []
        for paper in papers:
            if paper['name']:
                display_text = paper['name']
            else:
                display_text = f"{paper['gsm']} GSM"
            
            formatted_papers.append({
                'id': paper['id'],
                'value': display_text,
                'display_text': display_text
            })
        
        # Format laminations
        formatted_laminations = []
        for lamination in laminations:
            if lamination['name']:
                display_text = lamination['name']
            else:
                display_text = lamination['lamination_type'].replace('_', ' ').title()
            
            formatted_laminations.append({
                'id': lamination['id'],
                'value': display_text,
                'display_text': display_text
            })
        
        # Format envelopes
        formatted_envelopes = []
        for envelope in envelopes:
            if envelope['name']:
                display_text = envelope['name']
            else:
                display_text = f"{envelope['height']} × {envelope['width']}"
            
            formatted_envelopes.append({
                'id': envelope['id'],
                'value': display_text,
                'display_text': display_text
            })
        
        return JsonResponse({
            'success': True,
            'additions': {
                'job_sizes': formatted_job_sizes,
                'papers': formatted_papers,
                'laminations': formatted_laminations,
                'envelopes': formatted_envelopes
            }
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error fetching additions: {str(e)}'
        })

        return JsonResponse({'success': False, 'message': 'Item not found'})

@login_required
@admin_required
def get_paper_details(request, item_id):
    try:
        item = Papers.objects.get(id=item_id)
        return JsonResponse({
            'success': True,
            'data': {
                'height': str(item.height),
                'width': str(item.width),
                'gsm': item.gsm,
                'unit': item.unit,
                'name': item.name or ''
            }
        })
    except Papers.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Item not found'})

@login_required
@admin_required
def get_lamination_details(request, item_id):
    try:
        item = Lamination.objects.get(id=item_id)
        return JsonResponse({
            'success': True,
            'data': {
                'height': str(item.height),
                'width': str(item.width),
                'lamination_type': item.lamination_type,
                'name': item.name or ''
            }
        })
    except Lamination.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Item not found'})

@login_required
@admin_required
def get_envelope_details(request, item_id):
    try:
        item = Envelope.objects.get(id=item_id)
        return JsonResponse({
            'success': True,
            'data': {
                'height': str(item.height),
                'width': str(item.width),
                'name': item.name or ''
            }
        })
    except Envelope.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Item not found'})


@login_required
@admin_required
def stock_management(request):
    """Stock management overview page"""
    # Redirect to paper stock by default
    return redirect('management:stock_paper')

@login_required
@admin_required
def stock_paper(request):
    """Paper stock management"""
    stocks = Stock.objects.filter(material_type='paper').order_by('-created_at')
    low_stock_items = Stock.objects.filter(material_type='paper', quantity__lte=F('reorder_level')).order_by('name')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        item_id = request.POST.get('item_id')
        if item_id:
            try:
                item = Stock.objects.get(id=item_id)
                form = PaperStockForm(request.POST, instance=item)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Paper stock '{item.name}' updated successfully."
                        })
                    messages.success(request, f"Paper stock '{item.name}' updated successfully.")
                    return redirect('management:stock_paper')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
                    for field, errors in form.errors.items():
                        for error in errors:
                            messages.error(request, f"{field}: {error}")
                    return render(request, get_template_path("management/stock.html", request.user), {
                        "stock_type": "Paper",
                        "current_tab": "paper",
                        "stocks": stocks,
                        "low_stock_items": low_stock_items,
                        "form": form
                    })
            except Stock.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Stock item not found.'
                    })
                messages.error(request, "Stock item not found.")
        else:
            # Add new item
            form = PaperStockForm(request.POST)
            if form.is_valid():
                item = form.save()
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': f"Paper stock '{item.name}' added successfully!"
                    })
                messages.success(request, f"Paper stock '{item.name}' added successfully!")
                return redirect('management:stock_paper')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
                for field, errors in form.errors.items():
                    for error in errors:
                        messages.error(request, f"{field}: {error}")
                return render(request, get_template_path("management/stock.html", request.user), {
                    "stock_type": "Paper",
                    "current_tab": "paper",
                    "stocks": stocks,
                    "low_stock_items": low_stock_items,
                    "form": form
                })
    else:
        # Use the specialized paper stock form
        form = PaperStockForm()
    
    context = {
        "stock_type": "Paper",
        "current_tab": "paper",
        "stocks": stocks,
        "low_stock_items": low_stock_items,
        "form": form
    }
    return render(request, get_template_path("management/stock.html", request.user), context)

@login_required
@admin_required
def stock_ink(request):
    """Ink stock management"""
    stocks = Stock.objects.filter(material_type='ink').order_by('-created_at')
    low_stock_items = Stock.objects.filter(material_type='ink', quantity__lte=F('reorder_level')).order_by('name')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        item_id = request.POST.get('item_id')
        if item_id:
            try:
                item = Stock.objects.get(id=item_id)
                form = StockForm(request.POST, instance=item)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Ink stock '{item.name}' updated successfully."
                        })
                    messages.success(request, f"Ink stock '{item.name}' updated successfully.")
                    return redirect('management:stock_ink')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
                    for field, errors in form.errors.items():
                        for error in errors:
                            messages.error(request, f"{field}: {error}")
                    return render(request, get_template_path("management/stock.html", request.user), {
                        "stock_type": "Ink",
                        "current_tab": "ink",
                        "stocks": stocks,
                        "low_stock_items": low_stock_items,
                        "form": form
                    })
            except Stock.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Stock item not found.'
                    })
                messages.error(request, "Stock item not found.")
        else:
            # Add new item
            form = StockForm(request.POST)
            if form.is_valid():
                # Set material_type to 'ink' manually
                item = form.save(commit=False)
                item.material_type = 'ink'
                item.save()
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': f"Ink stock '{item.name}' added successfully!"
                    })
                messages.success(request, f"Ink stock '{item.name}' added successfully!")
                return redirect('management:stock_ink')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
                for field, errors in form.errors.items():
                    for error in errors:
                        messages.error(request, f"{field}: {error}")
                return render(request, get_template_path("management/stock.html", request.user), {
                    "stock_type": "Ink",
                    "current_tab": "ink",
                    "stocks": stocks,
                    "low_stock_items": low_stock_items,
                    "form": form
                })
    else:
        # Pre-set the material type to ink
        form = StockForm(initial={'material_type': 'ink'})
    
    context = {
        "stock_type": "Ink",
        "current_tab": "ink",
        "stocks": stocks,
        "low_stock_items": low_stock_items,
        "form": form
    }
    return render(request, get_template_path("management/stock.html", request.user), context)

@login_required
@admin_required
def stock_chemicals(request):
    """Chemicals stock management"""
    stocks = Stock.objects.filter(material_type='chemicals').order_by('-created_at')
    low_stock_items = Stock.objects.filter(material_type='chemicals', quantity__lte=F('reorder_level')).order_by('name')
    
    if request.method == 'POST':
        # Check if this is an edit operation
        item_id = request.POST.get('item_id')
        if item_id:
            try:
                item = Stock.objects.get(id=item_id)
                form = StockForm(request.POST, instance=item)
                if form.is_valid():
                    form.save()
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': f"Chemical stock '{item.name}' updated successfully."
                        })
                    messages.success(request, f"Chemical stock '{item.name}' updated successfully.")
                    return redirect('management:stock_chemicals')
                else:
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Form validation failed.',
                            'errors': form.errors
                        })
                    for field, errors in form.errors.items():
                        for error in errors:
                            messages.error(request, f"{field}: {error}")
                    return render(request, get_template_path("management/stock.html", request.user), {
                        "stock_type": "Chemicals",
                        "current_tab": "chemicals",
                        "stocks": stocks,
                        "low_stock_items": low_stock_items,
                        "form": form
                    })
            except Stock.DoesNotExist:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Stock item not found.'
                    })
                messages.error(request, "Stock item not found.")
        else:
            # Add new item
            form = StockForm(request.POST)
            if form.is_valid():
                # Set material_type to 'chemicals' manually
                item = form.save(commit=False)
                item.material_type = 'chemicals'
                item.save()
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': f"Chemical stock '{item.name}' added successfully!"
                    })
                messages.success(request, f"Chemical stock '{item.name}' added successfully!")
                return redirect('management:stock_chemicals')
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Form validation failed.',
                        'errors': form.errors
                    })
                for field, errors in form.errors.items():
                    for error in errors:
                        messages.error(request, f"{field}: {error}")
                return render(request, get_template_path("management/stock.html", request.user), {
                    "stock_type": "Chemicals",
                    "current_tab": "chemicals",
                    "stocks": stocks,
                    "low_stock_items": low_stock_items,
                    "form": form
                })
    else:
        # Pre-set the material type to chemicals
        form = StockForm(initial={'material_type': 'chemicals'})
    
    context = {
        "stock_type": "Chemicals",
        "current_tab": "chemicals",
        "stocks": stocks,
        "low_stock_items": low_stock_items,
        "form": form
    }
    return render(request, get_template_path("management/stock.html", request.user), context)

@login_required
@admin_required
def delete_stock(request, stock_id):
    """Delete a stock item"""
    if request.method == 'POST':
        try:
            stock = Stock.objects.get(id=stock_id)
            stock_name = stock.name
            stock.delete()
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f"Stock item '{stock_name}' deleted successfully."
                })
            messages.success(request, f"Stock item '{stock_name}' deleted successfully.")
            
            # Get the current tab
            current_tab = stock.material_type
            if current_tab == 'paper':
                return redirect('management:stock_paper')
            elif current_tab == 'ink':
                return redirect('management:stock_ink')
            elif current_tab == 'chemicals':
                return redirect('management:stock_chemicals')
            else:
                return redirect('management:stock_management')
        except Stock.DoesNotExist:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Stock item not found.'
                })
            messages.error(request, "Stock item not found.")
            return redirect('management:stock_management')
    
    # If not POST or AJAX, redirect to the stock management page
    return redirect('management:stock_management')


@login_required
@admin_required
def bulk_delete_stock(request):
    """Bulk delete stock items"""
    if request.method == 'POST':
        stock_ids = request.POST.getlist('stock_ids')
        if stock_ids:
            try:
                # Get the material type of the first item to determine redirect
                first_stock = Stock.objects.filter(id=stock_ids[0]).first()
                material_type = first_stock.material_type if first_stock else None
                
                # Delete the items
                deleted_count = Stock.objects.filter(id__in=stock_ids).delete()[0]
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': f'{deleted_count} stock items deleted successfully.'
                    })
                messages.success(request, f'{deleted_count} stock items deleted successfully.')
                
                # Redirect based on material type
                if material_type == 'paper':
                    return redirect('management:stock_paper')
                elif material_type == 'ink':
                    return redirect('management:stock_ink')
                elif material_type == 'chemicals':
                    return redirect('management:stock_chemicals')
                else:
                    return redirect('management:stock_management')
            except Exception as e:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': f'Error deleting stock items: {str(e)}'
                    })
                messages.error(request, f"Error deleting stock items: {str(e)}")
                return redirect('management:stock_management')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'No stock items selected.'
                })
            messages.error(request, "No stock items selected.")
            return redirect('management:stock_management')
    
    # If not POST, redirect to the stock management page
    return redirect('management:stock_management')
import datetime
from datetime import timedelta

from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.db.models import Sum




@login_required
@admin_required
def usage_templates(request):
    """Manage usage templates for ink and chemicals - redirect to stock management"""
    return redirect('management:stock_management')


@login_required
@admin_required
def reports(request, report_type='daily'):
    """Display reports page"""
    from jobs.models import Job
    from payments.models import Payment
    from accounts.models import CustomerProfile, User
    from .models import JobSize, Papers, Lamination, Envelope, Stock, Supplier
    
    # Get today's date
    today = datetime.date.today()
    
    # Check for custom date range in GET parameters
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    
    # Parse custom dates if provided
    if start_date_str and end_date_str:
        try:
            start_date = datetime.datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            # If parsing fails, fall back to default report type dates
            start_date = None
            end_date = None
    else:
        start_date = None
        end_date = None
    
    # Set date range based on report type if no custom dates provided
    if not start_date or not end_date:
        if report_type == 'daily':
            start_date = end_date = today
        elif report_type == 'weekly':
            start_date = today - timedelta(days=today.weekday())
            end_date = start_date + timedelta(days=6)
        elif report_type == 'monthly':
            start_date = today.replace(day=1)
            if today.month == 12:
                end_date = today.replace(day=31)
            else:
                end_date = today.replace(month=today.month+1, day=1) - timedelta(days=1)
        elif report_type == 'quarterly':
            quarter = (today.month - 1) // 3 + 1
            start_date = today.replace(month=(quarter-1)*3 + 1, day=1)
            if quarter == 4:
                end_date = today.replace(month=12, day=31)
            else:
                end_date = today.replace(month=quarter*3 + 1, day=1) - timedelta(days=1)
        elif report_type == 'semi-annual':
            if today.month <= 6:
                start_date = today.replace(month=1, day=1)
                end_date = today.replace(month=6, day=30)
            else:
                start_date = today.replace(month=7, day=1)
                end_date = today.replace(month=12, day=31)
        elif report_type == 'annual':
            start_date = today.replace(month=1, day=1)
            end_date = today.replace(month=12, day=31)
        else:
            start_date = end_date = today
    
    # Get customer filter
    selected_customer_id = request.GET.get('customer_id')
    
    # Get data for the report
    jobs_query = Job.objects.filter(date__gte=start_date, date__lte=end_date)
    
    # Apply customer filter if selected
    if selected_customer_id:
        jobs_query = jobs_query.filter(party_name__icontains=selected_customer_id)
    
    jobs = jobs_query
    total_jobs = jobs.count()
    
    # Calculate revenue
    total_revenue = jobs.aggregate(total=Sum('total'))['total'] or 0
    
    # Get pending jobs
    pending_jobs_query = jobs.filter(bal_amt__gt=0)
    pending_jobs = pending_jobs_query.count()
    
    # Get new customers (registered during the period)
    new_customers = CustomerProfile.objects.filter(
        user__date_joined__date__gte=start_date,
        user__date_joined__date__lte=end_date
    ).count()
    
    # Get all suppliers
    suppliers = Supplier.objects.all().order_by('name')
    
    # Get all customers for filter dropdown
    customers = User.objects.filter(groups__name='Customer', is_deleted=False).order_by('first_name', 'last_name')
    
    # Get material data for modals
    job_sizes = JobSize.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    papers = Papers.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    laminations = Lamination.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    envelopes = Envelope.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    
    context = {
        'report_type': report_type.title(),
        'today': today,
        'start_date': start_date,
        'end_date': end_date,
        'total_jobs': total_jobs,
        'total_revenue': total_revenue,
        'pending_jobs': pending_jobs,
        'new_customers': new_customers,
        'jobs': jobs[:10],  # Limit to 10 recent jobs for display
        'job_sizes': job_sizes,
        'papers': papers,
        'laminations': laminations,
        'envelopes': envelopes,
        'suppliers': suppliers,  # Add suppliers to context
        'customers': customers,
        'selected_customer_id': selected_customer_id,
    }
    
    return render(request, get_template_path("management/reports.html", request.user), context)


@login_required
@admin_required
def get_supplier_report_data(request, supplier_id):
    """API endpoint to get supplier report data"""
    try:
        supplier = Supplier.objects.get(id=supplier_id)
        
        # Get date range from query parameters
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        # Parse dates if provided
        if start_date and end_date:
            from datetime import datetime
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Get jobs related to this supplier based on supplier type with date filtering
        if supplier.supplier_type == 'lamination':
            # For lamination suppliers, get jobs with lamination entries
            jobs_query = Job.objects.filter(lami_size__icontains=supplier.name)
            if start_date and end_date:
                jobs_query = jobs_query.filter(date__gte=start_date, date__lte=end_date)
            jobs = jobs_query
            data = []
            for job in jobs:
                data.append({
                    'date': job.date.strftime('%Y-%m-%d'),
                    'party_name': job.party_name,
                    'description': job.job_details,
                    'job_size': job.job_size,
                    'type': supplier.get_supplier_type_display(),
                    'amount': f"{float(job.total):.2f}"
                })
        elif supplier.supplier_type == 'paper':
            # For paper suppliers, get jobs with paper entries
            jobs_query = Job.objects.filter(paper_by__icontains=supplier.name)
            if start_date and end_date:
                jobs_query = jobs_query.filter(date__gte=start_date, date__lte=end_date)
            jobs = jobs_query
            data = []
            for job in jobs:
                data.append({
                    'date': job.date.strftime('%Y-%m-%d'),
                    'party_name': job.party_name,
                    'description': job.job_details,
                    'paper_size': job.job_size,
                    'gsm': job.paper,
                    'amount': f"{float(job.total):.2f}"
                })
        elif supplier.supplier_type == 'ctp':
            # For CTP suppliers, get jobs with CTP entries
            jobs_query = Job.objects.filter(ctp__icontains=supplier.name)
            if start_date and end_date:
                jobs_query = jobs_query.filter(date__gte=start_date, date__lte=end_date)
            jobs = jobs_query
            data = []
            for job in jobs:
                data.append({
                    'date': job.date.strftime('%Y-%m-%d'),
                    'party_name': job.party_name,
                    'description': job.job_details,
                    'ctp_size': job.job_size,
                    'amount': f"{float(job.total):.2f}"
                })
        elif supplier.supplier_type == 'stock':
            # For stock suppliers, get stock usage data
            # This is a simplified example - you might need to adjust based on your actual data model
            stock_items = Stock.objects.filter(supplier=supplier)
            data = []
            for item in stock_items:
                data.append({
                    'date': item.created_at.strftime('%Y-%m-%d') if item.created_at else '-',
                    'item': item.name,
                    'in': str(item.quantity) if item.quantity_unit == 'rim' else '-',
                    'out': '-',
                    'balance': str(item.quantity)
                })
        else:
            data = []
        
        return JsonResponse({
            'success': True,
            'supplier': {
                'id': supplier.id,
                'name': supplier.name,
                'type': supplier.get_supplier_type_display(),
                'type_key': supplier.supplier_type
            },
            'data': data
        })
    except Supplier.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Supplier not found'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error fetching supplier data: {str(e)}'
        })


@login_required
@admin_required
def get_stock_by_material_type(request):
    """Get stock items by material type"""
    material_type = request.GET.get('material_type')
    if material_type:
        stock_items = Stock.objects.filter(material_type=material_type)
        data = [
            {
                'id': stock.id,
                'name': stock.name,
                'height': stock.height,
                'width': stock.width,
                'paper_type': stock.paper_type,
                'quantity': stock.quantity,
                'quantity_unit': stock.quantity_unit,
                'supplier_id': stock.supplier.id if stock.supplier else None,
                'reorder_level': stock.reorder_level,
                'cost_per_unit': stock.cost_per_unit
            }
            for stock in stock_items
        ]
        return JsonResponse({'success': True, 'stock_items': data})
    return JsonResponse({'success': False, 'message': 'Material type not specified.'})


@login_required
@admin_required
def delete_stock_items(request):
    """Delete selected stock items"""
    if request.method == 'POST':
        stock_ids = request.POST.getlist('stock_ids[]')
        material_type = request.POST.get('material_type')
        if stock_ids:
            try:
                # Delete the items
                deleted_count = Stock.objects.filter(id__in=stock_ids).delete()[0]
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': f'{deleted_count} stock items deleted successfully.'
                    })
                messages.success(request, f'{deleted_count} stock items deleted successfully.')
                
                # Redirect based on material type
                if material_type == 'paper':
                    return redirect('management:stock_paper')
                elif material_type == 'ink':
                    return redirect('management:stock_ink')
                elif material_type == 'chemicals':
                    return redirect('management:stock_chemicals')
                else:
                    return redirect('management:stock_management')
            except Exception as e:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': f'Error deleting stock items: {str(e)}'
                    })
                messages.error(request, f"Error deleting stock items: {str(e)}")
                return redirect('management:stock_management')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'No stock items selected.'
                })
            messages.error(request, "No stock items selected.")
            return redirect('management:stock_management')
    
    # If not POST, redirect to the stock management page
    return redirect('management:stock_management')

@login_required
@admin_required
def get_paper_stock(request, stock_id):
    """Get paper stock details for editing"""
    try:
        stock = Stock.objects.get(id=stock_id, material_type='paper')
        data = {
            'id': stock.id,
            'name': stock.name,
            'height': stock.height,
            'width': stock.width,
            'paper_type': stock.paper_type,
            'quantity': stock.quantity,
            'quantity_unit': stock.quantity_unit,
            'supplier_id': stock.supplier.id if stock.supplier else None,
            'reorder_level': stock.reorder_level,
            'cost_per_unit': stock.cost_per_unit
        }
        return JsonResponse({'success': True, 'stock': data})
    except Stock.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Stock item not found.'})


@login_required
@admin_required
def export_report_pdf(request, report_type):
    """Export report as PDF"""
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report.pdf"'
    
    doc = SimpleDocTemplate(response, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], alignment=1)
    story.append(Paragraph(f'{report_type} Report', title_style))
    story.append(Spacer(1, 12))
    
    # Get data based on report type
    today = datetime.date.today()
    if report_type.lower() == 'daily':
        start_date = end_date = today
    elif report_type.lower() == 'weekly':
        start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=6)
    elif report_type.lower() == 'monthly':
        start_date = today.replace(day=1)
        if today.month == 12:
            end_date = today.replace(day=31)
        else:
            end_date = today.replace(month=today.month+1, day=1) - datetime.timedelta(days=1)
    else:
        start_date = end_date = today
    
    jobs = Job.objects.filter(date__gte=start_date, date__lte=end_date)
    job_sizes = JobSize.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    papers = Papers.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    laminations = Lamination.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    envelopes = Envelope.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    
    # Materials sections
    sections = [
        ('Job Sizes', job_sizes, ['Height', 'Width', 'Unit', 'Name']),
        ('Papers', papers, ['Height', 'Width', 'GSM', 'Name']),
        ('Laminations', laminations, ['Height', 'Width', 'Type', 'Name']),
        ('Envelopes', envelopes, ['Height', 'Width', 'Type', 'Name'])
    ]
    
    for section_name, items, headers in sections:
        if items.exists():
            story.append(Paragraph(section_name, styles['Heading2']))
            
            data = [headers]
            for item in items:
                if section_name == 'Job Sizes':
                    row = [str(item.height), str(item.width), item.unit, item.name or '-']
                elif section_name == 'Papers':
                    row = [str(item.height), str(item.width), str(item.gsm), item.name or '-']
                elif section_name == 'Laminations':
                    row = [str(item.height), str(item.width), item.get_lamination_type_display(), item.name or '-']
                elif section_name == 'Envelopes':
                    row = [str(item.height), str(item.width), item.name or '-']
                data.append(row)
            
            table = Table(data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(table)
            story.append(Spacer(1, 12))
    
    doc.build(story)
    return response


@login_required
@admin_required
def export_report_excel(request, report_type):
    """Export report as Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f'{report_type} Report'
    
    # Header style
    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
    header_alignment = Alignment(horizontal='center')
    
    # Get data based on report type
    today = datetime.date.today()
    if report_type.lower() == 'daily':
        start_date = end_date = today
    elif report_type.lower() == 'weekly':
        start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=6)
    elif report_type.lower() == 'monthly':
        start_date = today.replace(day=1)
        if today.month == 12:
            end_date = today.replace(day=31)
        else:
            end_date = today.replace(month=today.month+1, day=1) - datetime.timedelta(days=1)
    else:
        start_date = end_date = today
    
    job_sizes = JobSize.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    papers = Papers.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    laminations = Lamination.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    envelopes = Envelope.objects.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
    
    row = 1
    
    # Job Sizes
    if job_sizes.exists():
        ws.cell(row=row, column=1, value='Job Sizes').font = Font(bold=True, size=14)
        row += 2
        
        headers = ['Height', 'Width', 'Unit', 'Name']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        row += 1
        
        for item in job_sizes:
            ws.cell(row=row, column=1, value=str(item.height))
            ws.cell(row=row, column=2, value=str(item.width))
            ws.cell(row=row, column=3, value=item.unit)
            ws.cell(row=row, column=4, value=item.name or '-')
            row += 1
        row += 2
    
    # Papers
    if papers.exists():
        ws.cell(row=row, column=1, value='Papers').font = Font(bold=True, size=14)
        row += 2
        
        headers = ['Height', 'Width', 'GSM', 'Name']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
        row += 1
        
        for item in papers:
            ws.cell(row=row, column=1, value=str(item.height))
            ws.cell(row=row, column=2, value=str(item.width))
            ws.cell(row=row, column=3, value=item.gsm)
            ws.cell(row=row, column=4, value=item.name or '-')
            row += 1
        row += 2
    
    # Laminations
    if laminations.exists():
        ws.cell(row=row, column=1, value='Laminations').font = Font(bold=True, size=14)
        row += 2
        
        headers = ['Height', 'Width', 'Type', 'Name']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
        row += 1
        
        for item in laminations:
            ws.cell(row=row, column=1, value=str(item.height))
            ws.cell(row=row, column=2, value=str(item.width))
            ws.cell(row=row, column=3, value=item.get_lamination_type_display())
            ws.cell(row=row, column=4, value=item.name or '-')
            row += 1
        row += 2
    
    # Envelopes
    if envelopes.exists():
        ws.cell(row=row, column=1, value='Envelopes').font = Font(bold=True, size=14)
        row += 2
        
        headers = ['Height', 'Width', 'Name']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
        row += 1
        
        for item in envelopes:
            ws.cell(row=row, column=1, value=str(item.height))
            ws.cell(row=row, column=2, value=str(item.width))
            ws.cell(row=row, column=3, value=item.name or '-')
            row += 1
    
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
        adjusted_width = (max_length + 2) * 1.2
        ws.column_dimensions[column_letter].width = adjusted_width
    
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report.xlsx"'
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    response.write(output.getvalue())
    
    return response





@login_required
@admin_required
def delete_usage_template(request, template_id):
    """Delete a usage template - redirect to stock management"""
    messages.error(request, "Usage templates have been moved to stock management.")
    return redirect('management:stock_management')


@login_required
@admin_required
def get_stock_by_material_type(request):
    """API to get stock items filtered by material type"""
    material_type = request.GET.get('material_type')
    if material_type:
        stocks = Stock.objects.filter(material_type=material_type).values('id', 'name')
        return JsonResponse({
            'success': True,
            'stocks': list(stocks)
        })
    return JsonResponse({'success': False, 'message': 'Material type required'})

@login_required
@admin_required
def reorder_suppliers(request):
    """API to reorder suppliers"""
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        supplier_ids = data.get('supplier_ids', [])
        
        for index, supplier_id in enumerate(supplier_ids):
            Supplier.objects.filter(id=supplier_id).update(order_index=index)
        
        return JsonResponse({'success': True})
    return JsonResponse({'success': False})

@login_required
@admin_required
def reorder_additions(request):
    """API to reorder additions"""
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        item_type = data.get('type')
        item_ids = data.get('item_ids', [])
        
        if item_type == 'job_sizes':
            for index, item_id in enumerate(item_ids):
                JobSize.objects.filter(id=item_id).update(order_index=index)
        elif item_type == 'papers':
            for index, item_id in enumerate(item_ids):
                Papers.objects.filter(id=item_id).update(order_index=index)
        
        return JsonResponse({'success': True})
    return JsonResponse({'success': False})

@login_required
@admin_required
def reorder_stock(request):
    """API to reorder stock items"""
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        stock_ids = data.get('stock_ids', [])
        
        for index, stock_id in enumerate(stock_ids):
            Stock.objects.filter(id=stock_id).update(order_index=index)
        
        return JsonResponse({'success': True})
@login_required
@admin_required
def reorder_stock(request):
    """API to reorder stock items"""
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        stock_ids = data.get('stock_ids', [])
        
        for index, stock_id in enumerate(stock_ids):
            Stock.objects.filter(id=stock_id).update(order_index=index)
        
        return JsonResponse({'success': True})
    return JsonResponse({'success': False})


@login_required
@admin_required
def usage_templates(request):
    """Manage usage templates for ink and chemicals - redirect to stock management"""
    return redirect('management:stock_management')