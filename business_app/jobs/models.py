from django.db import models
import uuid
from django.utils import timezone
from django.conf import settings
from core.backup_mixin import BackupMixin
# Remove the direct import of Payment to avoid circular import
# from payments.models import Payment

class Job(BackupMixin, models.Model):
    APPROVAL_STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Approved", "Approved"),
    ]
    
    job_no = models.CharField(max_length=50, unique=True, blank=True, null=True)
    date = models.DateField()
    party_name = models.CharField(max_length=255)
    job_size = models.CharField(max_length=100)
    paper = models.CharField(max_length=100)
    quantity = models.CharField(max_length=100)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    payment_type = models.CharField(max_length=50)
    job_details = models.TextField()
    ctp = models.CharField(max_length=100, blank=True, null=True)
    paper_by = models.CharField(max_length=100, blank=True, null=True)
    narration = models.TextField(blank=True, null=True)
    lami_size = models.CharField(max_length=100, blank=True, null=True)
    enve_size = models.CharField(max_length=100, blank=True, null=True)
    ctp_no = models.PositiveIntegerField(blank=True, null=True)
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    paper_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    lami_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    enve_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    received = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    bal_amt = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    approval_status = models.CharField(max_length=20, choices=APPROVAL_STATUS_CHOICES, default="Pending")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Add a field to track if this job has been fully paid
    is_fully_paid = models.BooleanField(default=False)
    
    def update_payment_status(self):
        """Update the is_fully_paid status based on balance"""
        self.is_fully_paid = self.bal_amt <= 0
        if self.is_fully_paid:
            self.payment_type = 'RECEIVED'
        self.save()
    
    def get_status(self):
        """Get the payment status of this job"""
        if self.bal_amt <= 0:
            return 'Paid'
        elif self.received > 0:
            return 'Partial'
        else:
            return 'Unpaid'
    
    def __str__(self):
        return f"{self.date} - {self.party_name} - {self.job_details}"

class DeletedJob(BackupMixin, models.Model):
    date = models.DateField()
    party_name = models.CharField(max_length=255)
    job_size = models.CharField(max_length=100)
    paper = models.CharField(max_length=100)
    quantity = models.CharField(max_length=100)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    payment_type = models.CharField(max_length=50)
    job_details = models.TextField()
    ctp = models.CharField(max_length=100, blank=True, null=True)
    paper_by = models.CharField(max_length=100, blank=True, null=True)
    narration = models.TextField(blank=True, null=True)
    lami_size = models.CharField(max_length=100, blank=True, null=True)
    enve_size = models.CharField(max_length=100, blank=True, null=True)
    ctp_no = models.PositiveIntegerField(blank=True, null=True)
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    paper_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    lami_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    enve_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    received = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    bal_amt = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    approval_status = models.CharField(max_length=20, default="Approved")
    created_by = models.CharField(max_length=150, blank=True, null=True)
    deleted_at = models.DateTimeField(auto_now_add=True)
    unique_deleted_id = models.CharField(max_length=50, unique=True, default=uuid.uuid4)
    
    def __str__(self):
        return f"{self.date} - {self.party_name} (deleted)"