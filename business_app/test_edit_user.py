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

def test_edit_user_form():
    print("=== Testing Edit User Form Functionality ===")
    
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
            
        # Test updating user details with password change
        print("\n--- Test: Update user details with password change ---")
        form_data = {
            'first_name': 'Updated',
            'last_name': 'Name',
            'email': 'updated@example.com',
            'username': user.username,
            'current_password': 'newpassword123'
        }
        
        form = UserEditForm(form_data, instance=user)
        print(f"Form is valid: {form.is_valid()}")
        if not form.is_valid():
            print(f"Form errors: {form.errors}")
        else:
            try:
                saved_user = form.save()
                print(f"User saved successfully: {saved_user.username}")
                print(f"User first name updated: {saved_user.first_name}")
                print(f"User password changed: {saved_user.check_password('newpassword123')}")
            except Exception as e:
                print(f"Error saving user: {e}")
                import traceback
                traceback.print_exc()
                
        # Test updating user details without password change
        print("\n--- Test: Update user details without password change ---")
        form_data = {
            'first_name': 'Another Update',
            'last_name': 'Last Name',
            'email': 'another@example.com',
            'username': user.username,
            'current_password': 'newpassword123'  # Same as current
        }
        
        form = UserEditForm(form_data, instance=user)
        print(f"Form is valid: {form.is_valid()}")
        if not form.is_valid():
            print(f"Form errors: {form.errors}")
        else:
            try:
                saved_user = form.save()
                print(f"User saved successfully: {saved_user.username}")
                print(f"User first name updated: {saved_user.first_name}")
                print(f"User password unchanged: {saved_user.check_password('newpassword123')}")
            except Exception as e:
                print(f"Error saving user: {e}")
                import traceback
                traceback.print_exc()
                
    except Exception as e:
        print(f"Error in test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_edit_user_form()