#!/usr/bin/env python
import os
import sys
import django
from django.conf import settings

# Add the project directory to the Python path
sys.path.append('/Users/saurabhgaikwad/business_app/business_app')

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth import get_user_model
from accounts.forms import UserEditForm
from accounts.models import Profile, CustomerProfile

User = get_user_model()

def test_password_change():
    print("=== Testing Password Change Functionality ===")
    
    # Create a test user if one doesn't exist
    try:
        user = User.objects.first()
        if not user:
            print("No users found, creating a test user...")
            user = User.objects.create_user(
                username='testuser',
                email='test@example.com',
                first_name='Test',
                last_name='User',
                password='testpassword123'
            )
            # Create a profile for the user
            profile = Profile.objects.create(
                user=user,
                raw_password='testpassword123'
            )
            print(f"Created test user: {user.username}")
        else:
            print(f"Using existing user: {user.username}")
    except Exception as e:
        print(f"Error getting/creating user: {e}")
        return
    
    # Test 1: Change password with new password (different from current)
    print("\n--- Test 1: Change password with new password (different from current) ---")
    form_data = {
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'username': user.username,
        'current_password': 'completelynewpassword123'  # Different password
    }
    
    form = UserEditForm(form_data, instance=user)
    print(f"Form is valid: {form.is_valid()}")
    if not form.is_valid():
        print(f"Form errors: {form.errors}")
    else:
        try:
            saved_user = form.save()
            print(f"User saved successfully: {saved_user.username}")
            print(f"User password changed: {saved_user.check_password('completelynewpassword123')}")
        except Exception as e:
            print(f"Error saving user: {e}")
            import traceback
            traceback.print_exc()
    
    # Test 2: Don't change password (empty password field)
    print("\n--- Test 2: Don't change password (empty password field) ---")
    form_data = {
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'username': user.username,
        'current_password': ''  # Empty password
    }
    
    form = UserEditForm(form_data, instance=user)
    print(f"Form is valid: {form.is_valid()}")
    if not form.is_valid():
        print(f"Form errors: {form.errors}")
    else:
        try:
            saved_user = form.save()
            print(f"User saved successfully: {saved_user.username}")
            # Check if password is still the previous one
            print(f"User password unchanged: {saved_user.check_password('completelynewpassword123')}")
        except Exception as e:
            print(f"Error saving user: {e}")
            import traceback
            traceback.print_exc()
    
    # Test 3: Same password as current (should not update)
    print("\n--- Test 3: Same password as current (should not update) ---")
    form_data = {
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'username': user.username,
        'current_password': 'completelynewpassword123'  # Same as current
    }
    
    form = UserEditForm(form_data, instance=user)
    print(f"Form is valid: {form.is_valid()}")
    if not form.is_valid():
        print(f"Form errors: {form.errors}")
    else:
        try:
            saved_user = form.save()
            print(f"User saved successfully: {saved_user.username}")
            print(f"User password still the same: {saved_user.check_password('completelynewpassword123')}")
        except Exception as e:
            print(f"Error saving user: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n=== Test Complete ===")

if __name__ == '__main__':
    test_password_change()