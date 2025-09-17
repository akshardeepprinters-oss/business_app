import re
from django import template

register = template.Library()

@register.filter
def get_profile_field(user, field_name):
    """
    Retrieves a field value from either the user's account_profile or customer_profile.
    Usage: {{ user|get_profile_field:'field_name' }}
    """
    if hasattr(user, 'account_profile') and user.account_profile:
        return getattr(user.account_profile, field_name, None)
    elif hasattr(user, 'customer_profile') and user.customer_profile:
        return getattr(user.customer_profile, field_name, None)
    return None

@register.filter(name="digits_only")
def digits_only(value):
    """
    Removes all non-digit characters from a string (e.g. WhatsApp numbers).
    """
    if not value:
        return ""
    return re.sub(r"\D", "", str(value))

@register.filter(name="has_group")
def has_group(user, group_name):
    """Return True if the user belongs to the given group name."""
    try:
        return user.groups.filter(name=group_name).exists()
    except Exception:
        return False

@register.filter(name="get_user_role")
def get_user_role(user):
    """Return the user's role as a string."""
    try:
        if user.is_superuser:
            return "Admin"
        elif user.groups.filter(name="Staff").exists():
            return "Staff"
        elif user.groups.filter(name="Customer").exists():
            return "Customer"
        else:
            # Default to Customer if no specific group
            return "Customer"
    except Exception:
        return "Customer"

@register.filter(name="get_dashboard_title")
def get_dashboard_title(user):
    """Return the appropriate dashboard title based on user role."""
    try:
        role = get_user_role(user)
        return f"{role} Dashboard"
    except Exception:
        return "Dashboard"