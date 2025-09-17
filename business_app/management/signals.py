from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.core.cache import cache
from .models import Stock, Supplier, JobSize, Papers, Lamination, Envelope
# AI Assistant models removed
import logging

logger = logging.getLogger(__name__)

# List of models to track
TRACKED_MODELS = [Stock, Supplier, JobSize, Papers, Lamination, Envelope]

def track_model_validation_errors(sender, instance, **kwargs):
    """Track validation errors for management models"""
    if sender not in TRACKED_MODELS:
        return
        
    # AI Assistant tracking removed

def track_model_field_usage(sender, instance, created, **kwargs):
    """Track which fields are being used or left empty in management models"""
    if sender not in TRACKED_MODELS:
        return
        
    # AI Assistant tracking removed

# Connect signals for all tracked models
for model in TRACKED_MODELS:
    pre_save.connect(track_model_validation_errors, sender=model)
    post_save.connect(track_model_field_usage, sender=model)