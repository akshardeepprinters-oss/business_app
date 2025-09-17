from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.core.cache import cache
from .models import Job
# AI Assistant models removed
import logging

logger = logging.getLogger(__name__)

@receiver(pre_save, sender=Job)
def track_job_validation_errors(sender, instance, **kwargs):
    """Track validation errors for Job model"""
    # AI Assistant tracking removed

@receiver(post_save, sender=Job)
def track_job_field_usage(sender, instance, created, **kwargs):
    """Track which fields are being used or left empty in Job instances"""
    # AI Assistant tracking removed