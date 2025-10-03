# accounts/password_utils.py
# Utility functions for password management

from django.contrib.auth import get_user_model
from .models import Profile, CustomerProfile

User = get_user_model()

def change_user_password(user_id, new_password):
    """
    Change a user's password and update it in their profile.
    
    Args:
        user_id (int): The ID of the user whose password to change
        new_password (str): The new password to set
        
    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        # Get the user
        user = User.objects.get(id=user_id)
        
        # Set the new password
        user.set_password(new_password)
        user.save()
        
        # Update the raw password in the appropriate profile
        if hasattr(user, 'account_profile') and user.account_profile:
            user.account_profile.raw_password = new_password
            user.account_profile.save()
            return True, "Password updated successfully for staff/admin user"
        elif hasattr(user, 'customer_profile') and user.customer_profile:
            user.customer_profile.raw_password = new_password
            user.customer_profile.save()
            return True, "Password updated successfully for customer user"
        else:
            # If no profile exists, return success but with a warning
            return True, "Password updated but no profile found to update raw password"
            
    except User.DoesNotExist:
        return False, f"User with ID {user_id} not found"
    except Exception as e:
        return False, f"Error updating password: {str(e)}"

def get_user_raw_password(user):
    """
    Get the raw password from a user's profile.
    
    Args:
        user: The User object
        
    Returns:
        str: The raw password or empty string if not found
    """
    if hasattr(user, 'account_profile') and user.account_profile:
        return user.account_profile.raw_password or ""
    elif hasattr(user, 'customer_profile') and user.customer_profile:
        return user.customer_profile.raw_password or ""
    return ""