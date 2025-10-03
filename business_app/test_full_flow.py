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

def test_full_flow():
    print("=== Testing Full Flow: User Creation and Password Change ===")
    
    # Create a test user
    try:
        print("Creating test user...")
        user = User.objects.create_user(
            username='testuser_flow',
            email='testflow@example.com',
            first_name='Test',
            last_name='Flow',
            password='initialpassword123'
        )
        
        # Create a profile for the user
        profile = Profile.objects.create(
            user=user,
            raw_password='initialpassword123',
            whatsapp_number='+919876543210',
            press_name='Test Press'
        )
        print(f"Created test user: {user.username}")
        print(f"Initial password: {user.check_password('initialpassword123')}")
        
        # Test 1: Change password with new password
        print("\n--- Test 1: Change password with new password ---")
        form_data = {
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'username': user.username,
            'current_password': 'changedpassword456'
        }
        
        form = UserEditForm(form_data, instance=user)
        print(f"Form is valid: {form.is_valid()}")
        if not form.is_valid():
            print(f"Form errors: {form.errors}")
        else:
            try:
                saved_user = form.save()
                print(f"User saved successfully: {saved_user.username}")
                print(f"User password changed: {saved_user.check_password('changedpassword456')}")
                print(f"Profile raw_password updated: {saved_user.account_profile.raw_password}")
            except Exception as e:
                print(f"Error saving user: {e}")
                import traceback
                traceback.print_exc()
        
        # Test 2: Don't change password (empty password field)
        print("\n--- Test 2: Don't change password (empty password field) ---")
        form_data = {
            'first_name': 'Updated Name',
            'last_name': 'Updated Last',
            'email': 'updated@example.com',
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
                print(f"User first name updated: {saved_user.first_name}")
                # Check if password is still the previous one
                print(f"User password unchanged: {saved_user.check_password('changedpassword456')}")
                print(f"Profile raw_password unchanged: {saved_user.account_profile.raw_password}")
            except Exception as e:
                print(f"Error saving user: {e}")
                import traceback
                traceback.print_exc()
                
        # Clean up test user
        print("\nCleaning up test user...")
        user.delete()
        print("Test user deleted.")
                
    except Exception as e:
        print(f"Error in test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_full_flow()