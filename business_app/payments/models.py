from django.db import models
from django.conf import settings
from accounts.models import CustomerProfile
from core.backup_mixin import BackupMixin
# Remove the direct import of Job to avoid circular import
# from jobs.models import Job

class Payment(BackupMixin, models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    PAYMENT_MODE_CHOICES = [
        ('cash', 'Cash'),
        ('upi', 'UPI'),
        ('bank_transfer', 'Bank Transfer'),
        ('cheque', 'Cheque'),
    ]
    
    # Stored as a ForeignKey to CustomerProfile.customer_id rather than a free
    # CharField so the DB enforces referential integrity. The underlying
    # column is still called `user_id` (db_column) and its value is still the
    # customer_id string (to_field), so existing queries like
    # ``Payment.objects.filter(user_id='CUST001')`` and ``payment.user_id``
    # continue to work.
    user = models.ForeignKey(
        'accounts.CustomerProfile',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        to_field='customer_id',
        db_column='user_id',
        related_name='payments',
        help_text="Customer this payment belongs to (CUST#### format)",
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='recorded_payments',
        help_text="Staff or admin who recorded the payment"
    )
    amount = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        help_text="Payment amount"
    )
    # Add a field to link payment to specific jobs
    jobs = models.ManyToManyField(
        # Use string reference to avoid circular import
        'jobs.Job',
        through='PaymentJob',
        blank=True,
        help_text="Jobs that this payment is applied to"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text="Payment approval status"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_payments',
        help_text="Admin who approved the payment"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # Add payment date field
    payment_date = models.DateField(
        help_text="Date when payment was made",
        null=True,
        blank=True
    )
    # Add soft delete field
    is_deleted = models.BooleanField(default=False)
    # Add payment mode field
    payment_mode = models.CharField(
        max_length=20,
        choices=PAYMENT_MODE_CHOICES,
        default='cash',
        help_text="Payment method used"
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Payment"
        verbose_name_plural = "Payments"
    
    def __str__(self):
        return f"Payment {self.id} - {self.user_id} - ₹{self.amount} ({self.status})"
    
    def get_customer_profile(self):
        """Get the customer profile associated with this payment"""
        try:
            return CustomerProfile.objects.get(customer_id=self.user_id)
        except CustomerProfile.DoesNotExist:
            return None
    
    def get_total_job_amount(self):
        """Get the total amount of all jobs linked to this payment"""
        return sum(pj.job.total for pj in self.paymentjob_set.all())
    
    def get_total_paid_amount(self):
        """Get the total amount paid across all jobs linked to this payment"""
        return sum(pj.job.received for pj in self.paymentjob_set.all())
    
    def get_total_balance_amount(self):
        """Get the total balance amount across all jobs linked to this payment"""
        return sum(pj.job.bal_amt for pj in self.paymentjob_set.all())
    
    def delete(self, using=None, keep_parents=False):
        """Soft delete the payment"""
        self.is_deleted = True
        self.save()
    
    def restore(self):
        """Restore a soft deleted payment"""
        self.is_deleted = False
        self.save()
    
    @property
    def is_pending(self):
        return self.status == 'pending'
    
    @property
    def is_approved(self):
        return self.status == 'approved'
    
    @property
    def is_rejected(self):
        return self.status == 'rejected'

# Create a through model to track how much of the payment was applied to each job
class PaymentJob(BackupMixin, models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE)
    job = models.ForeignKey('jobs.Job', on_delete=models.CASCADE)
    # Use string reference to avoid circular import
    amount_applied = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    class Meta:
        unique_together = ('payment', 'job')