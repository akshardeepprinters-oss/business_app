# accounts/models.py

from django.conf import settings
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.db import models
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
import uuid
from core.backup_mixin import BackupMixin

# Define choices first
STAFF_TYPES = (
    ("Manager", "Manager"),
    ("Accountant", "Accountant"),
    ("Operator", "Operator"),
    ("Helper", "Helper"),
)

CUSTOMER_TYPES = (
    ("Credit", "Credit"),
    ("Short Credit", "Short Credit"),
    ("Temporary", "Temporary"),
    ("Received", "Received"),
)

# Use your custom User model instead of Django's built-in
class User(BackupMixin, AbstractUser):
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    # Fix reverse accessor clashes
    groups = models.ManyToManyField(
        Group,
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name="custom_user_groups",
        related_query_name="user",
    )
    user_permissions = models.ManyToManyField(
        Permission,
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name="custom_user_permissions",
        related_query_name="user",
    )

    def delete(self, using=None, keep_parents=False):
        """Soft delete by default"""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()
        return 1, {}

    def hard_delete(self):
        """Actual database deletion - permanently removes user from database"""
        # Delete related profiles first to avoid foreign key constraints
        if hasattr(self, 'customer_profile') and self.customer_profile:
            self.customer_profile.delete()
        if hasattr(self, 'account_profile') and self.account_profile:
            self.account_profile.delete()
        
        # Perform actual database deletion
        return super().delete()

    class Meta:
        swappable = 'AUTH_USER_MODEL'

class Profile(BackupMixin, models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="account_profile"
    )
    whatsapp_number = models.CharField(max_length=20, blank=True, null=True)
    press_name = models.CharField(max_length=100, blank=True, null=True)
    raw_password = models.CharField(max_length=100, blank=True, null=True)
    staff_type = models.CharField(max_length=20, choices=STAFF_TYPES, blank=True, null=True)
    
    def __str__(self):
        return f"{self.user.username} Profile"

class CustomerProfile(BackupMixin, models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="customer_profile"
    )
    customer_id = models.CharField(max_length=20, unique=True, blank=True, null=True)
    whatsapp_number = models.CharField(max_length=15, blank=True, null=True)
    press_name = models.CharField(max_length=100, blank=True, null=True)
    raw_password = models.CharField(max_length=100, blank=True, null=True)
    customer_type = models.CharField(max_length=20, choices=CUSTOMER_TYPES, blank=True, null=True)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Customer's current balance")

    def __str__(self):
        return f"{self.user.username} Customer Profile"
    
    def save(self, *args, **kwargs):
        # Check if this is a new profile without customer_id
        if not self.customer_id:
            # This profile doesn't have an ID yet, so save it first to get an ID
            is_new = self.pk is None
            
            # If this is a new profile, save it first to get an ID
            if is_new:
                super().save(*args, **kwargs)
                
                # Now generate customer_id starting from 1
                # But make sure it's unique by checking existing usernames
                from django.contrib.auth import get_user_model
                User = get_user_model()
                
                # Get the highest existing customer number
                from django.apps import apps
                CustomerProfileModel = apps.get_model('accounts', 'CustomerProfile')
                existing_customers = CustomerProfileModel.objects.exclude(customer_id__isnull=True).exclude(customer_id='')
                if existing_customers.exists():
                    # Extract numbers from existing customer IDs and find the maximum
                    max_number = 0
                    for customer in existing_customers:
                        if customer.customer_id and customer.customer_id.startswith('CUST'):
                            try:
                                number = int(customer.customer_id[4:])  # Extract number after 'CUST'
                                max_number = max(max_number, number)
                            except (ValueError, IndexError):
                                pass
                    counter = max_number + 1
                else:
                    counter = 1
                
                customer_id = f"CUST{counter:03d}"
                
                # Check if this customer_id already exists as a username (extra safety)
                while User.objects.filter(username=customer_id).exists():
                    counter += 1
                    customer_id = f"CUST{counter:03d}"
                    if counter > 1000:  # Prevent infinite loop
                        import time
                        customer_id = f"CUST{int(time.time()) % 100000:05d}"
                        break
                
                self.customer_id = customer_id
                
                # Update username to match customer_id only if it's not already set correctly
                # But only do this if the username starts with "temp_"
                if self.user.username.startswith("temp_"):
                    self.user.username = self.customer_id
                    self.user.save(update_fields=['username'])
                elif self.user.username != self.customer_id:
                    self.user.username = self.customer_id
                    self.user.save(update_fields=['username'])
                
                # Save again with the new customer_id
                return super().save(update_fields=['customer_id'])
            else:
                # For existing profiles without customer_id, generate starting from 1
                from django.contrib.auth import get_user_model
                User = get_user_model()
                
                # Get the highest existing customer number
                from django.apps import apps
                CustomerProfileModel = apps.get_model('accounts', 'CustomerProfile')
                existing_customers = CustomerProfileModel.objects.exclude(customer_id__isnull=True).exclude(customer_id='')
                if existing_customers.exists():
                    # Extract numbers from existing customer IDs and find the maximum
                    max_number = 0
                    for customer in existing_customers:
                        if customer.customer_id and customer.customer_id.startswith('CUST'):
                            try:
                                number = int(customer.customer_id[4:])  # Extract number after 'CUST'
                                max_number = max(max_number, number)
                            except (ValueError, IndexError):
                                pass
                    counter = max_number + 1
                else:
                    counter = 1
                
                customer_id = f"CUST{counter:03d}"
                
                # Check if this customer_id already exists as a username
                while User.objects.filter(username=customer_id).exists():
                    counter += 1
                    customer_id = f"CUST{counter:03d}"
                    if counter > 1000:  # Prevent infinite loop
                        import time
                        customer_id = f"CUST{int(time.time()) % 100000:05d}"
                        break
                
                self.customer_id = customer_id
        
        # Always sync username with customer_id only if needed
        # But only do this if the username starts with "temp_" or doesn't match the customer_id
        if self.customer_id and self.user.username:
            if self.user.username.startswith("temp_"):
                self.user.username = self.customer_id
                self.user.save(update_fields=['username'])
            elif self.user.username != self.customer_id:
                self.user.username = self.customer_id
                self.user.save(update_fields=['username'])
        
        # Regular save for updates
        return super().save(*args, **kwargs)

