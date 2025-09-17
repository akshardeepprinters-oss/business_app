from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.core.cache import cache
from .models import CustomerProfile, Profile
# AI Assistant models removed
import logging

logger = logging.getLogger(__name__)

@receiver(pre_save, sender=CustomerProfile)
@receiver(pre_save, sender=Profile)
def track_profile_validation_errors(sender, instance, **kwargs):
    """Track validation errors for Profile models"""
    # AI Assistant tracking removed

@receiver(post_save, sender=CustomerProfile)
@receiver(post_save, sender=Profile)
def track_profile_field_usage(sender, instance, created, **kwargs):
    """Track which fields are being used or left empty in Profile instances"""
    # AI Assistant tracking removed