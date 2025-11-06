# accounts/forms.py

from django import forms
from django.contrib.auth.models import Group
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
import string, secrets, time
from .models import Profile, CustomerProfile, STAFF_TYPES, CUSTOMER_TYPES, create_user_profiles

User = get_user_model()

# Helper function to generate passwords, which was in views.py
def generate_password(length=12):
    """Generate a random password with mixed characters"""
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(chars) for _ in range(length))



class UserCreateForm(forms.ModelForm):
    whatsapp_number = forms.CharField(max_length=20, required=False, label="WhatsApp Number")
    press_name = forms.CharField(max_length=100, required=False, label="Press Name")
    role = forms.ChoiceField(
        choices=[
            ("Customer", "Customer"),
            ("Staff", "Staff"),
            ("Admin", "Admin"),
        ],
        required=True,
        label="Role"
    )
    customer_type = forms.ChoiceField(choices=CUSTOMER_TYPES, required=False, label="Customer Type")
    staff_type = forms.ChoiceField(choices=STAFF_TYPES, required=False, label="Staff Type")

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
    
    def __init__(self, *args, **kwargs):
        # CORRECTED: Call the parent's __init__ method properly
        super().__init__(*args, **kwargs)
        self.fields['first_name'] = forms.CharField(max_length=30, required=False, label="First Name")
        self.fields['last_name'] = forms.CharField(max_length=30, required=False, label="Last Name")
        self.fields['email'] = forms.EmailField(required=True, label="Email")

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        
        # Ensure required fields for each role
        if role == 'Customer':
            # For customers, customer_type is required
            customer_type = cleaned_data.get('customer_type')
            if not customer_type:
                self.add_error('customer_type', 'Customer type is required for customer accounts.')
                
        if role == 'Staff':
            # For staff, staff_type is required
            staff_type = cleaned_data.get('staff_type')
            if not staff_type:
                self.add_error('staff_type', 'Staff type is required for staff accounts.')
                
        if role == 'Admin':
            # For admins, staff_type is optional but can be set
            staff_type = cleaned_data.get('staff_type')
            if not staff_type:
                cleaned_data['staff_type'] = 'Manager'  # Default for admins
                
        return cleaned_data

    def clean_whatsapp_number(self):
        whatsapp = self.cleaned_data.get("whatsapp_number")
        if whatsapp:
            # Check if WhatsApp number already exists in either profile type
            try:
                profile_exists = Profile.objects.filter(whatsapp_number=whatsapp).exists()  # type: ignore
                customer_profile_exists = CustomerProfile.objects.filter(whatsapp_number=whatsapp).exists()  # type: ignore
                if profile_exists or customer_profile_exists:
                    raise forms.ValidationError("This WhatsApp number is already registered.")
            except Exception:
                # If there's an error accessing the database, we'll skip the check
                pass
        return whatsapp

    def save(self, commit=True):
        try:
            role = self.cleaned_data.get("role") or ""
            first_name = self.cleaned_data.get("first_name")
            last_name = self.cleaned_data.get("last_name")
            email = self.cleaned_data.get("email")
            whatsapp_number = self.cleaned_data.get("whatsapp_number")
            press_name = self.cleaned_data.get("press_name")
            customer_type = self.cleaned_data.get("customer_type")
            staff_type = self.cleaned_data.get("staff_type")

            # Validate required fields based on role
            if role == 'Customer' and not customer_type:
                raise forms.ValidationError("Customer type is required for customer accounts.")
            if role == 'Staff' and not staff_type:
                raise forms.ValidationError("Staff type is required for staff accounts.")

            # Initialize variables
            user = None
            raw_password = ""
            login_link = ""

            # Generate password first
            raw_password = generate_password()

            # For customers, use email as username
            if role == "Customer":
                # Use email as username
                username = email
                
                # Make sure username is unique
                counter = 1
                original_username = username
                while User.objects.filter(username=username).exists():
                    username = f"{original_username}_{counter}"
                    counter += 1
                    if counter > 100:  # Prevent infinite loop
                        import time
                        username = f"{original_username}_{int(time.time()) % 100000}"
                        break
                
                # Temporarily disconnect the post_save signal to prevent it from creating the wrong profile
                post_save.disconnect(create_user_profiles, sender=User)
                
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    password=raw_password,
                )
                
                # Reconnect the post_save signal
                post_save.connect(create_user_profiles, sender=User)
                
                # Assign customer group
                group, _ = Group.objects.get_or_create(name="Customer")
                user.groups.add(group)

                # Create the customer profile which will set the correct username
                cprofile, _ = CustomerProfile.objects.get_or_create(user=user)  # type: ignore
                
                # Set all customer profile fields
                cprofile.customer_type = customer_type
                cprofile.whatsapp_number = whatsapp_number
                cprofile.press_name = press_name
                cprofile.raw_password = raw_password
                
                # Save the profile to trigger the customer_id generation and username update
                cprofile.save()
                
                # Refresh the user object to get the updated username
                user.refresh_from_db()
            else:
                # For non-customers, use email as username
                username = email
                
                # Make sure username is unique
                counter = 1
                original_username = username
                while User.objects.filter(username=username).exists():
                    username = f"{original_username}_{counter}"
                    counter += 1
                    if counter > 100:  # Prevent infinite loop
                        import time
                        username = f"{original_username}_{int(time.time()) % 100000}"
                        break

                # Temporarily disconnect the post_save signal to prevent it from creating the wrong profile
                post_save.disconnect(create_user_profiles, sender=User)
                
                # 1) Create user with correct flags immediately to avoid wrong signal profile
                if role == "Admin":
                    user = User.objects.create_user(
                        username=username,
                        email=email,
                        first_name=first_name,
                        last_name=last_name,
                        password=raw_password,
                        is_superuser=True,
                        is_staff=True,
                    )
                elif role == "Staff":
                    user = User.objects.create_user(
                        username=username,
                        email=email,
                        first_name=first_name,
                        last_name=last_name,
                        password=raw_password,
                        is_staff=True,
                    )
                else:  # Fallback for any other role
                    user = User.objects.create_user(
                        username=username,
                        email=email,
                        first_name=first_name,
                        last_name=last_name,
                        password=raw_password,
                    )
                
                # Reconnect the post_save signal
                post_save.connect(create_user_profiles, sender=User)

                # 2) Assign group for Staff/Admin/Customer where applicable (BEFORE creating profiles)
                if role in ("Admin", "Staff"):
                    group, _ = Group.objects.get_or_create(name=role)
                    user.groups.add(group)
                elif role == "Customer":
                    group, _ = Group.objects.get_or_create(name="Customer")
                    user.groups.add(group)

                # 3) Create the correct profile type immediately to prevent post_save signal from creating the wrong one
                if role in ("Admin", "Staff"):
                    # Create account profile immediately
                    profile, _ = Profile.objects.get_or_create(user=user)  # type: ignore
                    profile.whatsapp_number = whatsapp_number
                    profile.press_name = press_name
                    profile.raw_password = raw_password
                    profile.staff_type = staff_type
                    profile.save()
                elif role == "Customer":
                    # Create customer profile immediately
                    cprofile, _ = CustomerProfile.objects.get_or_create(user=user)  # type: ignore
                    cprofile.customer_type = customer_type
                    cprofile.whatsapp_number = whatsapp_number
                    cprofile.press_name = press_name
                    cprofile.raw_password = raw_password
                    cprofile.save()

            from django.contrib.sites.models import Site
            current_site = Site.objects.get_current()
            login_link = f"http://{current_site.domain}/accounts/login/"
            
            # Ensure user is defined before returning
            if user is None:
                raise Exception("User creation failed - user object is None")
                
            return user, raw_password, login_link
            
        except forms.ValidationError:
            # Re-raise form validation errors so they can be handled properly
            raise
        except Exception as e:
            import traceback
            error_msg = f"Error in UserCreateForm.save(): {str(e)}"
            print(error_msg)
            print(f"Traceback: {traceback.format_exc()}")
            # Instead of re-raising the exception, raise a form validation error
            # This will be properly handled by the view
            raise forms.ValidationError(f"Error creating user: {str(e)}")


