"""
Decorators for role-based access control.
"""

from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from functools import wraps
from .template_utils import is_admin, is_staff_user, is_customer


def admin_required(view_func):
    """
    Decorator to ensure only admin users can access a view.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not is_admin(request.user):
            messages.error(request, "You don't have permission to access this page.")
            return redirect('accounts:dashboard_home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def staff_required(view_func):
    """
    Decorator to ensure only staff or admin users can access a view.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not (is_admin(request.user) or is_staff_user(request.user)):
            messages.error(request, "You don't have permission to access this page.")
            return redirect('accounts:dashboard_home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def customer_required(view_func):
    """
    Decorator to ensure only customer users can access a view.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not is_customer(request.user):
            messages.error(request, "You don't have permission to access this page.")
            return redirect('accounts:dashboard_home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view
