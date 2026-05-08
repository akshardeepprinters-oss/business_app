import uuid

from django.conf import settings
from django.db import models, transaction
from django.db.models import IntegerField, Max
from django.db.models.functions import Cast, Substr
from django.utils import timezone

from accounts.models import CustomerProfile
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
    customer = models.ForeignKey(CustomerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='jobs')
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
    
    def save(self, *args, **kwargs):
        # Generate job number if it doesn't exist. Use a numeric aggregate so
        # JOB0010 sorts after JOB0009 (lexicographic ordering would pick
        # JOB0009 as max). Wrap in select_for_update + atomic so concurrent
        # job creations cannot collide on the same number.
        if not self.job_no:
            with transaction.atomic():
                max_num = (
                    Job.objects
                    .select_for_update()
                    .filter(job_no__startswith='JOB')
                    .annotate(n=Cast(Substr('job_no', 4), IntegerField()))
                    .aggregate(Max('n'))['n__max']
                    or 0
                )
                self.job_no = f"JOB{max_num + 1:04d}"

        # Set customer reference if party_name matches a customer's press_name
        if self.party_name and not self.customer:
            try:
                customer_profile = CustomerProfile.objects.get(press_name=self.party_name)
                self.customer = customer_profile
            except CustomerProfile.DoesNotExist:
                # If no customer found with this press_name, leave customer as None
                pass

        super().save(*args, **kwargs)
    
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
    APPROVAL_STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Approved", "Approved"),
    ]
    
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
    approval_status = models.CharField(max_length=20, choices=APPROVAL_STATUS_CHOICES, default="Approved")
    created_by = models.CharField(max_length=150, blank=True, null=True)
    customer = models.CharField(max_length=100, blank=True, null=True)  # Store customer info as string
    is_fully_paid = models.BooleanField(default=False)
    job_no = models.CharField(max_length=50, blank=True, null=True)
    deleted_at = models.DateTimeField(auto_now_add=True)
    unique_deleted_id = models.CharField(max_length=50, unique=True, default=uuid.uuid4)
    
    def __str__(self):
        return f"{self.date} - {self.party_name} (deleted)"