class DeletedUser(BackupMixin, models.Model):
    original_id = models.IntegerField(default=0)
    username = models.CharField(max_length=150, default='deleted_user')
    email = models.EmailField(default='deleted@example.com')
    first_name = models.CharField(max_length=30, default='Deleted')
    last_name = models.CharField(max_length=150, default='User')
    whatsapp_number = models.CharField(max_length=20, blank=True, null=True)
    press_name = models.CharField(max_length=100, blank=True, null=True)
    raw_password = models.CharField(max_length=100, blank=True, null=True)
    date_joined = models.DateTimeField(default=timezone.now)
    deleted_at = models.DateTimeField(auto_now_add=True)
    deleted_reason = models.TextField(blank=True, null=True)
    unique_deleted_id = models.CharField(max_length=50, unique=True, default=uuid.uuid4)
    role = models.CharField(max_length=50, blank=True, null=True)
    
    # Additional profile fields for complete restoration
    customer_id = models.CharField(max_length=20, blank=True, null=True)
    customer_type = models.CharField(max_length=20, blank=True, null=True)
    staff_type = models.CharField(max_length=20, blank=True, null=True)
    
    def __str__(self):
        return f"{self.username} (deleted)"

# Signals
@receiver(post_save, sender=User)
def create_user_profiles(sender, instance, created, **kwargs):
    """
    Ensure every newly created User has a corresponding profile.
    This signal now creates the appropriate profile based on the user's group.
    """
    if created:
        # Check if the user already has a profile to avoid duplicates
        if hasattr(instance, 'account_profile') and instance.account_profile:
            return
        if hasattr(instance, 'customer_profile') and instance.customer_profile:
            return
            
        # Determine the correct profile type based on user's group membership
        # Skip profile creation if we're in the middle of form-based user creation
        # (where we explicitly create the correct profile type)
        if instance.is_superuser or instance.groups.filter(name="Staff").exists() or instance.groups.filter(name="Admin").exists():
            Profile.objects.get_or_create(user=instance)
        else: # Default to CustomerProfile
            # Create customer profile with proper sequential ID
            customer_profile, _ = CustomerProfile.objects.get_or_create(user=instance)
            # The unique customer_id will be generated in the CustomerProfile save method
