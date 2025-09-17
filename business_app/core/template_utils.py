"""
Template utility functions for role-based template resolution.
"""

def get_template_path(base_path, user):
    """
    Get the appropriate template path based on user role.
    
    Args:
        base_path (str): The base template path (e.g., "dashboards/dashboard_home.html")
        user: The current user object
    
    Returns:
        str: The role-specific template path
    """
    # Special case for login template - it's now in the root templates directory
    if base_path == "accounts/login.html":
        return "login.html"
    
    # Handle special case for dashboard home template
    if base_path == "dashboards/dashboard_home.html":
        # For staff users, use the staff version
        if user.groups.filter(name="Staff").exists() and not user.is_superuser:
            return "dashboards/dashboard_home_staff.html"
        # For all other users (including admin), use the admin version
        else:
            return "dashboards/dashboard_home_admin.html"
    
    # Handle special case for record payment template
    if base_path == "payments/record_payment.html":
        # For staff users, use the staff version
        if user.groups.filter(name="Staff").exists() and not user.is_superuser:
            return "payments/record_payment_staff.html"
        # For all other users (including admin), use the admin version
        else:
            return "payments/record_payment_admin.html"
    
    # Handle special case for add user template
    if base_path == "users/add_user.html":
        # For staff users, use the staff version
        if user.groups.filter(name="Staff").exists() and not user.is_superuser:
            return "users/add_user_staff.html"
        # For all other users (including admin), use the admin version
        else:
            return "users/add_user.html"
    
    # Handle special case for all users template
    if base_path == "users/all_users.html":
        # For staff users, use the staff version
        if user.groups.filter(name="Staff").exists() and not user.is_superuser:
            return "users/all_users_staff.html"
        # For all other users (including admin), use the admin version
        else:
            return "users/all_users.html"
    
    # Handle special case for payments templates in staff role
    if base_path.startswith('payments/') and user.groups.filter(name="Staff").exists() and not user.is_superuser:
        # Staff templates for payments are now in payments/ directory
        # Special case for record payment page
        if base_path == "payments/record_payment_admin.html":
            return "payments/record_payment_staff.html"
        return base_path
    
    # Handle special case for dashboards templates in staff role
    if base_path.startswith('dashboards/') and user.groups.filter(name="Staff").exists() and not user.is_superuser:
        # Staff dashboard templates are now in dashboards/ directory
        # Special handling for dashboard home
        if 'dashboard_home' in base_path:
            return "dashboards/dashboard_home_staff.html"
        return base_path
    
    # Handle special case for customer users
    if is_customer(user):
        # For customer payment history, use the template directly
        if base_path == "payments/customer_payment_history.html":
            return "payments/customer_payment_history.html"
        # For dashboard templates, use customer-specific versions
        if base_path.startswith('dashboards/') and 'customer' not in base_path:
            # Replace the generic dashboard template with customer-specific one
            if 'dashboard_home' in base_path:
                # Use the admin dashboard template instead of the deleted customer template
                return "dashboards/dashboard_home_admin.html"
            # For other dashboard templates, use the customer base
            return base_path.replace('dashboards/', 'dashboards/').replace('.html', '_customer.html')
    
    # Admin-only templates
    admin_only_templates = [
        'management/', 
        'payments/payment_management.html'
    ]
    
    # Check if this is an admin-only template
    for admin_template in admin_only_templates:
        if admin_template in base_path:
            if not is_admin(user):
                # Redirect non-admin users to a default template or raise an error
                return "dashboards/dashboard_home_admin.html"  # Default fallback
            return base_path
    
    # For all users, templates are now in the main directories
    return base_path


def get_role_specific_template(base_path, user):
    """
    Alias for get_template_path for backward compatibility.
    """
    return get_template_path(base_path, user)


def is_admin(user):
    """Check if user is admin or superuser"""
    return user.is_superuser or user.groups.filter(name="Admin").exists()


def is_staff_user(user):
    """Check if user is in Staff group (non-superuser staff)"""
    return user.groups.filter(name="Staff").exists()


def is_customer(user):
    """Check if user is a customer (not admin or staff)"""
    return not (is_admin(user) or is_staff_user(user))