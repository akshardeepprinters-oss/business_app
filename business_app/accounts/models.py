# accounts/models.py

import logging
import time
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.db import models, transaction
from django.db.models import IntegerField, Max
from django.db.models.functions import Cast, Substr
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from encrypted_model_fields.fields import EncryptedCharField

from core.backup_mixin import BackupMixin

logger = logging.getLogger(__name__)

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
    raw_password = EncryptedCharField(max_length=100, blank=True, null=True)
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
    raw_password = EncryptedCharField(max_length=100, blank=True, null=True)
    customer_type = models.CharField(max_length=20, choices=CUSTOMER_TYPES, blank=True, null=True)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Customer's current balance")

    def __str__(self):
        return f"{self.user.username} Customer Profile"

    def _generate_customer_id(self):
        """Allocate the next CUST### identifier under a row lock.

        Wraps the read-then-write in ``transaction.atomic()`` and locks every
        existing CustomerProfile row with ``select_for_update`` so two parallel
        registrations cannot pick the same number. Falls back to a timestamp
        suffix if more than 1000 collisions are seen (defensive — should never
        happen in practice).
        """
        User = get_user_model()
        with transaction.atomic():
            existing = (
                CustomerProfile.objects
                .select_for_update()
                .filter(customer_id__startswith='CUST')
                .annotate(num=Cast(Substr('customer_id', 5), IntegerField()))
            )
            max_number = existing.aggregate(Max('num'))['num__max'] or 0
            counter = max_number + 1
            candidate = f"CUST{counter:03d}"
            # Guard against legacy mismatches where username == CUST### but
            # the corresponding profile was already deleted.
            while User.objects.filter(username=candidate).exists():
                counter += 1
                if counter > max_number + 1000:
                    candidate = f"CUST{int(time.time()) % 100000:05d}"
                    break
                candidate = f"CUST{counter:03d}"
            return candidate

    def _sync_username_with_customer_id(self):
        """Keep User.username in lock-step with the assigned customer_id."""
        if not (self.customer_id and self.user_id):
            return
        if self.user.username == self.customer_id:
            return
        if self.user.username.startswith("temp_") or self.user.username != self.customer_id:
            self.user.username = self.customer_id
            self.user.save(update_fields=['username'])

    def save(self, *args, **kwargs):
        # First persist so we have a PK to refer back to, then fill in the
        # customer_id under a lock if needed.
        if not self.customer_id:
            is_new = self.pk is None
            if is_new:
                super().save(*args, **kwargs)
                self.customer_id = self._generate_customer_id()
                self._sync_username_with_customer_id()
                return super().save(update_fields=['customer_id'])
            self.customer_id = self._generate_customer_id()

        self._sync_username_with_customer_id()
        return super().save(*args, **kwargs)

class DeletedUser(BackupMixin, models.Model):
    original_id = models.IntegerField(default=0)
    username = models.CharField(max_length=150, default='deleted_user')
    email = models.EmailField(default='deleted@example.com')
    first_name = models.CharField(max_length=30, default='Deleted')
    last_name = models.CharField(max_length=150, default='User')
    whatsapp_number = models.CharField(max_length=20, blank=True, null=True)
    press_name = models.CharField(max_length=100, blank=True, null=True)
    raw_password = EncryptedCharField(max_length=100, blank=True, null=True)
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