class UserEditForm(forms.ModelForm):
    whatsapp_number = forms.CharField(max_length=20, required=False, label="WhatsApp Number")
    press_name = forms.CharField(max_length=100, required=False, label="Press Name")
    customer_type = forms.ChoiceField(choices=CUSTOMER_TYPES, required=False, label="Customer Type")
    staff_type = forms.ChoiceField(choices=STAFF_TYPES, required=False, label="Staff Type")

    # Current password field (editable)
    current_password = forms.CharField(
        label='Password',
        widget=forms.TextInput,
        required=False,
        help_text="You can edit the current password."
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "username", "current_password"]
        labels = {
            "first_name": "First Name",
            "last_name": "Last Name",
            "email": "Email",
            "username": "Username",
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if hasattr(self.instance, 'account_profile') and self.instance.account_profile:
            self.fields['whatsapp_number'].initial = self.instance.account_profile.whatsapp_number
            self.fields['press_name'].initial = self.instance.account_profile.press_name
            self.fields['staff_type'].initial = self.instance.account_profile.staff_type
            self.fields['customer_type'].widget = forms.HiddenInput()
            # Set initial value for current password
            self.fields['current_password'].initial = self.instance.account_profile.raw_password
        elif hasattr(self.instance, 'customer_profile') and self.instance.customer_profile:
            self.fields['whatsapp_number'].initial = self.instance.customer_profile.whatsapp_number
            self.fields['press_name'].initial = self.instance.customer_profile.press_name
            self.fields['customer_type'].initial = self.instance.customer_profile.customer_type
            self.fields['staff_type'].widget = forms.HiddenInput()
            # Set initial value for current password
            self.fields['current_password'].initial = self.instance.customer_profile.raw_password

    def clean_username(self):
        username = self.cleaned_data.get("username")
        if User.objects.filter(username=username).exclude(id=self.instance.id).exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if User.objects.filter(email=email).exclude(id=self.instance.id).exists():
            raise forms.ValidationError("This email is already registered.")
        return email
    
    def save(self, commit=True):
        user = super().save(commit=False)
        
        # Handle password change
        current_password = self.cleaned_data.get("current_password")
        if current_password:
            user.set_password(current_password)
            if hasattr(user, 'account_profile'):
                user.account_profile.raw_password = current_password
            elif hasattr(user, 'customer_profile'):
                user.customer_profile.raw_password = current_password

        user.save()

        whatsapp_number = self.cleaned_data.get("whatsapp_number")
        press_name = self.cleaned_data.get("press_name")
        customer_type = self.cleaned_data.get("customer_type")
        staff_type = self.cleaned_data.get("staff_type")

        if hasattr(user, "account_profile"):
            user.account_profile.whatsapp_number = whatsapp_number
            user.account_profile.press_name = press_name
            user.account_profile.staff_type = staff_type
            user.account_profile.save()
        elif hasattr(user, "customer_profile"):
            user.customer_profile.whatsapp_number = whatsapp_number
            user.customer_profile.press_name = press_name
            user.customer_profile.customer_type = customer_type
            user.customer_profile.save()
        
        return user